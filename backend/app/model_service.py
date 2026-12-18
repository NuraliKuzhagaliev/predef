"""Loads the saved detectors once and exposes their metadata."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

from app.settings import Settings
from nids.detection.detector import Detector
from nids.schema import ATTACK_FAMILIES, CATEGORICAL_FEATURES, FEATURES


def _sha8(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()[:8]


def _known_categories(estimator, features: list[str]) -> dict[str, set[str]]:
    """Category values seen in training, read from the fitted encoder (empty if not found)."""
    try:
        pipe = estimator if isinstance(estimator, Pipeline) else None
        transformer = next(s for _, s in pipe.steps if isinstance(s, ColumnTransformer))
        for _, fitted, cols in transformer.transformers_:
            if list(cols) == [f for f in features if f in CATEGORICAL_FEATURES]:
                encoder = fitted.steps[-1][1] if isinstance(fitted, Pipeline) else fitted
                return {c: {str(v) for v in cats}
                        for c, cats in zip(cols, encoder.categories_, strict=True)}
    except (StopIteration, AttributeError, TypeError):
        pass
    return {}


@dataclass
class ModelService:
    binary: Detector
    family: Detector
    version: str
    family_version: str
    known_categories: dict[str, set[str]]

    @classmethod
    def load(cls, settings: Settings) -> ModelService:
        binary = Detector.load(settings.binary_model)
        family = Detector.load(settings.family_model)
        return cls(binary, family, _sha8(settings.binary_model), _sha8(settings.family_model),
                   _known_categories(binary.estimator, binary.features))

    @property
    def threshold(self) -> float:
        return self.binary.threshold

    @property
    def name(self) -> str:
        return self.binary.display_name

    def score(self, model_frame: pd.DataFrame) -> np.ndarray:
        return self.binary.attack_score(model_frame)

    def predict_family(self, model_frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        return self.family.family(model_frame)

    def info(self) -> dict:
        meta = self.binary.meta
        return {
            "binary_model": {
                "name": self.binary.display_name, "version": self.version,
                "algorithm": type(self.binary.estimator.steps[-1][1]).__name__,
                "output": "attack score (probability-like, not calibrated)",
                "threshold": self.threshold,
                "threshold_rule": meta.get("rule", "score >= threshold"),
                "threshold_budget_fpr": meta.get("budget"),
                "fit_rows": meta.get("fit_rows"),
            },
            "family_model": {
                "name": self.family.display_name, "version": self.family_version,
                "algorithm": type(self.family.estimator.steps[-1][1]).__name__,
                "selection": self.family.meta.get("selection"),
                "classes": [str(c) for c in self.family.classes_],
                "applied_to": "flows flagged by the binary model only",
            },
            "features": [{"name": f, "type": "categorical" if f in CATEGORICAL_FEATURES else "numeric"}
                         for f in FEATURES],
            "attack_families": list(ATTACK_FAMILIES),
            "training_data": (
                f"UNSW-NB15 training-set CSV: fitted on {meta.get('fit_rows'):,} flows (80 % stratified "
                "split); the threshold was frozen on the 20 % validation split; the official "
                "testing-set CSV was not used for fitting or threshold selection"
                if meta.get("fit_rows") else "UNSW-NB15 training-set CSV"),
            "preprocessing": "fitted inside the saved scikit-learn Pipeline (median imputer / one-hot "
                             "encoder fitted on training data only)",
        }
