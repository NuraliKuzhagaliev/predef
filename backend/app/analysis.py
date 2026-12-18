"""Analysis workflow: parse -> validate -> adapt -> score -> alerts -> metrics -> storage."""

from __future__ import annotations

import io
import math
import threading
import time
import uuid
from datetime import UTC, datetime

import numpy as np
import pandas as pd

from app.adapters import AdapterError, DatasetAdapter, InputReport
from app.model_service import ModelService
from app.settings import Settings
from app.store import Store
from nids.detection.alerts import severity_for
from nids.evaluation.metrics import binary_metrics, family_recall
from nids.schema import BINARY_TARGET, CATEGORY_TARGET, ID_COLUMN

HIGH_SCORE = 0.95
HIST_BINS = 20
ALERT_CHUNK = 2000


class UploadError(ValueError):
    """The upload cannot even be parsed as a CSV table."""


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def clean(value):
    """JSON-safe scalar: numpy -> python, NaN/inf -> None."""
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def clean_tree(obj):
    if isinstance(obj, dict):
        return {k: clean_tree(v) for k, v in obj.items()}
    if isinstance(obj, list | tuple):
        return [clean_tree(v) for v in obj]
    return clean(obj)


def parse_csv(data: bytes, filename: str, settings: Settings) -> pd.DataFrame:
    if not filename.lower().endswith(".csv"):
        raise UploadError("Only .csv files are accepted.")
    if not data.strip():
        raise UploadError("The uploaded file is empty.")
    try:
        frame = pd.read_csv(io.BytesIO(data), low_memory=False, encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UploadError("The file is not valid UTF-8 text; export it as a UTF-8 CSV.") from exc
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise UploadError(f"The file is not a valid CSV table: {exc}") from exc
    frame.columns = [str(c).strip() for c in frame.columns]
    if len(frame) > settings.max_rows:
        raise UploadError(f"The file has {len(frame):,} rows; the limit is {settings.max_rows:,}.")
    return frame


class Analyzer:
    def __init__(self, store: Store, models: ModelService, settings: Settings):
        self.store, self.models, self.settings = store, models, settings
        self._stop: dict[str, threading.Event] = {}

    # ---- helpers ------------------------------------------------------------------
    def validate(self, frame: pd.DataFrame, adapter: DatasetAdapter) -> InputReport:
        return adapter.inspect(frame, self.models.known_categories)

    def _flow_ids(self, frame: pd.DataFrame) -> list:
        if ID_COLUMN in frame.columns:
            return [str(clean(v)) for v in frame[ID_COLUMN]]
        return [str(i + 1) for i in range(len(frame))]

    def _alert_rows(self, frame: pd.DataFrame, model_frame: pd.DataFrame, offset: int,
                    score: np.ndarray, flow_ids: list, truth_ok: bool, family_ok: bool) -> list[dict]:
        idx = np.flatnonzero(score >= self.models.threshold)
        if idx.size == 0:
            return []
        families, conf = self.models.predict_family(model_frame.iloc[idx])
        stamp = now_iso()
        rows = []
        for k, i in enumerate(idx):
            raw = frame.iloc[i]
            feats = {c: clean(raw[c]) for c in frame.columns
                     if c not in (BINARY_TARGET, CATEGORY_TARGET)}
            rows.append({
                "row_index": offset + int(i), "flow_id": flow_ids[i], "detected_at": stamp,
                "flow_time": _flow_time(raw), "severity": severity_for(
                    float(score[i]), self.models.threshold, HIGH_SCORE),
                "score": float(score[i]), "threshold": self.models.threshold,
                "predicted_family": str(families[k]), "family_confidence": float(conf[k]),
                "src_ip": _text(raw, "srcip"), "src_port": _text(raw, "sport"),
                "dst_ip": _text(raw, "dstip"), "dst_port": _text(raw, "dsport"),
                "protocol": _text(raw, "proto"),
                "truth_label": int(raw[BINARY_TARGET]) if truth_ok else None,
                "truth_family": str(raw[CATEGORY_TARGET]).strip() if family_ok else None,
                "features_json": _json(feats),
            })
        return rows

    def _finalize(self, frame: pd.DataFrame, score: np.ndarray,
                  report: InputReport) -> tuple[dict, dict | None]:
        alert = score >= self.models.threshold
        sev_high = int((alert & (score >= HIGH_SCORE)).sum())
        hist_all, edges = np.histogram(score, bins=HIST_BINS, range=(0.0, 1.0))
        hist_alert, _ = np.histogram(score[alert], bins=HIST_BINS, range=(0.0, 1.0))
        summary = {
            "n_flows": int(len(score)), "n_alerts": int(alert.sum()),
            "alert_rate": float(alert.mean()) if len(score) else None,
            "severity_counts": {"high": sev_high, "medium": int(alert.sum()) - sev_high},
            "score_histogram": {"edges": [float(e) for e in edges], "all": hist_all.tolist(),
                                "alerts": hist_alert.tolist()},
        }
        metrics = None
        if report.has_ground_truth:
            truth = pd.to_numeric(frame[BINARY_TARGET]).to_numpy()
            decision = alert.astype(int)
            metrics = {"binary": binary_metrics(truth, decision, score if len(set(truth)) == 2 else None),
                       "source": "computed from this file's ground-truth label column"}
            if report.has_family_truth:
                fam = frame[CATEGORY_TARGET].astype(str).str.strip()
                metrics["family_recall"] = family_recall(fam, truth, decision).to_dict(orient="records")
        return summary, clean_tree(metrics)

    def _family_counts(self, run_id: str) -> dict:
        with self.store.connect() as db:
            rows = db.execute("SELECT predicted_family, COUNT(*) c FROM alerts WHERE run_id=? "
                              "GROUP BY predicted_family ORDER BY c DESC", (run_id,)).fetchall()
        return {r[0]: r[1] for r in rows}

    def _new_run(self, mode: str, dataset_id: str, filename: str, n_rows: int, report: InputReport,
                 status: str) -> str:
        run_id = uuid.uuid4().hex[:12]
        self.store.create_run(
            id=run_id, created_at=now_iso(), mode=mode, status=status, dataset_id=dataset_id,
            filename=filename, n_rows=n_rows, threshold=self.models.threshold,
            model_name=self.models.name, model_version=self.models.version,
            has_ground_truth=int(report.has_ground_truth), validation_json=_json(report.to_dict()))
        return run_id

    # ---- batch analysis -------------------------------------------------------------
    def analyze(self, frame: pd.DataFrame, adapter: DatasetAdapter, filename: str) -> dict:
        report = self.validate(frame, adapter)
        if not report.ok:
            raise AdapterError("; ".join(report.errors), report)
        run_id = self._new_run("analysis", adapter.id, filename, len(frame), report, "running")
        try:
            model_frame = adapter.to_model_frame(frame)
            score = self.models.score(model_frame)
            flow_ids = self._flow_ids(frame)
            for start in range(0, len(frame), ALERT_CHUNK):
                part = slice(start, start + ALERT_CHUNK)
                self.store.add_alerts(run_id, self._alert_rows(
                    frame.iloc[part], model_frame.iloc[part], start, score[part], flow_ids[part],
                    report.has_ground_truth, report.has_family_truth))
            summary, metrics = self._finalize(frame, score, report)
            summary["family_counts"] = self._family_counts(run_id)
            self.store.update_run(run_id, status="completed", finished_at=now_iso(),
                                  n_processed=len(frame), n_alerts=summary["n_alerts"],
                                  summary_json=_json(summary), metrics_json=_json(metrics))
        except Exception as exc:
            self.store.update_run(run_id, status="failed", finished_at=now_iso(), error=str(exc))
            raise
        return self.store.get_run(run_id)

    # ---- replay -------------------------------------------------------------------
    def start_replay(self, frame: pd.DataFrame, adapter: DatasetAdapter, filename: str,
                     rows_per_second: float, batch_rows: int) -> dict:
        report = self.validate(frame, adapter)
        if not report.ok:
            raise AdapterError("; ".join(report.errors), report)
        run_id = self._new_run("replay", adapter.id, filename, len(frame), report, "running")
        stop = self._stop[run_id] = threading.Event()
        threading.Thread(target=self._replay, daemon=True, name=f"replay-{run_id}", args=(
            run_id, frame, adapter, report, rows_per_second, batch_rows, stop)).start()
        return self.store.get_run(run_id)

    def cancel(self, run_id: str) -> bool:
        event = self._stop.get(run_id)
        if event is None:
            return False
        event.set()
        return True

    def _replay(self, run_id, frame, adapter, report, rps, batch_rows, stop) -> None:
        try:
            model_frame = adapter.to_model_frame(frame)
            flow_ids = self._flow_ids(frame)
            scores: list[np.ndarray] = []
            done = n_alerts = 0
            for start in range(0, len(frame), batch_rows):
                if stop.is_set():
                    break
                t0 = time.perf_counter()
                part = slice(start, start + batch_rows)
                s = self.models.score(model_frame.iloc[part])
                rows = self._alert_rows(frame.iloc[part], model_frame.iloc[part], start, s,
                                        flow_ids[part], report.has_ground_truth, report.has_family_truth)
                self.store.add_alerts(run_id, rows)
                scores.append(s)
                done, n_alerts = done + len(s), n_alerts + len(rows)
                self.store.update_run(run_id, n_processed=done, n_alerts=n_alerts)
                pause = len(s) / rps - (time.perf_counter() - t0)
                if pause > 0:
                    stop.wait(pause)
            cancelled = stop.is_set()
            if scores:
                score = np.concatenate(scores)
                seen = frame.iloc[:len(score)]
                summary, metrics = self._finalize(seen, score, report)
                summary["family_counts"] = self._family_counts(run_id)
            else:
                summary, metrics = None, None
            self.store.update_run(run_id, status="cancelled" if cancelled else "completed",
                                  finished_at=now_iso(), summary_json=_json(summary),
                                  metrics_json=_json(metrics))
        except Exception as exc:  # noqa: BLE001 - recorded on the run, never silently lost
            self.store.update_run(run_id, status="failed", finished_at=now_iso(), error=str(exc))
        finally:
            self._stop.pop(run_id, None)


def _json(obj) -> str:
    import json
    return json.dumps(clean_tree(obj), allow_nan=False)


def _text(row: pd.Series, col: str) -> str | None:
    if col not in row.index:
        return None
    value = clean(row[col])
    return None if value is None or (isinstance(value, float) and math.isnan(value)) else str(value)


def _flow_time(row: pd.Series) -> str | None:
    if "stime" not in row.index:
        return None
    value = pd.to_numeric(pd.Series([row["stime"]]), errors="coerce").iloc[0]
    if pd.isna(value):
        return None
    return datetime.fromtimestamp(float(value), UTC).isoformat(timespec="seconds")
