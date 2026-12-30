"""Load the controls and evidence request CSVs and normalise column types.

The loader does not judge data quality. It only makes sure the checks
receive predictable types. Cells that cannot be parsed become blank
(NaN/NaT) so the checks can report them as findings.
"""

from pathlib import Path

import pandas as pd

from src import config

CONTROL_TEXT_COLUMNS = [
    "control_id", "title", "category", "owner",
    "evidence_frequency", "linked_risk_ids",
]
REQUEST_TEXT_COLUMNS = [
    "request_id", "control_id", "period",
    "review_outcome", "reviewer", "evidence_ref",
]
REQUEST_DATE_COLUMNS = [
    "due_date", "submitted_date", "reviewed_date", "valid_until_date",
]
DATE_FORMAT = "%Y-%m-%d"


def _read_table(path, required_columns, label):
    """Read a CSV as text, check its columns, and add the CSV line number."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"{label} not found: {path}")

    raw = pd.read_csv(path, dtype=str)
    raw.columns = raw.columns.str.strip()

    missing = [c for c in required_columns if c not in raw.columns]
    if missing:
        raise ValueError(f"{label} is missing required columns: {missing}")

    df = raw[required_columns].copy()

    # Line number in the CSV file (header is line 1) for traceable findings.
    df.insert(0, "csv_line", df.index + 2)
    return df


def load_controls(path=config.CONTROLS_PATH):
    """Read the control master and return a typed DataFrame."""
    df = _read_table(path, config.CONTROL_REQUIRED_COLUMNS, "Control master")

    for col in CONTROL_TEXT_COLUMNS:
        df[col] = df[col].str.strip().replace("", pd.NA)

    return df


def load_requests(path=config.REQUESTS_PATH):
    """Read the evidence request log and return a typed DataFrame."""
    df = _read_table(path, config.REQUEST_REQUIRED_COLUMNS, "Evidence request log")

    for col in REQUEST_TEXT_COLUMNS:
        df[col] = df[col].str.strip().replace("", pd.NA)

    for col in REQUEST_DATE_COLUMNS:
        df[col] = pd.to_datetime(df[col], format=DATE_FORMAT, errors="coerce")

    return df