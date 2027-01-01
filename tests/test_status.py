"""Tests for request states and control readiness.

Each test builds a tiny in-memory table, so these tests check the rules
and do not depend on the files in data/.
"""

from datetime import date

import pandas as pd
import pytest

from src import config
from src.status import add_request_state, build_control_readiness

AS_OF = date(2026, 12, 20)
DATE_COLUMNS = ["due_date", "submitted_date", "reviewed_date", "valid_until_date"]


def _requests(*rows):
    """Build a request table. Each row is a dict; columns not given are blank."""
    records = []
    for line, row in enumerate(rows, start=2):
        record = {col: None for col in config.REQUEST_REQUIRED_COLUMNS}
        record.update({"request_id": f"REQ-{line:03d}", "control_id": "CTL-001",
                       "period": "P", **row})
        record["csv_line"] = line
        records.append(record)
    df = pd.DataFrame(records)
    for col in DATE_COLUMNS:
        df[col] = pd.to_datetime(df[col])
    return df


def _controls(*ids):
    return pd.DataFrame({
        "control_id": list(ids), "title": "T", "category": "C",
        "owner": "O", "linked_risk_ids": "RISK-001",
    })


def _approved(valid_until="2027-01-15", due_date="2026-10-15"):
    return dict(due_date=due_date, submitted_date="2026-10-12",
                review_outcome="Approved", valid_until_date=valid_until)


def _state(row):
    return add_request_state(_requests(row), AS_OF)["state"].iloc[0]


def _readiness(*rows):
    table = build_control_readiness(_controls("CTL-001"), _requests(*rows), AS_OF)
    return table.set_index("control_id").loc["CTL-001"]


# --- Request states ---

def test_outcome_approved_beats_missing_submission():
    row = dict(due_date="2026-03-31", review_outcome="Approved")
    assert _state(row) == config.APPROVED


def test_outcome_rejected():
    row = dict(due_date="2026-06-30", submitted_date="2026-06-26",
               review_outcome="Rejected")
    assert _state(row) == config.REJECTED


def test_unrecognised_outcome_with_submission_is_awaiting_review():
    row = dict(due_date="2026-12-15", submitted_date="2026-12-14",
               review_outcome="Pending")
    assert _state(row) == config.AWAITING_REVIEW


def test_submitted_without_outcome_is_awaiting_review_even_when_overdue():
    row = dict(due_date="2026-11-01", submitted_date="2026-12-03")
    assert _state(row) == config.AWAITING_REVIEW


@pytest.mark.parametrize("due, expected", [
    ("2026-12-19", config.AWAITING_EVIDENCE),
    ("2026-12-20", config.NOT_YET_DUE),
    ("2026-12-21", config.NOT_YET_DUE),
])
def test_due_date_boundary_is_strictly_before(due, expected):
    assert _state(dict(due_date=due)) == expected


def test_default_as_of_is_read_at_call_time(monkeypatch):
    monkeypatch.setattr(config, "AS_OF_DATE", date(2026, 12, 21))
    state = add_request_state(_requests(dict(due_date="2026-12-20")))["state"].iloc[0]
    assert state == config.AWAITING_EVIDENCE


# --- Control readiness ---

def test_in_date_approval_is_ready():
    assert _readiness(_approved())["readiness"] == config.READY


def test_newer_awaiting_evidence_makes_control_at_risk():
    result = _readiness(_approved(), dict(due_date="2026-12-15"))
    assert result["latest_state"] == config.AWAITING_EVIDENCE
    assert result["readiness"] == config.AT_RISK


def test_newer_rejection_makes_control_at_risk():
    rejected = dict(due_date="2026-12-10", submitted_date="2026-12-08",
                    review_outcome="Rejected")
    assert _readiness(_approved(), rejected)["readiness"] == config.AT_RISK


def test_awaiting_review_does_not_change_readiness():
    pending = dict(due_date="2026-12-10", submitted_date="2026-12-03")
    result = _readiness(_approved(), pending)
    assert result["latest_state"] == config.AWAITING_REVIEW
    assert result["pending_review_count"] == 1
    assert result["readiness"] == config.READY


def test_not_yet_due_does_not_change_readiness():
    result = _readiness(_approved(), dict(due_date="2027-03-31"))
    assert result["latest_state"] == config.NOT_YET_DUE
    assert result["readiness"] == config.READY


def test_approval_without_valid_until_is_not_ready():
    assert _readiness(_approved(valid_until=None))["readiness"] == config.NOT_READY


@pytest.mark.parametrize("valid_until, expected", [
    ("2026-12-20", config.READY),
    ("2026-12-19", config.NOT_READY),
])
def test_validity_on_the_as_of_date_is_still_in_date(valid_until, expected):
    assert _readiness(_approved(valid_until=valid_until))["readiness"] == expected


def test_never_approved_is_not_ready():
    result = _readiness(dict(due_date="2026-12-05"))
    assert result["latest_state"] == config.AWAITING_EVIDENCE
    assert result["readiness"] == config.NOT_READY


def test_control_without_requests_is_not_ready():
    other = _requests(dict(control_id="CTL-002", due_date="2026-12-05"))
    table = build_control_readiness(_controls("CTL-001"), other, AS_OF)
    row = table.set_index("control_id").loc["CTL-001"]
    assert row["readiness"] == config.NOT_READY
    assert pd.isna(row["latest_request_id"])
    assert pd.isna(row["latest_state"])


# --- Which request is the latest ---

def test_latest_request_tie_goes_to_highest_request_id():
    same_day = dict(due_date="2026-12-15")
    assert _readiness(same_day, same_day)["latest_request_id"] == "REQ-003"


def test_latest_csv_line_identifies_duplicate_request_ids():
    first = dict(_approved(due_date="2026-10-31"), request_id="REQ-020")
    second = dict(due_date="2027-01-31", request_id="REQ-020")
    assert _readiness(first, second)["latest_csv_line"] == 3


def test_request_with_missing_due_date_is_never_latest():
    result = _readiness(_approved(), dict(due_date=None))
    assert result["latest_request_id"] == "REQ-002"
    assert result["readiness"] == config.READY


def test_requests_for_unknown_controls_are_excluded():
    rows = _requests(dict(control_id="CTL-099", due_date="2026-12-05"), _approved())
    table = build_control_readiness(_controls("CTL-001"), rows, AS_OF)
    assert list(table["control_id"]) == ["CTL-001"]