"""UNSW-NB15 adapter: the published training/testing CSV layout (42 predictors)."""

from __future__ import annotations

import pandas as pd

from app.adapters.base import DatasetAdapter, InputReport
from nids.schema import (
    ATTACK_FAMILIES,
    BINARY_TARGET,
    CATEGORICAL_FEATURES,
    CATEGORY_TARGET,
    FEATURES,
    ID_COLUMN,
    NORMAL,
)

CONTEXT = ("srcip", "sport", "dstip", "dsport", "stime", "ltime")


class UnswNb15Adapter(DatasetAdapter):
    id = "unsw-nb15"
    name = "UNSW-NB15 (training/testing-set CSV layout)"
    status = "available"
    description = (
        "Flow records with the 42 published predictors. The saved model was fitted on this "
        "schema, so no column is renamed or converted: values are passed through unchanged."
    )
    required_columns = FEATURES
    context_columns = (ID_COLUMN, *CONTEXT)
    label_column = BINARY_TARGET
    family_column = CATEGORY_TARGET
    notes = (
        "Ground truth (optional): label = 0/1 and attack_cat. Neither is given to the model.",
        "The published training/testing CSVs contain no IP addresses, ports or timestamps; "
        "srcip, sport, dstip, dsport, stime are shown in the alert table only if the file has them.",
        "Missing or non-numeric values in numeric predictors are rejected, never imputed.",
    )

    def inspect(self, frame: pd.DataFrame, known_categories: dict[str, set[str]] | None = None
                ) -> InputReport:
        r = InputReport(self.id, n_rows=len(frame), n_columns=frame.shape[1])
        if frame.empty:
            r.errors.append("The file contains a header but no flow records.")
            return r
        r.missing_required = [c for c in FEATURES if c not in frame.columns]
        if r.missing_required:
            r.errors.append(
                f"{len(r.missing_required)} required UNSW-NB15 column(s) are missing: "
                + ", ".join(r.missing_required)
                + ". This file does not follow the UNSW-NB15 layout; "
                  "pick another dataset format or export the 42 predictors."
            )
            return r
        known = set(FEATURES) | {ID_COLUMN, BINARY_TARGET, CATEGORY_TARGET, *CONTEXT}
        r.unsupported_columns = [c for c in frame.columns if c not in known]
        if r.unsupported_columns:
            r.warnings.append("Columns not used by this format are ignored: "
                              + ", ".join(r.unsupported_columns[:12])
                              + (" ..." if len(r.unsupported_columns) > 12 else ""))
        r.context_columns = [c for c in CONTEXT if c in frame.columns]
        self._check_values(frame, r, known_categories)
        self._check_truth(frame, r)
        return r

    def _check_values(self, frame, r, known_categories) -> None:
        for col in FEATURES:
            series = frame[col]
            if col in CATEGORICAL_FEATURES:
                empty = int(series.isna().sum())
                if empty:
                    r.malformed[col] = empty
                continue
            numeric = pd.to_numeric(series, errors="coerce")
            bad = int((numeric.isna() | numeric.isin([float("inf"), float("-inf")])).sum())
            if bad:
                r.malformed[col] = bad
        if r.malformed:
            detail = ", ".join(f"{c} ({n})" for c, n in list(r.malformed.items())[:10])
            r.errors.append(
                "Empty, non-numeric or non-finite values were found (column, cells): " + detail
                + ". Values are not guessed or imputed; fix or remove these rows.")
        if known_categories and not r.malformed:
            for col, seen in known_categories.items():
                if col in frame.columns:
                    unseen = sorted(set(frame[col].astype(str).unique()) - seen)
                    if unseen:
                        r.warnings.append(
                            f"{col}: {len(unseen)} value(s) never seen in training "
                            f"({', '.join(unseen[:5])}); the model treats them as an unknown category.")

    def _check_truth(self, frame, r) -> None:
        if BINARY_TARGET not in frame.columns:
            r.warnings.append("No 'label' column: the file is accepted for inference only, "
                              "evaluation metrics cannot be computed.")
            return
        values = pd.to_numeric(frame[BINARY_TARGET], errors="coerce")
        if values.isna().any() or not set(values.unique()) <= {0, 1}:
            r.warnings.append("The 'label' column contains values other than 0/1; it is ignored, "
                              "so no evaluation metrics are computed.")
            return
        r.has_ground_truth = True
        if values.nunique() < 2:
            r.warnings.append("The label column has a single class; ROC AUC and some metrics "
                              "are undefined for this file.")
        if CATEGORY_TARGET in frame.columns:
            r.has_family_truth = True
            families = set(frame[CATEGORY_TARGET].astype(str).str.strip().unique())
            odd = sorted(families - set(ATTACK_FAMILIES) - {NORMAL})
            if odd:
                r.warnings.append("Unknown attack_cat values: " + ", ".join(odd[:6]))

    def to_model_frame(self, frame: pd.DataFrame) -> pd.DataFrame:
        out = frame.loc[:, list(FEATURES)].copy()
        for col in FEATURES:
            if col not in CATEGORICAL_FEATURES:
                out[col] = pd.to_numeric(out[col])
        return out
