"""SQLite storage for analysis runs and alert records (standard-library ``sqlite3``)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY, created_at TEXT NOT NULL, finished_at TEXT,
    mode TEXT NOT NULL, status TEXT NOT NULL, dataset_id TEXT NOT NULL, filename TEXT,
    n_rows INTEGER NOT NULL DEFAULT 0, n_processed INTEGER NOT NULL DEFAULT 0,
    n_alerts INTEGER NOT NULL DEFAULT 0, threshold REAL, model_name TEXT, model_version TEXT,
    has_ground_truth INTEGER NOT NULL DEFAULT 0, validation_json TEXT, summary_json TEXT,
    metrics_json TEXT, error TEXT
);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    row_index INTEGER NOT NULL, flow_id TEXT, detected_at TEXT NOT NULL, flow_time TEXT,
    severity TEXT NOT NULL, score REAL NOT NULL, threshold REAL NOT NULL,
    predicted_family TEXT, family_confidence REAL,
    src_ip TEXT, src_port TEXT, dst_ip TEXT, dst_port TEXT, protocol TEXT,
    truth_label INTEGER, truth_family TEXT, features_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_alerts_run ON alerts(run_id, score DESC);
"""

JSON_COLUMNS = ("validation_json", "summary_json", "metrics_json")
SORTABLE = {"score": "score", "row": "row_index", "severity": "severity", "time": "detected_at",
            "family": "predicted_family"}


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript(SCHEMA)
            db.execute("UPDATE runs SET status='interrupted', error='server restarted during the run' "
                       "WHERE status='running'")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        try:
            yield db
            db.commit()
        finally:
            db.close()

    # ---- runs --------------------------------------------------------------------
    def create_run(self, **fields) -> None:
        cols = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self.connect() as db:
            db.execute(f"INSERT INTO runs ({cols}) VALUES ({marks})", list(fields.values()))

    def update_run(self, run_id: str, **fields) -> None:
        for key in JSON_COLUMNS:
            if key in fields and not isinstance(fields[key], str | None):
                fields[key] = json.dumps(fields[key], allow_nan=False)
        sets = ", ".join(f"{k}=?" for k in fields)
        with self.connect() as db:
            db.execute(f"UPDATE runs SET {sets} WHERE id=?", [*fields.values(), run_id])

    def get_run(self, run_id: str) -> dict | None:
        with self.connect() as db:
            row = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        return _run(row) if row else None

    def list_runs(self, limit: int = 50) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("SELECT * FROM runs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [_run(r) for r in rows]

    # ---- alerts ------------------------------------------------------------------
    def add_alerts(self, run_id: str, rows: list[dict]) -> None:
        if not rows:
            return
        cols = list(rows[0])
        marks = ", ".join("?" for _ in cols)
        with self.connect() as db:
            db.executemany(
                f"INSERT INTO alerts (run_id, {', '.join(cols)}) VALUES (?, {marks})",
                [[run_id, *[r[c] for c in cols]] for r in rows])

    def query_alerts(self, run_id: str, *, q: str | None, severity: str | None, family: str | None,
                     truth: str | None, min_score: float | None, sort: str, desc: bool,
                     offset: int, limit: int) -> tuple[int, list[dict]]:
        where, args = ["run_id=?"], [run_id]
        if severity:
            where.append("severity=?"), args.append(severity)
        if family:
            where.append("predicted_family=?"), args.append(family)
        if truth == "attack":
            where.append("truth_label=1")
        elif truth == "normal":
            where.append("truth_label=0")
        if min_score is not None:
            where.append("score>=?"), args.append(min_score)
        if q:
            like = f"%{q}%"
            where.append("(src_ip LIKE ? OR dst_ip LIKE ? OR protocol LIKE ? OR predicted_family LIKE ? "
                         "OR flow_id LIKE ? OR src_port LIKE ? OR dst_port LIKE ?)")
            args += [like] * 7
        clause = " AND ".join(where)
        order = f"{SORTABLE.get(sort, 'score')} {'DESC' if desc else 'ASC'}, id ASC"
        with self.connect() as db:
            total = db.execute(f"SELECT COUNT(*) FROM alerts WHERE {clause}", args).fetchone()[0]
            rows = db.execute(
                f"SELECT * FROM alerts WHERE {clause} ORDER BY {order} LIMIT ? OFFSET ?",
                [*args, limit, offset]).fetchall()
        return total, [_alert(r, with_features=False) for r in rows]

    def get_alert(self, run_id: str, alert_id: int) -> dict | None:
        with self.connect() as db:
            row = db.execute("SELECT * FROM alerts WHERE run_id=? AND id=?", (run_id, alert_id)).fetchone()
        return _alert(row, with_features=True) if row else None


def _run(row: sqlite3.Row) -> dict:
    out = dict(row)
    for key in JSON_COLUMNS:
        out[key.removesuffix("_json")] = json.loads(out.pop(key)) if out.get(key) else None
    out["has_ground_truth"] = bool(out["has_ground_truth"])
    return out


def _alert(row: sqlite3.Row, *, with_features: bool) -> dict:
    out = dict(row)
    features = json.loads(out.pop("features_json"))
    if with_features:
        out["features"] = features
    out["prediction"] = {"attack": True, "family": out["predicted_family"],
                         "score": out["score"], "severity": out["severity"]}
    out["ground_truth"] = (None if out["truth_label"] is None else
                           {"label": out["truth_label"], "family": out["truth_family"]})
    return out
