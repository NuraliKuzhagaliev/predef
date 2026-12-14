"""Group-aware validation splits (article Section 4.4).

scikit-learn 1.7.0 ``StratifiedGroupKFold(shuffle=True)`` shuffles per-group class
counts without updating row-to-group membership. This module applies a consistent
random permutation to group ids and then calls the splitter with ``shuffle=False``,
which is algebraically the upstream correction (scikit-learn PR 32540). No installed
library file is modified.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.utils import check_random_state

from nids.schema import FEATURES


def predictor_groups(frame: pd.DataFrame, features: Sequence[str] = FEATURES) -> np.ndarray:
    """Integer group id per row; rows with exactly equal predictor vectors share an id."""
    codes, _ = pd.factorize(pd.MultiIndex.from_frame(frame[list(features)]), sort=False)
    return codes


def corrected_group_folds(
    y, groups, seed: int = 42, n_splits: int = 5
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Yield ``(fit_idx, validation_idx)`` with no group crossing the boundary."""
    y, groups = np.asarray(y), np.asarray(groups)
    if y.ndim != 1 or groups.ndim != 1 or len(y) != len(groups):
        raise ValueError("Expected equal-length one-dimensional y and groups")
    _, group_index = np.unique(groups, return_inverse=True)
    count = int(group_index.max()) + 1
    permutation = check_random_state(seed).permutation(count)
    inverse = np.empty(count, dtype=np.int64)
    inverse[permutation] = np.arange(count)
    consistent = inverse[group_index]
    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=False)
    for fit, validation in splitter.split(np.zeros((len(y), 1)), y, consistent):
        if np.intersect1d(groups[fit], groups[validation]).size:
            raise AssertionError("A predictor group crosses the fit/validation boundary")
        yield fit, validation
