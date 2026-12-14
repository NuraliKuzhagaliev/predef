"""Loading and validating the published UNSW-NB15 training/testing CSV files."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

from nids.schema import (
    BINARY_TARGET,
    CATEGORY_TARGET,
    FEATURES,
    ID_COLUMN,
    SchemaError,
    missing_columns,
)

TRAIN_FILE = "UNSW_NB15_training-set.csv"
TEST_FILE = "UNSW_NB15_testing-set.csv"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_flows(path: Path) -> pd.DataFrame:
    """Read a flow CSV, turning common I/O problems into explicit errors."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Flow file not found: {path}")
    try:
        frame = pd.read_csv(path, low_memory=False)
    except pd.errors.EmptyDataError as exc:
        raise SchemaError(f"Flow file is empty: {path}") from exc
    except pd.errors.ParserError as exc:
        raise SchemaError(f"Flow file is not valid CSV ({path}): {exc}") from exc
    return frame


def _validate_split(train: pd.DataFrame, test: pd.DataFrame) -> None:
    if list(train.columns) != list(test.columns):
        raise SchemaError("Training and testing files have different columns or column order.")
    required = [ID_COLUMN, BINARY_TARGET, CATEGORY_TARGET, *FEATURES]
    missing = missing_columns(train, required)
    if missing:
        raise SchemaError("Dataset files lack expected columns: " + ", ".join(missing))
    if train.isna().any().any() or test.isna().any().any():
        raise SchemaError("Unexpected missing values; inspect the source files before fitting.")
    if not set(train[BINARY_TARGET].unique()) <= {0, 1}:
        raise SchemaError("The binary label must contain only 0 and 1.")
    if set(train[CATEGORY_TARGET].unique()) != set(test[CATEGORY_TARGET].unique()):
        raise SchemaError("Train and test attack-category sets do not match.")


def load_unsw(data_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load the official training and testing files and validate them."""
    data_dir = Path(data_dir)
    train = read_flows(data_dir / TRAIN_FILE)
    test = read_flows(data_dir / TEST_FILE)
    _validate_split(train, test)
    for frame in (train, test):
        frame[CATEGORY_TARGET] = frame[CATEGORY_TARGET].astype(str).str.strip()
    return train, test
