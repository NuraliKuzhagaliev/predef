#!/usr/bin/env python
"""Reproducible UNSW-NB15 binary and multiclass intrusion-detection study."""

from __future__ import annotations

import argparse
import hashlib
import os
import json
import platform
import re
import time
import warnings
from pathlib import Path

# Some managed Windows VMs report zero physical cores. Tell loky the visible
# logical CPU count so sklearn/joblib can choose a sane worker count.
os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
import seaborn as sns
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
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
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler
from sklearn.dummy import DummyClassifier


SEED = 42
TASKS = ("binary", "multiclass")
MODEL_IDS = ("majority", "logistic_regression", "random_forest", "hist_gradient_boosting")
DISPLAY_NAMES = {
    "majority": "Majority baseline",
    "logistic_regression": "Logistic regression",
    "random_forest": "Random forest",
    "hist_gradient_boosting": "HistGradientBoosting",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, type=Path,
                        help="Folder containing the official UNSW_NB15 train and test CSV files")
    parser.add_argument("--output-dir", type=Path, default=Path("results"),
                        help="Directory for metrics, plots, and serialized selected models")
    parser.add_argument("--validation-size", type=float, default=0.20,
                        help="Stratified fraction of the official training set used for model selection")
    return parser.parse_args()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_data(data_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    train_path = data_dir / "UNSW_NB15_training-set.csv"
    test_path = data_dir / "UNSW_NB15_testing-set.csv"
    missing = [str(p) for p in (train_path, test_path) if not p.is_file()]
    if missing:
        raise FileNotFoundError("Required dataset file(s) not found: " + ", ".join(missing))

    train = pd.read_csv(train_path, low_memory=False)
    test = pd.read_csv(test_path, low_memory=False)
    if list(train.columns) != list(test.columns):
        raise ValueError("Training and testing files have different columns or column order.")
    required = {"id", "attack_cat", "label"}
    if not required.issubset(train.columns):
        raise ValueError(f"Expected columns are missing: {sorted(required - set(train.columns))}")
    if train.isna().any().any() or test.isna().any().any():
        raise ValueError("Unexpected missing values found; review the source files before fitting.")
    if not set(train["label"].unique()).issubset({0, 1}):
        raise ValueError("The binary label must contain only 0 and 1.")
    if set(train["attack_cat"].unique()) != set(test["attack_cat"].unique()):
        raise ValueError("Train and test attack-category sets do not match.")
    return train, test


def get_xy(train: pd.DataFrame, test: pd.DataFrame, task: str):
    if task == "binary":
        target = "label"
        drop = ["id", "label", "attack_cat"]
    else:
        target = "attack_cat"
        drop = ["id", "label", "attack_cat"]
    feature_columns = [column for column in train.columns if column not in drop]
    x_train = train.loc[:, feature_columns].copy()
    x_test = test.loc[:, feature_columns].copy()
    y_train = train[target].copy()
    y_test = test[target].copy()
    if task == "binary":
        y_train = y_train.astype("int8")
        y_test = y_test.astype("int8")
    else:
        y_train = y_train.astype(str).str.strip()
        y_test = y_test.astype(str).str.strip()
    return x_train, y_train, x_test, y_test


def build_pipeline(model_id: str, task: str, x: pd.DataFrame) -> Pipeline:
    categorical = list(x.select_dtypes(include=["object", "string", "category"]).columns)
    numeric = [column for column in x.columns if column not in categorical]

    if model_id == "majority":
        return Pipeline([("classifier", DummyClassifier(strategy="most_frequent"))])

    if model_id == "logistic_regression":
        preprocess = ColumnTransformer(
            [
                ("numeric", Pipeline([
                    ("imputer", SimpleImputer(strategy="median")),
                    ("scale", StandardScaler()),
                ]), numeric),
                ("categorical", Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("onehot", OneHotEncoder(handle_unknown="ignore")),
                ]), categorical),
            ],
            sparse_threshold=0.3,
        )
        classifier = LogisticRegression(
            C=1.0,
            class_weight="balanced",
            max_iter=600,
            solver="lbfgs",
            random_state=SEED,
            tol=1e-4,
        )
        return Pipeline([("preprocess", preprocess), ("classifier", classifier)])

    if model_id == "random_forest":
        preprocess = ColumnTransformer(
            [
                ("numeric", SimpleImputer(strategy="median"), numeric),
                ("categorical", Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("onehot", OneHotEncoder(handle_unknown="ignore")),
                ]), categorical),
            ],
            sparse_threshold=1.0,
        )
        classifier = RandomForestClassifier(
            n_estimators=60,
            max_features="sqrt",
            min_samples_leaf=2,
            class_weight="balanced_subsample",
            n_jobs=-1,
            random_state=SEED,
        )
        return Pipeline([("preprocess", preprocess), ("classifier", classifier)])

    if model_id == "hist_gradient_boosting":
        # Ordinal codes are explicitly declared categorical to the estimator; they are
        # never treated as ordered numeric measurements. Unknown test categories map to -1.
        categorical_positions = list(range(len(numeric), len(numeric) + len(categorical)))
        preprocess = ColumnTransformer(
            [
                ("numeric", SimpleImputer(strategy="median"), numeric),
                ("categorical", Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("ordinal", OrdinalEncoder(
                        handle_unknown="use_encoded_value",
                        unknown_value=-1,
                        encoded_missing_value=-1,
                    )),
                ]), categorical),
            ],
            sparse_threshold=0.0,
        )
        classifier = HistGradientBoostingClassifier(
            categorical_features=categorical_positions,
            class_weight="balanced",
            learning_rate=0.10,
            max_iter=120,
            max_leaf_nodes=31,
            min_samples_leaf=30,
            l2_regularization=1.0,
            early_stopping=True,
            random_state=SEED,
        )
        return Pipeline([("preprocess", preprocess), ("classifier", classifier)])

    raise ValueError(f"Unknown model id: {model_id}")


def get_probabilities(model: Pipeline, x: pd.DataFrame, task: str):
    if not hasattr(model, "predict_proba"):
        return None
    probabilities = model.predict_proba(x)
    if task == "binary":
        class_order = list(model.classes_)
        positive_column = class_order.index(1)
        return probabilities[:, positive_column]
    return probabilities


def evaluate(model: Pipeline, x: pd.DataFrame, y: pd.Series, task: str) -> tuple[dict, np.ndarray]:
    predicted = model.predict(x)
    probabilities = get_probabilities(model, x, task)
    macro_precision, macro_recall, macro_f1, _ = precision_recall_fscore_support(
        y, predicted, average="macro", zero_division=0
    )
    weighted_f1 = f1_score(y, predicted, average="weighted", zero_division=0)
    row = {
        "accuracy": accuracy_score(y, predicted),
        "balanced_accuracy": balanced_accuracy_score(y, predicted),
        "macro_precision": macro_precision,
        "macro_recall": macro_recall,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
    }
    if task == "binary":
        p, r, f, _ = precision_recall_fscore_support(
            y, predicted, average="binary", pos_label=1, zero_division=0
        )
        row.update({"attack_precision": p, "attack_recall": r, "attack_f1": f})
        if probabilities is not None:
            row["roc_auc"] = roc_auc_score(y, probabilities)
            row["average_precision"] = average_precision_score(y, probabilities)
    else:
        if probabilities is not None:
            row["macro_ovr_roc_auc"] = roc_auc_score(
                y, probabilities, multi_class="ovr", average="macro", labels=list(model.classes_)
            )
    return row, predicted


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def save_confusion(y_true, y_pred, labels, task: str, model_id: str, output_dir: Path) -> None:
    matrix = confusion_matrix(y_true, y_pred, labels=labels)
    pd.DataFrame(matrix, index=labels, columns=labels).to_csv(
        output_dir / f"confusion_matrix_{task}_{model_id}.csv", index=True
    )
    fig, ax = plt.subplots(figsize=(8 if len(labels) > 2 else 5.7,
                                   7 if len(labels) > 2 else 4.8), layout="constrained")
    if len(labels) > 2:
        row_sums = matrix.sum(axis=1, keepdims=True)
        normalized = np.divide(matrix, row_sums, out=np.zeros_like(matrix, dtype=float), where=row_sums != 0)
        sns.heatmap(normalized, annot=True, fmt=".2f", cmap="Blues", vmin=0, vmax=1,
                    xticklabels=labels, yticklabels=labels, cbar_kws={"label": "Recall share"}, ax=ax)
        ax.set_title("Normalized confusion matrix (row = true class)")
    else:
        sns.heatmap(matrix, annot=True, fmt="d", cmap="Blues", cbar=False,
                    xticklabels=["Normal (0)", "Attack (1)"],
                    yticklabels=["Normal (0)", "Attack (1)"], ax=ax)
        ax.set_title("Binary confusion matrix (counts)")
    ax.set_xlabel("Predicted class")
    ax.set_ylabel("True class")
    ax.tick_params(axis="x", rotation=35 if len(labels) > 2 else 0)
    ax.tick_params(axis="y", rotation=0)
    fig.savefig(output_dir / f"confusion_matrix_{task}_{model_id}.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def save_comparison(binary: pd.DataFrame, multi: pd.DataFrame, output_dir: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2), layout="constrained")
    binary_metrics = ["attack_recall", "attack_precision", "macro_f1", "roc_auc"]
    binary_labels = ["Attack recall", "Attack precision", "Macro F1", "ROC AUC"]
    multi_metrics = ["macro_recall", "macro_f1", "weighted_f1", "macro_ovr_roc_auc"]
    multi_labels = ["Macro recall", "Macro F1", "Weighted F1", "Macro OVR AUC"]
    colors = sns.color_palette("colorblind", n_colors=len(binary))
    for ax, table, keys, labels, title in (
        (axes[0], binary, binary_metrics, binary_labels, "Binary detection"),
        (axes[1], multi, multi_metrics, multi_labels, "Attack-category classification"),
    ):
        x = np.arange(len(keys))
        width = 0.78 / max(1, len(table))
        for i, (_, row) in enumerate(table.iterrows()):
            values = [row.get(key, np.nan) for key in keys]
            ax.bar(x - 0.39 + width / 2 + i * width, values, width,
                   label=DISPLAY_NAMES[row["model_id"]], color=colors[i])
        ax.set_xticks(x, labels, rotation=20, ha="right")
        ax.set_ylim(0, 1.04)
        ax.set_ylabel("Score")
        ax.set_title(title)
        ax.grid(axis="y", alpha=0.22)
        ax.set_axisbelow(True)
    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=4, frameon=False, fontsize=9)
    fig.suptitle("UNSW-NB15 held-out test performance", fontsize=14, fontweight="bold")
    fig.savefig(output_dir / "model_comparison_test.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def save_class_recall(y_true, y_pred, labels, model_id: str, output_dir: Path) -> None:
    report = classification_report(y_true, y_pred, labels=labels, output_dict=True,
                                   zero_division=0)
    frame = pd.DataFrame(report).T
    frame.to_csv(output_dir / f"classification_report_multiclass_{model_id}.csv", index=True)
    class_rows = frame.loc[[str(label) for label in labels]]
    fig, ax = plt.subplots(figsize=(8.5, 4.6), layout="constrained")
    sns.barplot(x=class_rows.index, y=class_rows["recall"], color="#3c78a8", ax=ax)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Recall")
    ax.set_xlabel("True attack category")
    ax.set_title(f"Per-class recall: {DISPLAY_NAMES[model_id]}")
    ax.tick_params(axis="x", rotation=30)
    ax.grid(axis="y", alpha=0.22)
    ax.set_axisbelow(True)
    fig.savefig(output_dir / f"per_class_recall_multiclass_{model_id}.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def run_task(task: str, train: pd.DataFrame, test: pd.DataFrame, args: argparse.Namespace):
    x_train, y_train, x_test, y_test = get_xy(train, test, task)
    fit_x, validation_x, fit_y, validation_y = train_test_split(
        x_train,
        y_train,
        test_size=args.validation_size,
        random_state=SEED,
        stratify=y_train,
    )

    validation_rows = []
    for model_id in MODEL_IDS:
        model = build_pipeline(model_id, task, fit_x)
        start = time.perf_counter()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            model.fit(fit_x, fit_y)
        fit_seconds = time.perf_counter() - start
        scores, _ = evaluate(model, validation_x, validation_y, task)
        validation_rows.append({
            "task": task,
            "model_id": model_id,
            "model": DISPLAY_NAMES[model_id],
            "validation_fit_seconds": fit_seconds,
            "validation_rows": len(validation_y),
            **scores,
            "fit_warning_count": len(caught),
            "fit_warnings": " | ".join(str(item.message) for item in caught[:3]),
        })

    validation_table = pd.DataFrame(validation_rows).sort_values(
        ["macro_f1", "attack_recall" if task == "binary" else "macro_recall"], ascending=False
    ).reset_index(drop=True)
    selected_model_id = validation_table.iloc[0]["model_id"]

    test_rows = []
    final_models = {}
    test_predictions = {}
    for model_id in MODEL_IDS:
        model = build_pipeline(model_id, task, x_train)
        start = time.perf_counter()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            model.fit(x_train, y_train)
        fit_seconds = time.perf_counter() - start
        scores, predicted = evaluate(model, x_test, y_test, task)
        test_rows.append({
            "task": task,
            "model_id": model_id,
            "model": DISPLAY_NAMES[model_id],
            "selected_on_validation": model_id == selected_model_id,
            "test_fit_seconds": fit_seconds,
            "test_rows": len(y_test),
            **scores,
            "fit_warning_count": len(caught),
            "fit_warnings": " | ".join(str(item.message) for item in caught[:3]),
        })
        final_models[model_id] = model
        test_predictions[model_id] = predicted

    validation_table.to_csv(args.output_dir / f"metrics_{task}_validation.csv", index=False)
    test_table = pd.DataFrame(test_rows).sort_values("macro_f1", ascending=False).reset_index(drop=True)
    test_table.to_csv(args.output_dir / f"metrics_{task}_test.csv", index=False)

    selected_model = final_models[selected_model_id]
    selected_prediction = test_predictions[selected_model_id]
    labels = list(selected_model.classes_)
    save_confusion(y_test, selected_prediction, labels, task, selected_model_id, args.output_dir)
    if task == "multiclass":
        save_class_recall(y_test, selected_prediction, labels, selected_model_id, args.output_dir)
    model_path = args.output_dir / f"{task}_selected_model.joblib"
    joblib.dump({
        "task": task,
        "model_id": selected_model_id,
        "display_name": DISPLAY_NAMES[selected_model_id],
        "seed": SEED,
        "features": list(x_train.columns),
        "estimator": selected_model,
    }, model_path, compress=3)

    return validation_table, test_table, selected_model_id, model_path


def write_metadata(train: pd.DataFrame, test: pd.DataFrame, data_dir: Path, output_dir: Path):
    files = {}
    for name in ("UNSW_NB15_training-set.csv", "UNSW_NB15_testing-set.csv"):
        path = data_dir / name
        files[name] = {"bytes": path.stat().st_size, "sha256": sha256(path)}
    metadata = {
        "dataset": "UNSW-NB15 official training/testing partition",
        "seed": SEED,
        "train_rows": len(train),
        "test_rows": len(test),
        "train_columns_including_id_and_labels": len(train.columns),
        "predictor_count_after_dropping_id_and_labels": len(train.columns) - 3,
        "train_missing_values": int(train.isna().sum().sum()),
        "test_missing_values": int(test.isna().sum().sum()),
        "train_duplicate_rows": int(train.duplicated().sum()),
        "test_duplicate_rows": int(test.duplicated().sum()),
        "binary_train_counts": {str(k): int(v) for k, v in train["label"].value_counts().sort_index().items()},
        "binary_test_counts": {str(k): int(v) for k, v in test["label"].value_counts().sort_index().items()},
        "attack_train_counts": {str(k): int(v) for k, v in train["attack_cat"].value_counts().items()},
        "attack_test_counts": {str(k): int(v) for k, v in test["attack_cat"].value_counts().items()},
        "files": files,
        "software": {
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
        },
    }
    (output_dir / "experiment_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def main() -> None:
    args = parse_args()
    if not 0.05 <= args.validation_size <= 0.4:
        raise ValueError("--validation-size must be between 0.05 and 0.4.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    train, test = load_data(args.data_dir)
    write_metadata(train, test, args.data_dir, args.output_dir)

    outputs = {}
    for task in TASKS:
        validation_table, test_table, selected_model_id, model_path = run_task(task, train, test, args)
        outputs[task] = {
            "selected_model_id": selected_model_id,
            "validation_macro_f1": float(validation_table.iloc[0]["macro_f1"]),
            "test_macro_f1": float(test_table.loc[test_table.model_id == selected_model_id, "macro_f1"].iloc[0]),
            "model_path": str(model_path),
        }
        print(f"\n{task.upper()} selected on validation: {DISPLAY_NAMES[selected_model_id]}")
        print(test_table[["model", "accuracy", "macro_f1", "balanced_accuracy"]].to_string(index=False))

    binary = pd.read_csv(args.output_dir / "metrics_binary_test.csv")
    multi = pd.read_csv(args.output_dir / "metrics_multiclass_test.csv")
    save_comparison(binary, multi, args.output_dir)
    (args.output_dir / "selected_models.json").write_text(
        json.dumps(outputs, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\nArtifacts written to: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
