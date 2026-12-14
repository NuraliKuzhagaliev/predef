"""The UNSW-NB15 flow schema used by every component.

The 42 predictors are the columns of the published training/testing CSVs after
removing ``id``, ``label`` and ``attack_cat`` (article, Section 4.1).
"""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import pandas as pd

ID_COLUMN = "id"
BINARY_TARGET = "label"
CATEGORY_TARGET = "attack_cat"
NORMAL = "Normal"

CATEGORICAL_FEATURES: tuple[str, ...] = ("proto", "service", "state")

FEATURES: tuple[str, ...] = (
    "dur", "proto", "service", "state", "spkts", "dpkts", "sbytes", "dbytes", "rate",
    "sttl", "dttl", "sload", "dload", "sloss", "dloss", "sinpkt", "dinpkt", "sjit", "djit",
    "swin", "stcpb", "dtcpb", "dwin", "tcprtt", "synack", "ackdat", "smean", "dmean",
    "trans_depth", "response_body_len", "ct_srv_src", "ct_state_ttl", "ct_dst_ltm",
    "ct_src_dport_ltm", "ct_dst_sport_ltm", "ct_dst_src_ltm", "is_ftp_login", "ct_ftp_cmd",
    "ct_flw_http_mthd", "ct_src_ltm", "ct_srv_dst", "is_sm_ips_ports",
)

# TTL-related predictors removed in the article's ablation (Section 4.4).
TTL_FEATURES: tuple[str, ...] = ("sttl", "dttl", "ct_state_ttl")
FEATURES_NO_TTL: tuple[str, ...] = tuple(f for f in FEATURES if f not in TTL_FEATURES)

ATTACK_FAMILIES: tuple[str, ...] = (
    "Analysis", "Backdoor", "DoS", "Exploits", "Fuzzers",
    "Generic", "Reconnaissance", "Shellcode", "Worms",
)


class SchemaError(ValueError):
    """Raised when an input table does not match the expected flow schema."""


def missing_columns(frame: pd.DataFrame, columns: Iterable[str]) -> list[str]:
    return [c for c in columns if c not in frame.columns]


def validate_features(frame: pd.DataFrame, features: Iterable[str] = FEATURES) -> None:
    """Check that ``frame`` has all predictor columns and no empty/non-finite numeric cells.

    Extra columns (``id``, ``label``, ``attack_cat``, ...) are allowed and ignored.
    """
    features = list(features)
    if frame.empty:
        raise SchemaError("Input contains no flow records.")
    missing = missing_columns(frame, features)
    if missing:
        raise SchemaError(
            "Input is missing predictor columns: " + ", ".join(missing)
            + ". Raw packet captures need flow-feature extraction first."
        )
    numeric = [f for f in features if f not in CATEGORICAL_FEATURES]
    numeric_frame = frame[numeric].apply(pd.to_numeric, errors="coerce")
    bad = numeric_frame.columns[numeric_frame.isna().any()].tolist()
    if bad:
        raise SchemaError("Non-numeric or empty values in numeric predictors: " + ", ".join(bad))
    if not np.isfinite(numeric_frame.to_numpy(dtype=float)).all():
        raise SchemaError("Non-finite values in numeric predictors.")
