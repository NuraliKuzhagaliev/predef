"""Pipelines, unknown categories, TTL ablation, grouped splits and the input audit."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from nids.data.audit import audit_overlap_and_duplicates, overlap_mask
from nids.preprocessing import MODEL_IDS, build_pipeline, corrected_group_folds, predictor_groups
from nids.schema import FEATURES, FEATURES_NO_TTL

pytestmark = pytest.mark.slow


@pytest.mark.parametrize("model_id", MODEL_IDS)
def test_every_pipeline_fits_and_predicts(model_id, synthetic_flows):
    model = build_pipeline(model_id, n_jobs=1).fit(synthetic_flows[list(FEATURES)],
                                                    synthetic_flows["label"])
    pred = model.predict(synthetic_flows[list(FEATURES)])
    assert set(np.unique(pred)) <= {0, 1}
    assert model.predict_proba(synthetic_flows[list(FEATURES)]).shape == (len(synthetic_flows), 2)


@pytest.mark.parametrize("model_id", ["logistic_regression", "random_forest", "hist_gradient_boosting"])
def test_unseen_category_at_inference_does_not_fail(model_id, synthetic_flows):
    model = build_pipeline(model_id, n_jobs=1).fit(synthetic_flows[list(FEATURES)],
                                                    synthetic_flows["label"])
    novel = synthetic_flows[list(FEATURES)].head(5).copy()
    novel["proto"] = "never-seen-protocol"
    assert len(model.predict(novel)) == 5


def test_ttl_ablation_builds_with_39_features(synthetic_flows):
    model = build_pipeline("random_forest", FEATURES_NO_TTL, n_jobs=1)
    model.fit(synthetic_flows[list(FEATURES_NO_TTL)], synthetic_flows["label"])
    assert model.named_steps["classifier"].n_features_in_ > 0


def test_unknown_model_id():
    with pytest.raises(ValueError, match="Unknown model id"):
        build_pipeline("svm")


def test_boosting_early_stopping_switch():
    on = build_pipeline("hist_gradient_boosting", early_stopping=True)
    off = build_pipeline("hist_gradient_boosting", early_stopping=False)
    assert on.named_steps["classifier"].early_stopping is True
    assert off.named_steps["classifier"].early_stopping is False


def test_group_folds_never_split_a_group():
    rng = np.random.default_rng(1)
    groups = rng.integers(0, 120, 1500)
    y = rng.choice(["a", "b", "c"], 1500)
    seen_validation = np.zeros(1500, dtype=int)
    for fit, val in corrected_group_folds(y, groups, seed=42, n_splits=5):
        assert not set(groups[fit]) & set(groups[val])
        assert len(fit) + len(val) == 1500
        seen_validation[val] += 1
    assert (seen_validation == 1).all()  # every row validated exactly once


def test_group_folds_are_deterministic_and_seed_dependent():
    rng = np.random.default_rng(2)
    groups, y = rng.integers(0, 80, 900), rng.choice(["a", "b"], 900)
    first = next(corrected_group_folds(y, groups, seed=7))[1]
    again = next(corrected_group_folds(y, groups, seed=7))[1]
    other = next(corrected_group_folds(y, groups, seed=8))[1]
    assert np.array_equal(first, again)
    assert not np.array_equal(first, other)


def test_group_folds_reject_bad_shapes():
    with pytest.raises(ValueError):
        next(corrected_group_folds(np.zeros(5), np.zeros(4)))


def test_predictor_groups_share_ids_for_equal_vectors(synthetic_flows):
    frame = pd.concat([synthetic_flows, synthetic_flows.head(10)], ignore_index=True)
    groups = predictor_groups(frame)
    assert len(set(groups)) == len(synthetic_flows)
    assert (groups[-10:] == groups[:10]).all()


def test_overlap_mask_and_audit_counts_on_constructed_data(synthetic_flows):
    train = synthetic_flows.iloc[:300].copy()
    test = pd.concat([synthetic_flows.iloc[300:400], train.head(7)], ignore_index=True)
    test["id"] = np.arange(1, len(test) + 1)
    mask = overlap_mask(test, train)
    assert mask.sum() == 7 and mask[-7:].all() and not mask[:100].any()

    dup_train = pd.concat([train, train.head(3)], ignore_index=True)
    dup_train.loc[dup_train.index[-3:], "id"] = [9001, 9002, 9003]
    audit = audit_overlap_and_duplicates(dup_train, test)
    assert audit["repeated_all_columns_train"] == 0       # ids differ
    assert audit["repeated_without_id_train"] == 3
    assert audit["repeated_predictors_train"] == 3
    assert audit["test_rows_matching_train_vector"] == 7


def test_audit_counts_label_conflicts(synthetic_flows):
    train = synthetic_flows.iloc[:50].copy()
    clone = train.head(1).copy()
    clone["attack_cat"] = "Worms"
    clone["id"] = 999
    train = pd.concat([train, clone], ignore_index=True)
    assert audit_overlap_and_duplicates(train, synthetic_flows.iloc[50:100])[
        "label_conflict_groups_train"] == 1
