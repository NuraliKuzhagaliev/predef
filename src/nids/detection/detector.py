"""Detector: a fitted pipeline plus its feature list and optional frozen threshold.

The bundle format (a ``dict`` serialised with joblib) is the same as the one used by
the original prototype, so the models shipped with the article can be loaded too.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from nids.schema import FEATURES, validate_features


class Detector:
    def __init__(self, estimator: Any, features: list[str], task: str, display_name: str = "",
                 threshold: float = 0.5, meta: dict | None = None):
        if task not in ("binary", "multiclass"):
            raise ValueError("task must be 'binary' or 'multiclass'")
        self.estimator = estimator
        self.features = list(features)
        self.task = task
        self.display_name = display_name or type(estimator).__name__
        self.threshold = float(threshold)
        self.meta = meta or {}

    # ---- persistence -------------------------------------------------------------
    @classmethod
    def load(cls, path: Path) -> Detector:
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(
                f"Model file not found: {path}. Train one with `python -m nids train`."
            )
        bundle = joblib.load(path)
        if not isinstance(bundle, dict) or "estimator" not in bundle:
            raise ValueError(f"{path} is not a detector bundle (missing 'estimator').")
        return cls(
            bundle["estimator"], bundle.get("features", list(FEATURES)), bundle.get("task", "binary"),
            bundle.get("display_name", ""), bundle.get("threshold", 0.5),
            {k: v for k, v in bundle.items()
             if k not in {"estimator", "features", "task", "display_name", "threshold"}},
        )

    def save(self, path: Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"estimator": self.estimator, "features": self.features, "task": self.task,
                     "display_name": self.display_name, "threshold": self.threshold,
                     **self.meta}, path, compress=3)

    # ---- inference ---------------------------------------------------------------
    @property
    def classes_(self) -> list:
        return list(self.estimator.classes_)

    def _x(self, frame: pd.DataFrame) -> pd.DataFrame:
        validate_features(frame, self.features)
        return frame.loc[:, self.features]

    def attack_score(self, frame: pd.DataFrame) -> np.ndarray:
        """Probability-like attack score of the binary model (not a calibrated probability)."""
        if self.task != "binary":
            raise ValueError("attack_score is defined for the binary detector only")
        proba = self.estimator.predict_proba(self._x(frame))
        return proba[:, self.classes_.index(1)]

    def decide(self, score: np.ndarray, threshold: float | None = None) -> np.ndarray:
        """Binary decision ``score >= threshold`` (1 = attack)."""
        limit = self.threshold if threshold is None else threshold
        return (np.asarray(score) >= limit).astype(int)

    def family(self, frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Predicted traffic category and the probability assigned to it (multiclass model)."""
        if self.task != "multiclass":
            raise ValueError("family is defined for the multiclass detector only")
        proba = self.estimator.predict_proba(self._x(frame))
        index = proba.argmax(axis=1)
        return np.asarray(self.classes_, dtype=object)[index], proba[np.arange(len(index)), index]
