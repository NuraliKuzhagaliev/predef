"""Dataset adapter contract.

An adapter owns everything that is specific to one dataset format: which columns are
required, how they are checked, which ones are carried along as context (addresses,
ports, time) and where the ground truth lives. The model only ever sees the frame that
``to_model_frame`` returns.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

import pandas as pd


class AdapterError(ValueError):
    """The dataset format cannot be used (not implemented, or the file does not match it)."""

    def __init__(self, message: str, report: InputReport | None = None):
        super().__init__(message)
        self.report = report


@dataclass
class InputReport:
    """Outcome of validating one uploaded file against one dataset format."""

    dataset_id: str
    n_rows: int = 0
    n_columns: int = 0
    missing_required: list[str] = field(default_factory=list)
    unsupported_columns: list[str] = field(default_factory=list)
    malformed: dict[str, int] = field(default_factory=dict)  # column -> bad cells
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    has_ground_truth: bool = False
    has_family_truth: bool = False
    context_columns: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict:
        return {
            "dataset_id": self.dataset_id, "ok": self.ok, "n_rows": self.n_rows,
            "n_columns": self.n_columns, "missing_required": self.missing_required,
            "unsupported_columns": self.unsupported_columns, "malformed": self.malformed,
            "errors": self.errors, "warnings": self.warnings,
            "has_ground_truth": self.has_ground_truth, "has_family_truth": self.has_family_truth,
            "context_columns": self.context_columns,
            "evaluation": ("metrics will be computed from the ground-truth label column"
                           if self.has_ground_truth else
                           "inference only: no usable ground-truth label, metrics are not computed"),
        }


class DatasetAdapter:
    """Base class; concrete adapters override the class attributes and the two methods."""

    id: ClassVar[str]
    name: ClassVar[str]
    status: ClassVar[str]          # "available" | "planned"
    description: ClassVar[str]
    required_columns: ClassVar[tuple[str, ...]] = ()
    context_columns: ClassVar[tuple[str, ...]] = ()
    label_column: ClassVar[str | None] = None
    family_column: ClassVar[str | None] = None
    notes: ClassVar[tuple[str, ...]] = ()

    def describe(self) -> dict:
        return {
            "id": self.id, "name": self.name, "status": self.status,
            "description": self.description,
            "required_columns": list(self.required_columns),
            "context_columns": list(self.context_columns),
            "label_column": self.label_column, "family_column": self.family_column,
            "notes": list(self.notes),
        }

    def inspect(self, frame: pd.DataFrame, known_categories: dict[str, set[str]] | None = None
                ) -> InputReport:
        raise NotImplementedError

    def to_model_frame(self, frame: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError
