"""Metrics are checked against hand-computed values; thresholds against their definition."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from nids.detection.threshold import select_threshold
from nids.evaluation.metrics import binary_metrics, confusion_counts, family_recall, multiclass_metrics


def test_confusion_counts_and_rates_by_hand():
    y = [0, 0, 0, 0, 1, 1, 1, 1, 1, 1]
    p = [0, 0, 1, 1, 1, 1, 1, 1, 0, 0]  # TN=2 FP=2 FN=2 TP=4
    c = confusion_counts(y, p)
    assert c == {"tn": 2, "fp": 2, "fn": 2, "tp": 4}
    m = binary_metrics(y, p)
    assert m["false_positive_rate"] == pytest.approx(0.5)
    assert m["false_negative_rate"] == pytest.approx(1 / 3)
    assert m["attack_recall"] == pytest.approx(4 / 6)
    assert m["attack_precision"] == pytest.approx(4 / 6)
    assert m["accuracy"] == pytest.approx(0.6)
    assert m["attack_recall"] + m["false_negative_rate"] == pytest.approx(1.0)


def test_majority_attack_predictor_has_fpr_one():
    m = binary_metrics([0, 0, 1, 1], [1, 1, 1, 1])
    assert m["false_positive_rate"] == 1.0 and m["attack_recall"] == 1.0


def test_no_negatives_gives_nan_fpr_not_exception():
    m = binary_metrics([1, 1, 1], [1, 0, 1])
    assert np.isnan(m["false_positive_rate"])


def test_scores_add_ranking_metrics():
    y = [0, 0, 1, 1]
    m = binary_metrics(y, [0, 0, 1, 1], score=[0.1, 0.2, 0.8, 0.9])
    assert m["roc_auc"] == 1.0 and m["average_precision"] == 1.0


def test_multiclass_macro_f1_perfect_and_wrong():
    assert multiclass_metrics(["a", "b"], ["a", "b"])["macro_f1"] == 1.0
    assert multiclass_metrics(["a", "b"], ["b", "a"])["macro_f1"] == 0.0


def test_family_recall_uses_family_only_for_scoring():
    families = pd.Series(["Normal", "DoS", "DoS", "Fuzzers", "Fuzzers", "Fuzzers"])
    truth = [0, 1, 1, 1, 1, 1]
    alert = [1, 1, 0, 1, 0, 0]
    table = family_recall(families, truth, alert).set_index("family")
    assert "Normal" not in table.index
    assert table.loc["DoS", "recall"] == pytest.approx(0.5)
    assert table.loc["Fuzzers", "missed"] == 2


# ---- threshold ------------------------------------------------------------------------
def _scores(seed=0, n=4000):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, n)
    return y, np.clip(rng.normal(0.3 + 0.4 * y, 0.2), 0, 1)


@pytest.mark.parametrize("budget", [0.0, 0.001, 0.01, 0.1, 1.0])
def test_threshold_respects_fpr_budget(budget):
    y, s = _scores()
    t = select_threshold(y, s, budget)
    alert = s >= t
    fpr = alert[y == 0].mean() if np.isfinite(t) else 0.0
    assert fpr <= budget + 1e-12


def test_threshold_recall_is_maximal_among_admissible_thresholds():
    y, s = _scores(1)
    budget = 0.05
    t = select_threshold(y, s, budget)
    best = (s[y == 1] >= t).mean()
    for candidate in np.unique(s):
        if (s[y == 0] >= candidate).mean() <= budget:
            assert (s[y == 1] >= candidate).mean() <= best + 1e-12


def test_larger_budget_never_reduces_recall():
    y, s = _scores(2)
    recalls = [(s[y == 1] >= select_threshold(y, s, b)).mean() for b in (0.001, 0.01, 0.05, 0.2)]
    assert recalls == sorted(recalls)


def test_threshold_zero_budget_can_choose_no_alert():
    y = np.array([0, 0, 1, 1])
    s = np.array([0.9, 0.2, 0.8, 0.7])  # the highest score is a normal flow
    assert np.isposinf(select_threshold(y, s, 0.0))


def test_threshold_validates_input():
    with pytest.raises(ValueError):
        select_threshold([0, 1], [0.1, 0.9], budget=1.5)
    with pytest.raises(ValueError, match="both classes"):
        select_threshold([1, 1, 1], [0.1, 0.9, 0.5])
