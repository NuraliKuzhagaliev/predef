"""Schema validation, data loading and error handling."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from nids.collection.replay import CsvFlowSource
from nids.data.loader import load_unsw, read_flows
from nids.schema import FEATURES, FEATURES_NO_TTL, SchemaError, validate_features


def test_feature_counts_match_article():
    assert len(FEATURES) == 42
    assert len(set(FEATURES)) == 42
    assert len(FEATURES_NO_TTL) == 39


def test_valid_frame_with_extra_columns_passes(synthetic_flows):
    validate_features(synthetic_flows)  # id/label/attack_cat are ignored


def test_missing_column_is_reported(synthetic_flows):
    with pytest.raises(SchemaError, match="sbytes"):
        validate_features(synthetic_flows.drop(columns=["sbytes"]))


def test_empty_frame_rejected(synthetic_flows):
    with pytest.raises(SchemaError, match="no flow records"):
        validate_features(synthetic_flows.iloc[0:0])


@pytest.mark.parametrize("bad", [np.nan, np.inf, "abc"])
def test_bad_numeric_cell_rejected(synthetic_flows, bad):
    frame = synthetic_flows.copy()
    frame["dur"] = frame["dur"].astype(object)
    frame.loc[0, "dur"] = bad
    with pytest.raises(SchemaError):
        validate_features(frame)


def test_read_flows_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_flows(tmp_path / "nope.csv")


def test_read_flows_empty_file(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("")
    with pytest.raises(SchemaError, match="empty"):
        read_flows(path)


def test_source_rejects_header_only_csv(tmp_path):
    path = tmp_path / "header.csv"
    path.write_text(",".join(FEATURES) + "\n")
    with pytest.raises(SchemaError):
        list(CsvFlowSource(path).batches())


def test_source_batches_cover_all_rows_and_add_ids(flows_csv, tmp_path, synthetic_flows):
    unlabeled = synthetic_flows.drop(columns=["id", "label", "attack_cat"])
    path = tmp_path / "noid.csv"
    unlabeled.to_csv(path, index=False)
    batches = list(CsvFlowSource(path, batch_size=250).batches())
    assert [len(b) for b in batches] == [250, 250, 100]
    assert pd.concat(batches)["id"].tolist() == list(range(1, 601))


def test_source_invalid_batch_size(flows_csv):
    with pytest.raises(ValueError):
        CsvFlowSource(flows_csv, batch_size=0)


def test_load_unsw_validates_split(tmp_path: Path, synthetic_flows):
    train, test = synthetic_flows.iloc[:400], synthetic_flows.iloc[400:]
    train.to_csv(tmp_path / "UNSW_NB15_training-set.csv", index=False)
    test.drop(columns=["sbytes"]).to_csv(tmp_path / "UNSW_NB15_testing-set.csv", index=False)
    with pytest.raises(SchemaError, match="different columns"):
        load_unsw(tmp_path)


def test_load_unsw_roundtrip(tmp_path: Path, synthetic_flows):
    synthetic_flows.iloc[:400].to_csv(tmp_path / "UNSW_NB15_training-set.csv", index=False)
    synthetic_flows.iloc[400:].to_csv(tmp_path / "UNSW_NB15_testing-set.csv", index=False)
    train, test = load_unsw(tmp_path)
    assert len(train) == 400 and len(test) == 200
