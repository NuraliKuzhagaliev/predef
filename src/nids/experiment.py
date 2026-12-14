"""Full experiment: audit -> original protocol -> frozen budget -> end-to-end pipeline.

Everything written to ``results/`` is computed by this module from the data; nothing is
typed in by hand. Article values (config/article_reference.json) are used only for an
explicit match / mismatch comparison.
"""

from __future__ import annotations

import json
import platform
import time
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.metrics import confusion_matrix

from nids.collection.replay import CsvFlowSource
from nids.config import ROOT, Paths, load_settings
from nids.data.audit import audit_overlap_and_duplicates, overlap_mask
from nids.data.loader import TEST_FILE, TRAIN_FILE, load_unsw, sha256_file
from nids.detection.detector import Detector
from nids.detection.threshold import select_threshold
from nids.evaluation import plots
from nids.evaluation.metrics import binary_metrics, family_recall
from nids.pipeline import DetectionPipeline
from nids.preprocessing.groups import corrected_group_folds, predictor_groups
from nids.preprocessing.pipelines import DISPLAY_NAMES, build_pipeline
from nids.schema import (
    ATTACK_FAMILIES,
    BINARY_TARGET,
    CATEGORY_TARGET,
    FEATURES,
    FEATURES_NO_TTL,
)
from nids.training import run_task, save_detector

NORMAL_ATTACK = ["Normal", "Attack"]


def _json_default(value):
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    raise TypeError(f"Cannot serialise {type(value)}")


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, default=_json_default) + "\n",
                    encoding="utf-8")


# ----------------------------------------------------------------------------------------
# E1 / E2 / E3 / E4
# ----------------------------------------------------------------------------------------
def experiment_audit(train: pd.DataFrame, test: pd.DataFrame) -> dict:
    return audit_overlap_and_duplicates(train, test)


def experiment_original_protocol(train, test, settings, paths: Paths, n_jobs: int, log=print) -> dict:
    out = {}
    for task in ("binary", "multiclass"):
        outcome = run_task(task, train, test, seed=settings["experiment"]["seed"],
                           validation_size=settings["experiment"]["validation_size"],
                           model_ids=settings["experiment"]["models"], n_jobs=n_jobs, log=log)
        save_detector(outcome.selected, paths.models_dir, f"{task}_selected")
        out[task] = outcome
    return out


def _fit_budget_config(train, test, fit_idx, val_idx, model_id, features, early_stopping, budget,
                       n_jobs):
    model = build_pipeline(model_id, features, n_jobs=n_jobs, early_stopping=early_stopping)
    model.fit(train.iloc[fit_idx][list(features)], train.iloc[fit_idx][BINARY_TARGET])
    column = list(model.classes_).index(1)
    val_score = model.predict_proba(train.iloc[val_idx][list(features)])[:, column]
    test_score = model.predict_proba(test[list(features)])[:, column]
    threshold = select_threshold(train.iloc[val_idx][BINARY_TARGET], val_score, budget)
    return model, val_score, test_score, threshold


def experiment_frozen_budget(train, test, settings, paths: Paths, n_jobs: int, log=print) -> dict:
    """Four binary configurations; one threshold each under the validation FPR budget."""
    budget = settings["threshold"]["fpr_budget"]
    groups = predictor_groups(train, FEATURES_NO_TTL)  # common 39-predictor groups (article 4.4)
    fit_idx, val_idx = next(corrected_group_folds(
        train[CATEGORY_TARGET], groups, seed=settings["threshold"]["group_seed"],
        n_splits=settings["threshold"]["group_folds"]))
    seen39 = overlap_mask(test, train, FEATURES_NO_TTL)
    rows, family_rows, detectors = [], [], {}
    for model_id in ("random_forest", "hist_gradient_boosting"):
        for features in (FEATURES, FEATURES_NO_TTL):
            tag = f"{model_id}_{len(features)}"
            started = time.perf_counter()
            model, val_score, test_score, threshold = _fit_budget_config(
                train, test, fit_idx, val_idx, model_id, features,
                early_stopping=False, budget=budget, n_jobs=n_jobs)  # fixed 120 iterations
            val_truth = train.iloc[val_idx][BINARY_TARGET].to_numpy()
            for split, truth, score, families in (
                ("validation", val_truth, val_score, None),
                ("published_test", test[BINARY_TARGET].to_numpy(), test_score, test[CATEGORY_TARGET]),
                ("test_without_train_matches_39", test[BINARY_TARGET].to_numpy()[~seen39],
                 test_score[~seen39], test[CATEGORY_TARGET][~seen39]),
            ):
                for rule, limit in (("default_0.5", 0.5), ("validation_fpr_budget", threshold)):
                    decision = (score >= limit).astype(int)
                    rows.append({"config": tag, "model_id": model_id, "n_features": len(features),
                                 "split": split, "rule": rule, "threshold": limit,
                                 **binary_metrics(truth, decision, score)})
                    if families is not None and split == "published_test":
                        fam = family_recall(families, truth, decision)
                        fam.insert(0, "rule", rule)
                        fam.insert(0, "config", tag)
                        family_rows.append(fam)
            log(f"[budget] {tag}: threshold={threshold:.10f} ({time.perf_counter() - started:.1f}s)")
            detectors[tag] = Detector(
                model, list(features), "binary", f"{DISPLAY_NAMES[model_id]} ({len(features)} features)",
                threshold=threshold,
                meta={"model_id": model_id, "budget": budget, "fit_rows": len(fit_idx),
                      "rule": "score >= threshold; frozen without refitting"})
    for tag, detector in detectors.items():
        save_detector(detector, paths.models_dir, f"frozen_{tag}")
    return {"fit_rows": len(fit_idx), "validation_rows": len(val_idx), "budget": budget,
            "table": pd.DataFrame(rows), "family": pd.concat(family_rows, ignore_index=True),
            "detectors": detectors}


def experiment_pipeline(test_csv: Path, binary: Detector, family: Detector, settings,
                        paths: Paths, tag: str) -> dict:
    alerts = paths.results_dir / f"alerts_{tag}.jsonl"
    pipeline = DetectionPipeline(binary, binary.threshold, family,
                                 settings["alerting"]["high_score"], name=f"nids-{tag}")
    run = pipeline.run(CsvFlowSource(test_csv, settings["pipeline"]["batch_size"]), alerts)
    return {"run": run, "evaluation": run.evaluate(), "alerts_path": alerts}


# ----------------------------------------------------------------------------------------
# Comparison with the article
# ----------------------------------------------------------------------------------------
def compare_with_article(result: dict, reference: dict) -> pd.DataFrame:
    tol = reference["_tolerance_abs"]
    rows = []

    def add(group, name, metric, ours, theirs, tolerance=tol):
        ok = bool(abs(ours - theirs) <= tolerance)
        rows.append({"group": group, "item": name, "metric": metric, "article": theirs,
                     "this_run": float(ours), "abs_diff": float(abs(ours - theirs)),
                     "status": "match" if ok else "DIFFERENT"})

    for task, key in (("binary", "original_binary_test"), ("multiclass", "original_multiclass_test")):
        table = result["original"][task].test.set_index("model_id")
        for model_id, metrics in reference[key].items():
            for metric, theirs in metrics.items():
                add(f"original_{task}_test", model_id, metric, table.loc[model_id, metric], theirs)
    for key, theirs in reference["audit"].items():
        add("audit", key, "count", result["audit"][key], theirs, tolerance=0)
    budget = result["budget"]["table"]
    sub = budget[(budget.split == "published_test") & (budget.rule == "validation_fpr_budget")]
    for config, metrics in reference["frozen_budget_seed42_fold0"].items():
        row = sub[sub.config == config].iloc[0]
        add("frozen_budget", config, "test_recall", row.attack_recall, metrics["test_recall"])
        add("frozen_budget", config, "test_fpr", row.false_positive_rate, metrics["test_fpr"])
        add("frozen_budget", config, "threshold", row.threshold, metrics["threshold"])
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------
# Orchestration and output files
# ----------------------------------------------------------------------------------------
def run_experiment(n_jobs: int = -1, log=print) -> dict:
    paths, settings = Paths(), load_settings()
    res = paths.results_dir
    (res / "figures").mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    log("Loading data ...")
    train, test = load_unsw(paths.data_dir)

    log("E2 audit ...")
    audit = experiment_audit(train, test)
    log("E1 original protocol (4 models x 2 tasks) ...")
    original = experiment_original_protocol(train, test, settings, paths, n_jobs, log)
    log("E3 frozen validation-FPR budget ...")
    budget = experiment_frozen_budget(train, test, settings, paths, n_jobs, log)
    log("E4 end-to-end pipeline ...")
    test_csv = paths.data_dir / TEST_FILE
    family_detector = original["multiclass"].selected
    pipelines = {
        "default_threshold": experiment_pipeline(
            test_csv, original["binary"].selected, family_detector, settings, paths, "default_threshold"),
        "frozen_budget_rf42": experiment_pipeline(
            test_csv, budget["detectors"]["random_forest_42"], family_detector, settings, paths,
            "frozen_budget_rf42"),
    }
    result = {"audit": audit, "original": original, "budget": budget, "pipelines": pipelines}
    reference = json.loads((ROOT / "config" / "article_reference.json").read_text(encoding="utf-8"))
    comparison = compare_with_article(result, reference)
    result["comparison"] = comparison
    write_outputs(result, train, test, settings, paths, time.perf_counter() - started)
    log(f"Done in {time.perf_counter() - started:.0f}s. Results: {res}")
    return result


def write_outputs(result, train, test, settings, paths: Paths, seconds: float) -> None:
    res = paths.results_dir
    fig = res / "figures"
    original, budget, audit = result["original"], result["budget"], result["audit"]

    # tables ---------------------------------------------------------------------------
    flat = []
    for task, outcome in original.items():
        for split, table in (("validation", outcome.validation), ("test", outcome.test)):
            for _, row in table.iterrows():
                for metric, value in row.items():
                    if metric not in ("model_id", "model"):
                        flat.append({"experiment": "original_protocol", "task": task,
                                     "model": row["model_id"], "split": split, "rule": "default",
                                     "metric": metric, "value": value})
    for _, row in budget["table"].iterrows():
        for metric, value in row.items():
            if metric not in ("config", "model_id", "n_features", "split", "rule"):
                flat.append({"experiment": "frozen_budget", "task": "binary", "model": row["config"],
                             "split": row["split"], "rule": row["rule"], "metric": metric,
                             "value": value})
    for tag, payload in result["pipelines"].items():
        for metric, value in payload["evaluation"]["binary"].items():
            flat.append({"experiment": "pipeline_e2e", "task": "binary", "model": tag,
                         "split": "published_test", "rule": tag, "metric": metric, "value": value})
    pd.DataFrame(flat).to_csv(res / "metrics.csv", index=False)
    budget["table"].to_csv(res / "frozen_budget_metrics.csv", index=False)
    budget["family"].to_csv(res / "family_recall.csv", index=False)
    result["comparison"].to_csv(res / "article_comparison.csv", index=False)
    for task, outcome in original.items():
        outcome.validation.to_csv(res / f"original_{task}_validation.csv", index=False)
        outcome.test.to_csv(res / f"original_{task}_test.csv", index=False)

    # confusion matrices and figures ----------------------------------------------------
    binary_pred = original["binary"].test_predictions
    plots.plot_confusion(confusion_matrix(binary_pred.truth, binary_pred.prediction, labels=[0, 1]),
                         NORMAL_ATTACK, "Binary detection, default threshold (selected model)",
                         fig / "confusion_matrix_binary_default.png")
    for tag, payload in result["pipelines"].items():
        flows = payload["run"].flows
        matrix = confusion_matrix(flows[BINARY_TARGET], flows["alert"], labels=[0, 1])
        plots.plot_confusion(matrix, NORMAL_ATTACK, f"End-to-end pipeline: {tag}",
                             fig / f"confusion_matrix_pipeline_{tag}.png")
        if tag == "frozen_budget_rf42":
            plots.plot_confusion(matrix, NORMAL_ATTACK, f"End-to-end pipeline: {tag}",
                                 res / "confusion_matrix.png")
    multi_pred = original["multiclass"].test_predictions
    labels = original["multiclass"].test_confusion_labels
    plots.plot_confusion(confusion_matrix(multi_pred.truth, multi_pred.prediction, labels=labels),
                         labels, "Ten-class traffic categories, default rule (normalised by row)",
                         fig / "confusion_matrix_multiclass.png", normalize=True)
    plots.plot_model_comparison(original["binary"].test,
                                ["attack_recall", "attack_precision", "macro_f1", "roc_auc"],
                                "Binary detection on the published test file",
                                fig / "model_comparison_binary.png")
    plots.plot_model_comparison(original["multiclass"].test,
                                ["macro_recall", "macro_f1", "weighted_f1", "macro_ovr_roc_auc"],
                                "Ten-class classification on the published test file",
                                fig / "model_comparison_multiclass.png")
    fam = budget["family"]
    pick = fam[fam.config == "random_forest_42"]
    plots.plot_family_recall(pick[pick.rule == "default_0.5"].reset_index(drop=True),
                             pick[pick.rule == "validation_fpr_budget"],
                             "Per-family attack recall, random forest (42 predictors)",
                             fig / "family_recall_rf42.png")

    # machine-readable summary ---------------------------------------------------------
    metrics = {
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "wall_seconds": seconds,
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "scikit_learn": sklearn.__version__, "pandas": pd.__version__,
                        "numpy": np.__version__, "scipy": scipy.__version__,
                        "joblib": joblib.__version__},
        "input_sha256": {name: sha256_file(paths.data_dir / name) for name in (TRAIN_FILE, TEST_FILE)},
        "settings": settings,
        "audit": audit,
        "selected_models": {t: o.selected_model_id for t, o in original.items()},
        "original_binary_test": original["binary"].test.to_dict(orient="records"),
        "original_multiclass_test": original["multiclass"].test.to_dict(orient="records"),
        "frozen_budget": {
            "fit_rows": budget["fit_rows"], "validation_rows": budget["validation_rows"],
            "budget": budget["budget"],
            "thresholds": {t: d.threshold for t, d in budget["detectors"].items()},
            "table": budget["table"].to_dict(orient="records"),
        },
        "pipeline_e2e": {
            tag: {"binary": p["evaluation"]["binary"], "alerts": p["run"].n_alerts,
                  "stage_seconds": p["run"].timings,
                  "throughput_flows_per_s": p["run"].throughput_flows_per_s}
            for tag, p in result["pipelines"].items()},
        "article_comparison_summary": result["comparison"].status.value_counts().to_dict(),
    }
    write_json(res / "metrics.json", metrics)
    (res / "experiment-results.md").write_text(render_results_md(result, metrics), encoding="utf-8")


def _fmt(value, digits=4):
    return "n/a" if value is None or (isinstance(value, float) and np.isnan(value)) else f"{value:.{digits}f}"


def render_results_md(result, metrics) -> str:
    o, b = result["original"], result["budget"]
    lines = ["# Experiment results (auto-generated)", "",
             f"Generated {metrics['generated_utc']} by `python -m nids experiment`. "
             "Do not edit by hand: re-run the experiment instead.", "",
             "## Environment", ""]
    lines += [f"- {k}: {v}" for k, v in metrics["environment"].items()]
    lines += ["", "Input file hashes (SHA-256):", ""]
    lines += [f"- `{k}`: `{v}`" for k, v in metrics["input_sha256"].items()]

    lines += ["", "## E2. Input audit", "", "| Quantity | Value |", "|---|---|"]
    lines += [f"| {k} | {v:,.4f} |" if isinstance(v, float) else f"| {k} | {v:,} |"
              for k, v in result["audit"].items()]

    lines += ["", "## E1. Original protocol: binary detection on the published test file", "",
              f"Selected by validation macro F1: **{o['binary'].selected_model_id}**.", "",
              "| Model | Macro F1 | Precision | Recall | FPR | FNR | ROC AUC |",
              "|---|---|---|---|---|---|---|"]
    for _, r in o["binary"].test.iterrows():
        lines.append(f"| {r['model']} | {_fmt(r.macro_f1)} | {_fmt(r.attack_precision)} | "
                     f"{_fmt(r.attack_recall)} | {_fmt(r.false_positive_rate)} | "
                     f"{_fmt(r.false_negative_rate)} | {_fmt(r.get('roc_auc'))} |")
    lines += ["", "## E1. Original protocol: ten traffic categories", "",
              f"Selected by validation macro F1: **{o['multiclass'].selected_model_id}**.", "",
              "| Model | Macro F1 | Macro recall | Weighted F1 | Accuracy |", "|---|---|---|---|---|"]
    for _, r in o["multiclass"].test.iterrows():
        lines.append(f"| {r['model']} | {_fmt(r.macro_f1)} | {_fmt(r.macro_recall)} | "
                     f"{_fmt(r.weighted_f1)} | {_fmt(r.accuracy)} |")

    lines += ["", "## E3. Frozen validation-FPR budget "
              f"({b['budget']:.0%}; fit {b['fit_rows']:,} / validation {b['validation_rows']:,} rows)", "",
              "| Config | Rule | Threshold | Test recall | Test FPR | Precision | Macro F1 |",
              "|---|---|---|---|---|---|---|"]
    t = b["table"]
    for _, r in t[t.split == "published_test"].iterrows():
        lines.append(f"| {r.config} | {r.rule} | {_fmt(r.threshold, 6)} | {_fmt(r.attack_recall)} | "
                     f"{_fmt(r.false_positive_rate)} | {_fmt(r.attack_precision)} | {_fmt(r.macro_f1)} |")

    lines += ["", "### Per-family binary recall, random forest (42 predictors)", "",
              "| Family | Support | Default | Budget |", "|---|---|---|---|"]
    fam = b["family"]
    d = fam[(fam.config == "random_forest_42") & (fam.rule == "default_0.5")].set_index("family")
    g = fam[(fam.config == "random_forest_42") & (fam.rule == "validation_fpr_budget")].set_index("family")
    for name in ATTACK_FAMILIES:
        lines.append(f"| {name} | {int(d.loc[name, 'support']):,} | {_fmt(d.loc[name, 'recall'])} | "
                     f"{_fmt(g.loc[name, 'recall'])} |")

    lines += ["", "## E4. End-to-end pipeline (replay of the published test file)", "",
              "| Run | Alerts | Recall | FPR | Precision | Flows/s (this machine) |",
              "|---|---|---|---|---|---|"]
    for tag, p in metrics["pipeline_e2e"].items():
        m = p["binary"]
        lines.append(f"| {tag} | {p['alerts']:,} | {_fmt(m['attack_recall'])} | "
                     f"{_fmt(m['false_positive_rate'])} | {_fmt(m['attack_precision'])} | "
                     f"{p['throughput_flows_per_s']:,.0f} |")

    cmp = result["comparison"]
    lines += ["", "## Comparison with values printed in the article", "",
              f"{(cmp.status == 'match').sum()} of {len(cmp)} compared values match within the stated "
              "tolerance. Differences are listed below (empty = none).", ""]
    diff = cmp[cmp.status != "match"]
    if diff.empty:
        lines.append("_No differences._")
    else:
        lines += ["| Group | Item | Metric | Article | This run | Abs. diff |", "|---|---|---|---|---|---|"]
        lines += [f"| {r.group} | {r.item} | {r.metric} | {_fmt(r.article, 6)} | {_fmt(r.this_run, 6)} | "
                  f"{_fmt(r.abs_diff, 6)} |" for _, r in diff.iterrows()]
    lines += ["", "Figures: `results/figures/`, full table: `results/article_comparison.csv`.", ""]
    return "\n".join(lines)
