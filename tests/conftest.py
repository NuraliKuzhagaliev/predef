"""Shared fixtures.

``synthetic_flows`` builds a *test fixture* with the UNSW-NB15 column layout and
class-separable values. It exists only to exercise code paths quickly; no result in
this project is computed from it. Tests marked ``integration`` use the real files.
"""

from __future__ import annotations

import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from nids.config import Paths
from nids.schema import (
    ATTACK_FAMILIES,
    BINARY_TARGET,
    CATEGORICAL_FEATURES,
    CATEGORY_TARGET,
    FEATURES,
)


def make_flows(n: int = 600, seed: int = 0, attack_share: float = 0.5) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    is_attack = rng.random(n) < attack_share
    family = np.where(is_attack, rng.choice(["DoS", "Exploits", "Generic"], n), "Normal")
    data: dict[str, np.ndarray] = {}
    for name in FEATURES:
        if name in CATEGORICAL_FEATURES:
            continue
        base = rng.normal(0, 1, n) + 2.5 * is_attack * (zlib.crc32(name.encode()) % 3 == 0)
        data[name] = np.round(base, 3)
    data["proto"] = rng.choice(["tcp", "udp", "icmp"], n)
    data["service"] = rng.choice(["-", "http", "dns"], n)
    data["state"] = rng.choice(["FIN", "INT", "CON"], n)
    frame = pd.DataFrame(data)[list(FEATURES)]
    frame.insert(0, "id", np.arange(1, n + 1))
    frame[CATEGORY_TARGET] = family
    frame[BINARY_TARGET] = is_attack.astype(int)
    return frame


@pytest.fixture(scope="session")
def synthetic_flows() -> pd.DataFrame:
    return make_flows()


@pytest.fixture()
def flows_csv(tmp_path: Path, synthetic_flows: pd.DataFrame) -> Path:
    path = tmp_path / "flows.csv"
    synthetic_flows.to_csv(path, index=False)
    return path


@pytest.fixture(scope="session")
def real_data_dir() -> Path:
    path = Paths().data_dir
    if not (path / "UNSW_NB15_training-set.csv").is_file():
        pytest.skip("UNSW-NB15 CSV files not present in datasets/unsw-nb15")
    return path


@pytest.fixture(scope="session")
def families() -> tuple[str, ...]:
    return ATTACK_FAMILIES
