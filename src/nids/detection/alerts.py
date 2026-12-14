"""Alert model and a JSON-Lines sink.

JSON Lines is a deliberate integration point: one alert per line can be tailed by a
log shipper (for example a SIEM agent). Shipping to a SIEM is *not* implemented or
tested in this project; see docs/defense/limitations.md.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from types import TracebackType


@dataclass
class Alert:
    alert_id: str
    timestamp: str
    flow_id: int | str
    score: float
    threshold: float
    severity: str
    detector: str
    predicted_family: str | None = None
    family_confidence: float | None = None
    ground_truth: str | None = None  # present only in labelled replays (evaluation)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, allow_nan=False)


def severity_for(score: float, threshold: float, high_score: float = 0.95) -> str:
    """Heuristic severity: ``high`` at very high score, otherwise ``medium`` (>= threshold)."""
    if score < threshold:
        raise ValueError("severity is defined only for scores at or above the threshold")
    return "high" if score >= high_score else "medium"


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


class JsonlAlertSink:
    """Append-only alert writer; use as a context manager."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.count = 0
        self._stream = None

    def __enter__(self) -> JsonlAlertSink:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._stream = self.path.open("w", encoding="utf-8")
        return self

    def emit(self, alert: Alert) -> None:
        if self._stream is None:
            raise RuntimeError("Sink is not open; use it in a 'with' block")
        self._stream.write(alert.to_json() + "\n")
        self.count += 1

    def __exit__(self, exc_type: type[BaseException] | None, exc: BaseException | None,
                 tb: TracebackType | None) -> None:
        if self._stream:
            self._stream.close()
            self._stream = None
