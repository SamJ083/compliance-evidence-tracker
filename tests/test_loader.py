"""Tests for the loaders' failure paths and type handling.

Each test writes a small CSV to a temporary folder, so these tests do
not depend on the files in data/.
"""

import pandas as pd
import pytest

from src import config
from src.loader import load_controls, load_requests

CONTROL_HEADER = ",".join(config.CONTROL_REQUIRED_COLUMNS)
REQUEST_HEADER = ",".join(config.REQUEST_REQUIRED_COLUMNS)
GOOD_CONTROL = (
    "CTL-001,Quarterly user access review,Access Control,Tom Brennan,"
    "Quarterly,RISK-017;RISK-010"
)
GOOD_REQUEST = (
    "REQ-001,CTL-001,Q2 2026,2026-07-15,2026-07-10,Approved,Kavita Rao,"
    "2026-07-20,2026-10-15,EVD-0001"
)


def _write(tmp_path, name, header, *lines):
    path = tmp_path / name
    path.write_text("\n".join([header, *lines]) + "\n", encoding="utf-8")
    return path


def test_missing_controls_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match="Control master"):
        load_controls(tmp_path / "nope.csv")


def test_missing_requests_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match="Evidence request log"):
        load_requests(tmp_path / "nope.csv")


def test_missing_control_column_raises(tmp_path):
    header = CONTROL_HEADER.replace("owner,", "")
    row = GOOD_CONTROL.replace("Tom Brennan,", "")
    path = _write(tmp_path, "controls.csv", header, row)
    with pytest.raises(ValueError, match="owner"):
        load_controls(path)


def test_missing_request_column_raises(tmp_path):
    header = REQUEST_HEADER.replace("reviewer,", "")
    row = GOOD_REQUEST.replace("Kavita Rao,", "")
    path = _write(tmp_path, "requests.csv", header, row)
    with pytest.raises(ValueError, match="reviewer"):
        load_requests(path)


def test_bad_date_becomes_blank(tmp_path):
    row = GOOD_REQUEST.replace("2026-07-15", "15/07/2026")
    df = load_requests(_write(tmp_path, "requests.csv", REQUEST_HEADER, row))
    assert df["due_date"].isna().all()
    assert df["submitted_date"].iloc[0] == pd.Timestamp("2026-07-10")


def test_blank_cells_become_blank(tmp_path):
    row = "REQ-003,CTL-001,Q4 2026,2026-12-20,,,,,,"
    df = load_requests(_write(tmp_path, "requests.csv", REQUEST_HEADER, row))
    assert df["submitted_date"].isna().all()
    assert df["review_outcome"].isna().all()
    assert df["due_date"].iloc[0] == pd.Timestamp("2026-12-20")


def test_whitespace_only_owner_becomes_blank(tmp_path):
    row = GOOD_CONTROL.replace("Tom Brennan", "   ")
    df = load_controls(_write(tmp_path, "controls.csv", CONTROL_HEADER, row))
    assert df["owner"].isna().all()


def test_linked_risk_ids_kept_as_text(tmp_path):
    df = load_controls(_write(tmp_path, "controls.csv", CONTROL_HEADER, GOOD_CONTROL))
    assert df["linked_risk_ids"].iloc[0] == "RISK-017;RISK-010"


def test_extra_columns_dropped_and_line_numbers_added(tmp_path):
    row_two = GOOD_REQUEST.replace("REQ-001", "REQ-002")
    path = _write(
        tmp_path, "requests.csv", REQUEST_HEADER + ",notes",
        GOOD_REQUEST + ",extra note",
        row_two + ",another note",
    )
    df = load_requests(path)
    assert list(df.columns) == ["csv_line"] + config.REQUEST_REQUIRED_COLUMNS
    assert list(df["csv_line"]) == [2, 3]