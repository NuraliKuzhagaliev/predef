"""Metrics used in the experiment.

Chosen because the article argues that accuracy alone hides the trade-off between
missed attacks and false alerts: attack recall (detection rate), false-positive rate,
precision, macro F1 and per-family recall are reported together.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
    roc_auc_score,
)


def confusion_counts(y_true, y_pred) -> dict[str, int]:
    """TN, FP, FN, TP for labels {0, 1}."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}


def _safe_div(a: float, b: float) -> float:
    return float(a / b) if b else float("nan")


def binary_metrics(y_true, y_pred, score=None) -> dict[str, float]:
    """Attack-detection metrics. ``score`` (attack score) adds ROC AUC and average precision."""
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    c = confusion_counts(y_true, y_pred)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="binary", pos_label=1, zero_division=0
    )
    out: dict[str, float] = {
        **c,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "attack_precision": float(precision),
        "attack_recall": float(recall),  # = detection rate = 1 - FNR
        "attack_f1": float(f1),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "false_positive_rate": _safe_div(c["fp"], c["fp"] + c["tn"]),
        "false_negative_rate": _safe_div(c["fn"], c["fn"] + c["tp"]),
    }
    if score is not None and len(np.unique(y_true)) == 2:
        out["roc_auc"] = float(roc_auc_score(y_true, score))
        out["average_precision"] = float(average_precision_score(y_true, score))
    return out


def multiclass_metrics(y_true, y_pred, proba=None, labels=None) -> dict[str, float]:
    out = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
    }
    _, macro_recall, _, _ = precision_recall_fscore_support(
        y_true, y_pred, average="macro", zero_division=0
    )
    out["macro_recall"] = float(macro_recall)
    if proba is not None and labels is not None:
        out["macro_ovr_roc_auc"] = float(roc_auc_score(
            y_true, proba, multi_class="ovr", average="macro", labels=list(labels)))
    return out


def family_recall(families: pd.Series, y_true_binary, decision) -> pd.DataFrame:
    """Binary detection recall per true attack family (the family is used only for scoring)."""
    frame = pd.DataFrame({"family": np.asarray(families), "truth": np.asarray(y_true_binary),
                          "alert": np.asarray(decision)})
    attacks = frame[frame["truth"] == 1]
    grouped = attacks.groupby("family")["alert"].agg(support="size", detected="sum")
    grouped["missed"] = grouped["support"] - grouped["detected"]
    grouped["recall"] = grouped["detected"] / grouped["support"]
    return grouped.reset_index()
