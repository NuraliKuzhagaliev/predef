"""Original model-selection protocol (article Section 4.3).

For each task the training file is split once, 80 % fitting / 20 % validation
(seed 42, stratified by the task target). The configuration with the highest
validation macro F1 is selected, refitted on the complete training file and scored
once on the published test file at the default decision rule.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from nids.detection.detector import Detector
from nids.evaluation.metrics import binary_metrics, multiclass_metrics
from nids.preprocessing.pipelines import DISPLAY_NAMES, MODEL_IDS, SEED, build_pipeline
from nids.schema import BINARY_TARGET, CATEGORY_TARGET, FEATURES

TARGET = {"binary": BINARY_TARGET, "multiclass": CATEGORY_TARGET}


@dataclass
class TaskOutcome:
    task: str
    selected_model_id: str
    validation: pd.DataFrame      # one row per model
    test: pd.DataFrame            # one row per model
    selected: Detector            # refitted on the full training file
    test_predictions: pd.DataFrame  # selected model, row level (id, truth, prediction, score)
    test_confusion_labels: list


def _score_model(task: str, model, x: pd.DataFrame, y: pd.Series) -> tuple[dict, np.ndarray, np.ndarray]:
    predicted = model.predict(x)
    proba = model.predict_proba(x)
    if task == "binary":
        score = proba[:, list(model.classes_).index(1)]
        return binary_metrics(y, predicted, score), predicted, score
    return multiclass_metrics(y, predicted, proba, list(model.classes_)), predicted, proba


def run_task(task: str, train: pd.DataFrame, test: pd.DataFrame, *, seed: int = SEED,
             validation_size: float = 0.20, model_ids=MODEL_IDS, n_jobs: int = -1,
             log=print) -> TaskOutcome:
    target = TARGET[task]
    x_train, y_train = train[list(FEATURES)], train[target]
    x_test, y_test = test[list(FEATURES)], test[target]
    if task == "binary":
        y_train, y_test = y_train.astype("int8"), y_test.astype("int8")

    fit_idx, val_idx = train_test_split(
        np.arange(len(train)), test_size=validation_size, random_state=seed, stratify=y_train)
    val_rows, test_rows, fitted = [], [], {}
    for model_id in model_ids:
        started = time.perf_counter()
        model = build_pipeline(model_id, n_jobs=n_jobs).fit(x_train.iloc[fit_idx], y_train.iloc[fit_idx])
        v_metrics, _, _ = _score_model(task, model, x_train.iloc[val_idx], y_train.iloc[val_idx])
        val_rows.append({"model_id": model_id, "model": DISPLAY_NAMES[model_id], **v_metrics})
        log(f"[{task}] {model_id}: validation macro F1 = {v_metrics['macro_f1']:.4f} "
            f"({time.perf_counter() - started:.1f}s)")
        fitted[model_id] = model
    validation = pd.DataFrame(val_rows)

    # Selection rule: highest validation macro F1; secondary key attack recall / macro recall.
    secondary = "attack_recall" if task == "binary" else "macro_recall"
    best = validation.sort_values(["macro_f1", secondary], ascending=False).iloc[0]["model_id"]

    # Refit every configuration on the full training file and score the test file once.
    selected_detector, selected_pred = None, None
    for model_id in model_ids:
        model = build_pipeline(model_id, n_jobs=n_jobs).fit(x_train, y_train)
        t_metrics, predicted, extra = _score_model(task, model, x_test, y_test)
        test_rows.append({"model_id": model_id, "model": DISPLAY_NAMES[model_id], **t_metrics})
        log(f"[{task}] {model_id}: TEST macro F1 = {t_metrics['macro_f1']:.4f}")
        if model_id == best:
            selected_detector = Detector(
                model, list(FEATURES), task, DISPLAY_NAMES[model_id],
                meta={"model_id": model_id, "selection": "validation macro F1 (seed 42, 80/20)"})
            selected_pred = pd.DataFrame({"id": test["id"].to_numpy(), "truth": y_test.to_numpy(),
                                          "prediction": predicted})
            if task == "binary":
                selected_pred["attack_score"] = extra
            labels = list(model.classes_)
    return TaskOutcome(task, best, validation, pd.DataFrame(test_rows), selected_detector,
                       selected_pred, labels)


def save_detector(detector: Detector, models_dir: Path, name: str) -> Path:
    path = Path(models_dir) / f"{name}.joblib"
    detector.save(path)
    return path
