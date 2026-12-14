"""Preprocessing + classifier pipelines (article Section 4.2).

Every transformation is part of a scikit-learn ``Pipeline`` so it is fitted on
the fitting subset only. Hyperparameters are the fixed baselines of the article;
no search is performed.
"""

from __future__ import annotations

from collections.abc import Sequence

from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from nids.schema import CATEGORICAL_FEATURES, FEATURES

SEED = 42
MODEL_IDS = ("majority", "logistic_regression", "random_forest", "hist_gradient_boosting")
DISPLAY_NAMES = {
    "majority": "Majority baseline",
    "logistic_regression": "Logistic regression",
    "random_forest": "Random forest",
    "hist_gradient_boosting": "Histogram gradient boosting",
}


def _split_columns(features: Sequence[str]) -> tuple[list[str], list[str]]:
    categorical = [f for f in features if f in CATEGORICAL_FEATURES]
    numeric = [f for f in features if f not in CATEGORICAL_FEATURES]
    return numeric, categorical


def build_pipeline(
    model_id: str,
    features: Sequence[str] = FEATURES,
    *,
    seed: int = SEED,
    n_jobs: int = -1,
    early_stopping: bool = True,
) -> Pipeline:
    """Build one of the four configurations. ``features`` order defines column order.

    ``early_stopping=False`` reproduces the article's fixed-120-iteration boosting control.
    """
    numeric, categorical = _split_columns(list(features))
    if model_id == "majority":
        return Pipeline([("classifier", DummyClassifier(strategy="most_frequent"))])

    if model_id == "logistic_regression":
        preprocess = ColumnTransformer(
            [
                ("numeric", Pipeline([("imputer", SimpleImputer(strategy="median")),
                                      ("scale", StandardScaler())]), numeric),
                ("categorical", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                                          ("onehot", OneHotEncoder(handle_unknown="ignore"))]),
                 categorical),
            ],
            sparse_threshold=0.3,
        )
        classifier = LogisticRegression(
            C=1.0, class_weight="balanced", max_iter=600, solver="lbfgs",
            random_state=seed, tol=1e-4,
        )
    elif model_id == "random_forest":
        preprocess = ColumnTransformer(
            [
                ("numeric", SimpleImputer(strategy="median"), numeric),
                ("categorical", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                                          ("onehot", OneHotEncoder(handle_unknown="ignore"))]),
                 categorical),
            ],
            sparse_threshold=1.0,
        )
        classifier = RandomForestClassifier(
            n_estimators=60, max_features="sqrt", min_samples_leaf=2,
            class_weight="balanced_subsample", n_jobs=n_jobs, random_state=seed,
        )
    elif model_id == "hist_gradient_boosting":
        # Ordinal codes are declared categorical to the estimator; unknown categories -> -1.
        positions = list(range(len(numeric), len(numeric) + len(categorical)))
        preprocess = ColumnTransformer(
            [
                ("numeric", SimpleImputer(strategy="median"), numeric),
                ("categorical", Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("ordinal", OrdinalEncoder(handle_unknown="use_encoded_value",
                                               unknown_value=-1, encoded_missing_value=-1)),
                ]), categorical),
            ],
            sparse_threshold=0.0,
        )
        classifier = HistGradientBoostingClassifier(
            categorical_features=positions or None, class_weight="balanced",
            learning_rate=0.10, max_iter=120, max_leaf_nodes=31, min_samples_leaf=30,
            l2_regularization=1.0, early_stopping=early_stopping, random_state=seed,
        )
    else:
        raise ValueError(f"Unknown model id {model_id!r}; expected one of {MODEL_IDS}")
    return Pipeline([("preprocess", preprocess), ("classifier", classifier)])
