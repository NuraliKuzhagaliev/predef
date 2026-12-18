"""Runtime settings; every path and limit can be overridden by an environment variable."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _path(name: str, default: Path) -> Path:
    value = os.environ.get(name)
    return Path(value).expanduser() if value else default


@dataclass(frozen=True)
class Settings:
    db_path: Path = field(default_factory=lambda: _path(
        "NIDS_WEB_DB", REPO / "backend" / "data" / "nids_web.sqlite"))
    binary_model: Path = field(default_factory=lambda: _path(
        "NIDS_WEB_BINARY_MODEL", REPO / "models" / "frozen_random_forest_42.joblib"))
    family_model: Path = field(default_factory=lambda: _path(
        "NIDS_WEB_FAMILY_MODEL", REPO / "models" / "multiclass_selected.joblib"))
    results_dir: Path = field(default_factory=lambda: _path("NIDS_RESULTS_DIR", REPO / "results"))
    sample_csv: Path = REPO / "datasets" / "sample_flows_labelled.csv"
    frontend_dist: Path = field(default_factory=lambda: _path(
        "NIDS_WEB_FRONTEND_DIST", REPO / "frontend" / "dist"))
    max_upload_bytes: int = field(default_factory=lambda: int(
        os.environ.get("NIDS_WEB_MAX_UPLOAD_MB", "100")) * 1024 * 1024)
    max_rows: int = field(default_factory=lambda: int(os.environ.get("NIDS_WEB_MAX_ROWS", "500000")))
    cors_origins: tuple[str, ...] = ("http://localhost:5173", "http://127.0.0.1:5173")
