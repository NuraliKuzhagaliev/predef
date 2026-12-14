"""Detection accuracy on the real UNSW-NB15 files.

These tests check that this repository reproduces the numbers printed in the article.
They are skipped when ``datasets/unsw-nb15`` has no CSV files. Expected values come from
``config/article_reference.json`` (copied from the article text), never from this code.
"""

from __future__ import annotations

import json

import pytest

from nids.config import ROOT, Paths
from nids.data.audit import audit_overlap_and_duplicates
from nids.data.loader import load_unsw
from nids.detection import Detector
from nids.evaluation.metrics import binary_metrics
from nids.schema import FEATURES

pytestmark = pytest.mark.integration

REF = json.loads((ROOT / "config" / "article_reference.json").read_text(encoding="utf-8"))
TOL = REF["_tolerance_abs"]


@pytest.fixture(scope="module")
def data(real_data_dir):
    return load_unsw(real_data_dir)


def test_dataset_sizes_and_attack_shares(data):
    train, test = data
    assert (len(train), len(test)) == (175_341, 82_332)
    audit = audit_overlap_and_duplicates(train, test)
    assert round(100 * audit["attack_share_train"], 2) == 68.06
    assert round(100 * audit["attack_share_test"], 2) == 55.06


def test_audit_counts_equal_article(data):
    audit = audit_overlap_and_duplicates(*data)
    for key, expected in REF["audit"].items():
        assert audit[key] == expected, key


def test_pretrained_article_forest_reproduces_reported_binary_scores(data):
    path = Paths().models_dir / "pretrained" / "binary_selected_model.joblib"
    if not path.is_file():
        pytest.skip("article model not present in models/pretrained")
    _, test = data
    detector = Detector.load(path)
    score = detector.attack_score(test)
    m = binary_metrics(test["label"], detector.decide(score, 0.5), score)
    expected = REF["original_binary_test"]["random_forest"]
    for metric, value in expected.items():
        assert m[metric] == pytest.approx(value, abs=TOL), metric
    assert (m["tp"], m["fn"], m["fp"]) == (44399, 933, 8358)  # counts stated in article 5.2


def test_pretrained_forest_uses_the_42_schema_columns():
    path = Paths().models_dir / "pretrained" / "binary_selected_model.joblib"
    if not path.is_file():
        pytest.skip("article model not present in models/pretrained")
    assert Detector.load(path).features == list(FEATURES)
