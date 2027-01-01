"""Tests for the evidence checks.

The answer-key tests run the real checks against the files in data/. If the
sample data changes, update EXPECTED. The boundary and regression tests build
tiny in-memory tables, so they do not depend on the sample data.
"""

from datetime import date

import pandas as pd
import pytest

from src import config
from src.checks import FINDING_COLUMNS, run_all_checks
from src.loader import load_controls, load_requests
from src.status import add_request_state, build_control_readiness

# (control_id, check, source file, line number in that CSV, header = line 1)
EXPECTED = sorted([
    ("CTL-002", "overdue_evidence", "Requests", 6),
    ("CTL-008", "overdue_evidence", "Requests", 18),
    ("CTL-003", "evidence_expired", "Controls", 4),
    ("CTL-008", "evidence_expired", "Controls", 9),
    ("CTL-012", "no_evidence_requested", "Controls", 13),
    ("CTL-005", "rejected_evidence", "Requests", 14),
    ("CTL-004", "review_backlog", "Requests", 11),
    ("CTL-006", "expiring_soon", "Requests", 15),
    ("CTL-010", "duplicate_request_id", "Requests", 21),
    ("CTL-010", "duplicate_request_id", "Requests", 23),
    ("CTL-099", "unknown_control_id", "Requests", 25),
    ("CTL-011", "missing_owner", "Controls", 12),
    ("CTL-009", "invalid_review_outcome", "Requests", 20),
    ("CTL-003", "inconsistent_dates", "Requests", 7),
    ("CTL-005", "inconsistent_dates", "Requests", 12),
    ("CTL-010", "inconsistent_dates", "Requests", 22),
    ("CTL-011", "missing_valid_until", "Requests", 24),
])

# Controls with no findings at all: 001 (evidence expires in 26 days but a
# newer request exists) and 007 (clean).
DECOY_CONTROLS = ["CTL-001", "CTL-007"]

# (control_id, check) pairs that look suspicious but must not be flagged:
# 001 and 002 have approved evidence expiring soon, but a newer request exists;
# 011 has no validity date, so it cannot be expired; 005's rejected request
# correctly has no validity date.
DECOY_PAIRS = [
    ("CTL-001", "expiring_soon"),
    ("CTL-002", "expiring_soon"),
    ("CTL-011", "evidence_expired"),
    ("CTL-005", "missing_valid_until"),
]

DATE_COLUMNS = ["due_date", "submitted_date", "reviewed_date", "valid_until_date"]


def _keys(findings):
    keys = []
    for row in findings.itertuples():
        source, _, line = row.detail.split(":")[0].partition(" line ")
        keys.append((row.control_id, row.check, source, int(line)))
    return sorted(keys)


def _run(controls, requests):
    requests = add_request_state(requests)
    readiness = build_control_readiness(controls, requests)
    return run_all_checks(controls, requests, readiness)


def _controls(*ids):
    return pd.DataFrame({
        "csv_line": range(2, len(ids) + 2), "control_id": list(ids),
        "title": "T", "category": "C", "owner": "O",
        "evidence_frequency": "Quarterly", "linked_risk_ids": "RISK-001",
    })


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


def _approved(valid_until="2027-01-15", due_date="2026-10-15"):
    return dict(due_date=due_date, submitted_date="2026-10-12",
                review_outcome="Approved", valid_until_date=valid_until)


def _of(findings, check):
    return findings[findings["check"] == check]


@pytest.fixture(autouse=True)
def fixed_settings(monkeypatch):
    monkeypatch.setattr(config, "AS_OF_DATE", date(2026, 12, 20))


@pytest.fixture
def findings():
    return _run(load_controls(), load_requests())


# --- Answer key against the sample data ---

def test_total_finding_count(findings):
    assert len(findings) == 17


def test_findings_match_answer_key(findings):
    assert _keys(findings) == EXPECTED


def test_severity_split(findings):
    counts = findings["severity"].value_counts()
    assert counts["High"] == 8
    assert counts["Medium"] == 9


@pytest.mark.parametrize("control_id", DECOY_CONTROLS)
def test_decoy_controls_produce_no_findings(findings, control_id):
    assert control_id not in set(findings["control_id"])


@pytest.mark.parametrize("control_id, check", DECOY_PAIRS)
def test_decoy_pairs_are_not_flagged(findings, control_id, check):
    assert (control_id, check) not in set(zip(findings["control_id"], findings["check"]))


def test_resubmitted_rejection_is_not_flagged(findings):
    assert "REQ-018" not in set(findings["request_id"].dropna())


def test_finding_ids_are_sequential(findings):
    expected_ids = [f"F-{i:03d}" for i in range(1, len(findings) + 1)]
    assert list(findings["finding_id"]) == expected_ids


def test_later_as_of_date_changes_findings(monkeypatch):
    monkeypatch.setattr(config, "AS_OF_DATE", date(2027, 1, 20))
    result = _run(load_controls(), load_requests())
    assert len(result) == 21
    assert len(_of(result, "overdue_evidence")) == 3
    assert len(_of(result, "evidence_expired")) == 5
    assert len(_of(result, "expiring_soon")) == 0


# --- Boundaries (tiny in-memory tables) ---

@pytest.mark.parametrize("submitted, flagged", [
    ("2026-12-10", 0),  # exactly 10 days: not more than the limit
    ("2026-12-09", 1),  # 11 days
])
def test_review_backlog_boundary(submitted, flagged):
    row = dict(due_date="2026-12-05", submitted_date=submitted)
    result = _run(_controls("CTL-001"), _requests(row))
    assert len(_of(result, "review_backlog")) == flagged


@pytest.mark.parametrize("valid_until, flagged", [
    ("2027-01-19", 1),  # 30 days left: inside the window
    ("2027-01-20", 0),  # 31 days left
    ("2026-12-20", 1),  # valid on the as-of date, 0 days left
    ("2026-12-19", 0),  # already expired, not merely expiring
])
def test_expiring_soon_boundary(valid_until, flagged):
    result = _run(_controls("CTL-001"), _requests(_approved(valid_until)))
    assert len(_of(result, "expiring_soon")) == flagged


@pytest.mark.parametrize("valid_until, flagged", [
    ("2026-12-20", 0),  # still in date on the as-of date
    ("2026-12-19", 1),
])
def test_evidence_expired_boundary(valid_until, flagged):
    result = _run(_controls("CTL-001"), _requests(_approved(valid_until)))
    assert len(_of(result, "evidence_expired")) == flagged


@pytest.mark.parametrize("submitted, flagged", [
    ("2026-12-20", 0),  # on the as-of date is not the future
    ("2026-12-21", 1),
])
def test_future_submission_boundary(submitted, flagged):
    row = dict(due_date="2026-12-15", submitted_date=submitted)
    result = _run(_controls("CTL-001"), _requests(row))
    assert len(_of(result, "inconsistent_dates")) == flagged


# --- Regression: duplicate request IDs must not confuse the "latest" logic ---

def test_duplicate_request_id_does_not_make_old_approval_look_latest():
    old = dict(_approved("2026-12-25", due_date="2026-10-31"), request_id="REQ-020")
    newer = dict(due_date="2027-01-31", request_id="REQ-020")
    result = _run(_controls("CTL-001"), _requests(old, newer))
    assert len(_of(result, "expiring_soon")) == 0


def test_duplicate_request_id_flags_only_the_latest_rejection():
    rejected = dict(request_id="REQ-020", submitted_date="2026-10-28",
                    review_outcome="Rejected")
    first = dict(rejected, due_date="2026-10-31")
    second = dict(rejected, due_date="2026-11-30")
    result = _of(_run(_controls("CTL-001"), _requests(first, second)),
                 "rejected_evidence")
    assert len(result) == 1
    assert result["detail"].iloc[0].startswith("Requests line 3")


# --- Other behaviour ---

def test_blank_control_id_is_reported_as_blank():
    result = _run(_controls("CTL-001"),
                  _requests(dict(control_id=None, due_date="2026-12-05")))
    unknown = _of(result, "unknown_control_id")
    assert len(unknown) == 1
    assert "control_id is blank" in unknown["detail"].iloc[0]


def test_invalid_review_outcome_suggests_close_match():
    row = dict(due_date="2026-12-15", submitted_date="2026-12-14",
               review_outcome="approved")
    result = _of(_run(_controls("CTL-001"), _requests(row)), "invalid_review_outcome")
    assert "did you mean 'Approved'" in result["detail"].iloc[0]


def test_clean_control_has_no_findings_and_keeps_columns():
    rows = [_approved("2027-06-30"), dict(due_date="2027-03-31")]
    result = _run(_controls("CTL-001"), _requests(*rows))
    assert result.empty
    assert list(result.columns) == ["finding_id"] + FINDING_COLUMNS