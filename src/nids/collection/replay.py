"""Event source: replays recorded flow records in batches.

This stands in for a live collector. Live packet capture / flow export is NOT
implemented; the source reads flow records that already carry the 42 UNSW-NB15
predictors. Replay makes the experiment reproducible.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pandas as pd

from nids.data.loader import read_flows
from nids.schema import FEATURES, ID_COLUMN, validate_features


class CsvFlowSource:
    def __init__(self, path: Path, batch_size: int = 5000):
        if batch_size <= 0:
            raise ValueError("batch_size must be positive")
        self.path = Path(path)
        self.batch_size = batch_size

    def load(self) -> pd.DataFrame:
        frame = read_flows(self.path)
        validate_features(frame, FEATURES)
        if ID_COLUMN not in frame.columns:  # events need a stable identifier
            frame.insert(0, ID_COLUMN, range(1, len(frame) + 1))
        return frame

    def batches(self) -> Iterator[pd.DataFrame]:
        frame = self.load()
        for start in range(0, len(frame), self.batch_size):
            yield frame.iloc[start:start + self.batch_size]
