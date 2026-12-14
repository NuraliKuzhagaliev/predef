"""Validation-constrained operating point (article Section 4.4)."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_curve


def select_threshold(y_true, score, budget: float = 0.01) -> float:
    """Threshold maximising recall subject to empirical FPR <= ``budget``.

    Rule: ``score >= threshold`` raises an alert. Equal scores stay together; among equal
    recall the highest threshold is chosen, which includes the "no alert" option (``inf``).
    """
    if not 0.0 <= budget <= 1.0:
        raise ValueError("budget must be within [0, 1]")
    y_true = np.asarray(y_true)
    if set(np.unique(y_true)) != {0, 1}:
        raise ValueError("select_threshold needs both classes (0 and 1) in y_true")
    fpr, tpr, thresholds = roc_curve(y_true, np.asarray(score), drop_intermediate=False)
    admissible = np.flatnonzero(fpr <= budget)  # always contains the first (no-alert) point
    best = admissible[np.argmax(tpr[admissible])]
    return float(thresholds[best])
