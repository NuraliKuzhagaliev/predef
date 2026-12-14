"""Input audit: repeated predictor vectors and train/test overlap (article Section 4.4).

Exact matches are defined by equality of all predictor values, excluding the
identifier and both targets. A many-to-one merge against the *unique* training
vectors is used instead of hashing, so no collision assumption is needed.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from nids.schema import BINARY_TARGET, CATEGORY_TARGET, FEATURES, ID_COLUMN


def overlap_mask(
    test: pd.DataFrame, train: pd.DataFrame, features: Sequence[str] = FEATURES
) -> np.ndarray:
    """Boolean mask over ``test`` rows whose predictor vector also occurs in ``train``."""
    features = list(features)
    unique_train = train[features].drop_duplicates().assign(_seen=True)
    merged = test[features].merge(unique_train, on=features, how="left", validate="many_to_one")
    return merged["_seen"].notna().to_numpy(dtype=bool)  # NaN = no matching training vector


def _repeated(frame: pd.DataFrame, columns: Sequence[str]) -> int:
    """Rows that repeat an earlier row (each occurrence after the first)."""
    return int(frame.duplicated(subset=list(columns), keep="first").sum())


def _conflicting_groups(frame: pd.DataFrame, features: Sequence[str]) -> int:
    """Predictor-vector groups that carry more than one category label."""
    labels = frame.groupby(list(features), observed=True, sort=False)[CATEGORY_TARGET].nunique()
    return int((labels > 1).sum())


def audit_overlap_and_duplicates(
    train: pd.DataFrame, test: pd.DataFrame, features: Sequence[str] = FEATURES
) -> dict[str, int | float]:
    """Count repeated rows under three equality definitions and the train/test overlap."""
    features = list(features)
    all_columns = list(train.columns)
    without_id = [c for c in all_columns if c != ID_COLUMN]
    seen = overlap_mask(test, train, features)
    return {
        "train_rows": len(train),
        "test_rows": len(test),
        "repeated_all_columns_train": _repeated(train, all_columns),
        "repeated_all_columns_test": _repeated(test, all_columns),
        "repeated_without_id_train": _repeated(train, without_id),
        "repeated_without_id_test": _repeated(test, without_id),
        "repeated_predictors_train": _repeated(train, features),
        "repeated_predictors_test": _repeated(test, features),
        "unique_predictor_vectors_train": int(len(train) - _repeated(train, features)),
        "unique_predictor_vectors_test": int(len(test) - _repeated(test, features)),
        "label_conflict_groups_train": _conflicting_groups(train, features),
        "label_conflict_groups_test": _conflicting_groups(test, features),
        "test_rows_matching_train_vector": int(seen.sum()),
        "test_rows_matching_train_vector_pct": float(100.0 * seen.mean()),
        "test_rows_without_match": int((~seen).sum()),
        "attack_share_train": float(train[BINARY_TARGET].mean()),
        "attack_share_test": float(test[BINARY_TARGET].mean()),
    }
