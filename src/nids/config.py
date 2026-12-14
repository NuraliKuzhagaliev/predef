"""Project paths and tunable settings.

Paths default to the repository layout and can be overridden with environment
variables (see ``.env.example``). Tunable experiment settings live in
``config/config.toml`` and are read with the standard-library ``tomllib``.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]


def _env_path(name: str, default: Path) -> Path:
    value = os.environ.get(name)
    return Path(value).expanduser() if value else default


@dataclass(frozen=True)
class Paths:
    root: Path = ROOT
    data_dir: Path = field(
        default_factory=lambda: _env_path("NIDS_DATA_DIR", ROOT / "datasets" / "unsw-nb15"))
    models_dir: Path = field(default_factory=lambda: _env_path("NIDS_MODELS_DIR", ROOT / "models"))
    results_dir: Path = field(default_factory=lambda: _env_path("NIDS_RESULTS_DIR", ROOT / "results"))
    sample_flows: Path = ROOT / "datasets" / "sample_flows.csv"
    config_file: Path = field(
        default_factory=lambda: _env_path("NIDS_CONFIG", ROOT / "config" / "config.toml"))


def load_settings(path: Path | None = None) -> dict[str, Any]:
    """Read the TOML settings file; raises ``FileNotFoundError`` if it is missing."""
    path = path or Paths().config_file
    if not path.is_file():
        raise FileNotFoundError(f"Settings file not found: {path}")
    with path.open("rb") as stream:
        return tomllib.load(stream)
