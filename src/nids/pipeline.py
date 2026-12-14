"""End-to-end prototype: flow event -> preprocessing -> detection -> alert -> evaluation.

Stages are timed separately so throughput can be reported (measured on the machine
that runs the experiment, not a deployment claim).
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from nids.collection.replay import CsvFlowSource
from nids.detection.alerts import Alert, JsonlAlertSink, severity_for, utc_now
from nids.detection.detector import Detector
from nids.evaluation.metrics import binary_metrics, family_recall
from nids.schema import BINARY_TARGET, CATEGORY_TARGET, ID_COLUMN


@dataclass
class RunResult:
    flows: pd.DataFrame               # one row per flow: id, score, alert, family, truth
    n_alerts: int
    timings: dict[str, float] = field(default_factory=dict)  # seconds per stage
    alerts_path: Path | None = None

    @property
    def throughput_flows_per_s(self) -> float:
        total = sum(self.timings.values())
        return len(self.flows) / total if total else float("nan")

    def evaluate(self) -> dict:
        """Compare alerts with ground truth (only for labelled replays)."""
        if BINARY_TARGET not in self.flows.columns:
            raise ValueError("Ground-truth label column is absent; the run is unlabelled")
        truth, decision = self.flows[BINARY_TARGET], self.flows["alert"]
        out = {"binary": binary_metrics(truth, decision, self.flows["score"])}
        if CATEGORY_TARGET in self.flows.columns:
            out["family_recall"] = family_recall(
                self.flows[CATEGORY_TARGET], truth, decision).to_dict(orient="records")
        return out


class DetectionPipeline:
    def __init__(self, detector: Detector, threshold: float | None = None,
                 family_detector: Detector | None = None, high_score: float = 0.95,
                 name: str = "nids-prototype"):
        self.detector = detector
        self.threshold = detector.threshold if threshold is None else float(threshold)
        self.family_detector = family_detector
        self.high_score = high_score
        self.name = name

    def run(self, source: CsvFlowSource, alerts_path: Path | None = None) -> RunResult:
        timings = {"collect": 0.0, "detect": 0.0, "family": 0.0, "alert": 0.0}
        parts: list[pd.DataFrame] = []
        t = time.perf_counter()
        batches = list(source.batches())  # reading + schema validation; fails before any output
        timings["collect"] += time.perf_counter() - t
        sink = JsonlAlertSink(alerts_path) if alerts_path else None
        if sink:
            sink.__enter__()
        try:
            for batch in batches:
                parts.append(self._process(batch, sink, timings))
        finally:
            if sink:
                sink.__exit__(None, None, None)
        flows = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
        return RunResult(flows, int(flows["alert"].sum()) if len(flows) else 0, timings, alerts_path)

    def _process(self, batch: pd.DataFrame, sink: JsonlAlertSink | None,
                 timings: dict[str, float]) -> pd.DataFrame:
        t = time.perf_counter()
        score = self.detector.attack_score(batch)
        alert = self.detector.decide(score, self.threshold)
        timings["detect"] += time.perf_counter() - t

        family = np.full(len(batch), None, dtype=object)
        confidence = np.full(len(batch), np.nan)
        flagged = np.flatnonzero(alert == 1)
        if self.family_detector is not None and flagged.size:
            t = time.perf_counter()
            fam, conf = self.family_detector.family(batch.iloc[flagged])
            family[flagged], confidence[flagged] = fam, conf
            timings["family"] += time.perf_counter() - t

        result = pd.DataFrame({ID_COLUMN: batch[ID_COLUMN].to_numpy(), "score": score,
                               "alert": alert, "predicted_family": family,
                               "family_confidence": confidence})
        for column in (BINARY_TARGET, CATEGORY_TARGET):
            if column in batch.columns:
                result[column] = batch[column].to_numpy()

        t = time.perf_counter()
        if sink is not None:
            stamp = utc_now()
            for i in flagged:
                sink.emit(Alert(
                    alert_id=uuid.uuid4().hex, timestamp=stamp, flow_id=_py(batch[ID_COLUMN].iloc[i]),
                    score=float(score[i]), threshold=self.threshold,
                    severity=severity_for(float(score[i]), self.threshold, self.high_score),
                    detector=f"{self.name}:{self.detector.display_name}",
                    predicted_family=None if family[i] is None else str(family[i]),
                    family_confidence=None if np.isnan(confidence[i]) else float(confidence[i]),
                    ground_truth=str(batch[CATEGORY_TARGET].iloc[i]) if CATEGORY_TARGET in batch else None,
                ))
        timings["alert"] += time.perf_counter() - t
        return result


def _py(value):
    return value.item() if hasattr(value, "item") else value
