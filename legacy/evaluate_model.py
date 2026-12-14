"""Evaluate a saved UNSW-NB15 model against the official test CSV."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
    roc_auc_score,
)


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", choices=("binary", "multiclass"), default="binary")
    parser.add_argument("--test-csv", type=Path, default=ROOT / "data" / "UNSW_NB15_testing-set.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()

    bundle = joblib.load(ROOT / "models" / f"{args.task}_selected_model.joblib")
    model = bundle["estimator"]
    features = bundle["features"]
    test = pd.read_csv(args.test_csv, low_memory=False)
    missing = [column for column in features if column not in test.columns]
    if missing:
        raise ValueError("Test CSV is missing model features: " + ", ".join(missing))

    x = test.loc[:, features]
    target = "label" if args.task == "binary" else "attack_cat"
    if target not in test.columns:
        raise ValueError(f"Test CSV must include the ground-truth column '{target}'.")
    y = test[target].astype(int) if args.task == "binary" else test[target].astype(str).str.strip()
    predicted = model.predict(x)
    probabilities = model.predict_proba(x)
    labels = list(model.classes_)

    metrics = {
        "task": args.task,
        "model": bundle["display_name"],
        "rows": int(len(test)),
        "accuracy": float(accuracy_score(y, predicted)),
        "balanced_accuracy": float(balanced_accuracy_score(y, predicted)),
        "macro_f1": float(f1_score(y, predicted, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y, predicted, average="weighted", zero_division=0)),
    }
    if args.task == "binary":
        precision, recall, attack_f1, _ = precision_recall_fscore_support(
            y, predicted, average="binary", pos_label=1, zero_division=0
        )
        attack_column = labels.index(1)
        attack_probabilities = probabilities[:, attack_column]
        metrics.update({
            "attack_precision": float(precision),
            "attack_recall": float(recall),
            "attack_f1": float(attack_f1),
            "roc_auc": float(roc_auc_score(y, attack_probabilities)),
            "average_precision": float(average_precision_score(y, attack_probabilities)),
        })
    else:
        metrics["macro_ovr_roc_auc"] = float(roc_auc_score(
            y, probabilities, multi_class="ovr", average="macro", labels=labels
        ))

    report = classification_report(y, predicted, labels=labels, output_dict=True, zero_division=0)
    matrix = confusion_matrix(y, predicted, labels=labels)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    stem = f"evaluation_{args.task}"
    (args.output_dir / f"{stem}.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    pd.DataFrame(report).T.to_csv(args.output_dir / f"{stem}_classification_report.csv")
    pd.DataFrame(matrix, index=labels, columns=labels).to_csv(
        args.output_dir / f"{stem}_confusion_matrix.csv"
    )
    predictions = test[["id"]].copy() if "id" in test.columns else pd.DataFrame(index=test.index)
    predictions["true_label"] = y
    predictions["predicted_label"] = predicted
    if args.task == "binary":
        predictions["attack_probability"] = probabilities[:, labels.index(1)]
    predictions.to_csv(args.output_dir / f"{stem}_predictions.csv", index=False)

    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(f"\nDetailed files saved to: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
