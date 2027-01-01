"""Evidence checks for the Compliance Evidence Tracker.

Each check takes the control master, the evidence requests (with a derived
'state' column) and the control readiness table, and returns a list of
finding dicts. Checks never modify the DataFrames.
"""
import difflib

import pandas as pd

from src import config


def _request_finding(row, check, detail):
    return {
        "control_id": row["control_id"],
        "request_id": row["request_id"],
        "check": check,
        "severity": config.SEVERITY[check],
        "detail": f"Requests line {row['csv_line']}: {detail}",
    }


def _control_finding(row, check, detail):
    return {
        "control_id": row["control_id"],
        "request_id": None,
        "check": check,
        "severity": config.SEVERITY[check],
        "detail": f"Controls line {row['csv_line']}: {detail}",
    }


def check_overdue_evidence(controls, requests, readiness):
    as_of = pd.Timestamp(config.AS_OF_DATE)
    overdue = requests[requests["state"] == config.AWAITING_EVIDENCE]
    findings = []
    for _, row in overdue.iterrows():
        days = (as_of - row["due_date"]).days
        findings.append(_request_finding(
            row, "overdue_evidence",
            f"{row['period']} evidence due {row['due_date']:%Y-%m-%d} is "
            f"{days} days before {as_of:%Y-%m-%d} and nothing has been submitted"))
    return findings


def check_evidence_expired(controls, requests, readiness):
    as_of = pd.Timestamp(config.AS_OF_DATE)
    approved = requests[(requests["state"] == config.APPROVED)
                        & requests["valid_until_date"].notna()]
    latest_valid = approved.groupby("control_id")["valid_until_date"].max()
    findings = []
    for _, row in controls.iterrows():
        last = latest_valid.get(row["control_id"])
        if pd.notna(last) and last < as_of:
            findings.append(_control_finding(
                row, "evidence_expired",
                f"latest approved evidence expired {last:%Y-%m-%d}, "
                f"{(as_of - last).days} days before {as_of:%Y-%m-%d}, "
                f"and no approved evidence is still in date"))
    return findings


def check_no_evidence_requested(controls, requests, readiness):
    requested = set(requests["control_id"].dropna())
    missing = controls[~controls["control_id"].isin(requested)]
    return [
        _control_finding(row, "no_evidence_requested",
                         "no evidence requests are logged for this control")
        for _, row in missing.iterrows()
    ]


def check_rejected_evidence(controls, requests, readiness):
    findings = []
    rejected = readiness[readiness["latest_state"] == config.REJECTED]
    for _, ctl in rejected.iterrows():
        match = requests[(requests["control_id"] == ctl["control_id"])
                         & (requests["csv_line"] == ctl["latest_csv_line"])
                         & (requests["state"] == config.REJECTED)]
        for _, row in match.iterrows():
            findings.append(_request_finding(
                row, "rejected_evidence",
                f"latest request ({row['period']}) was rejected and has "
                f"not been resubmitted"))
    return findings

def check_review_backlog(controls, requests, readiness):
    as_of = pd.Timestamp(config.AS_OF_DATE)
    waiting = requests[(requests["state"] == config.AWAITING_REVIEW)
                       & requests["submitted_date"].notna()]
    findings = []
    for _, row in waiting.iterrows():
        days = (as_of - row["submitted_date"]).days
        if days > config.REVIEW_BACKLOG_DAYS:
            findings.append(_request_finding(
                row, "review_backlog",
                f"{row['period']} evidence submitted "
                f"{row['submitted_date']:%Y-%m-%d} has waited {days} days "
                f"for review (limit {config.REVIEW_BACKLOG_DAYS})"))
    return findings


def check_expiring_soon(controls, requests, readiness):
    as_of = pd.Timestamp(config.AS_OF_DATE)
    latest_lines = readiness.set_index("control_id")["latest_csv_line"]
    approved = requests[(requests["state"] == config.APPROVED)
                        & requests["valid_until_date"].notna()]
    findings = []
    for _, row in approved.iterrows():
        days_left = (row["valid_until_date"] - as_of).days
        is_latest = latest_lines.get(row["control_id"]) == row["csv_line"]
        if is_latest and 0 <= days_left <= config.EXPIRY_WARNING_DAYS:
            findings.append(_request_finding(
                row, "expiring_soon",
                f"{row['period']} evidence expires "
                f"{row['valid_until_date']:%Y-%m-%d}, {days_left} days after "
                f"{as_of:%Y-%m-%d}, and no newer request is logged"))
    return findings


def check_duplicate_request_id(controls, requests, readiness):
    ids = requests["request_id"]
    dupes = requests[ids.notna() & ids.duplicated(keep=False)]
    return [
        _request_finding(row, "duplicate_request_id",
                         f"request_id {row['request_id']} appears more than once")
        for _, row in dupes.iterrows()
    ]


def check_unknown_control_id(controls, requests, readiness):
    known = set(controls["control_id"].dropna())
    unknown = requests[~requests["control_id"].isin(known)]
    findings = []
    for _, row in unknown.iterrows():
        if pd.isna(row["control_id"]):
            detail = "control_id is blank"
        else:
            detail = f"control_id {row['control_id']} is not in the control master"
        findings.append(_request_finding(row, "unknown_control_id", detail))
    return findings

def check_missing_owner(controls, requests, readiness):
    missing = controls[controls["owner"].isna()]
    return [
        _control_finding(row, "missing_owner", "no owner assigned")
        for _, row in missing.iterrows()
    ]


def check_invalid_review_outcome(controls, requests, readiness):
    allowed = config.VALID_REVIEW_OUTCOMES
    findings = []
    for _, row in requests.iterrows():
        value = row["review_outcome"]
        if pd.notna(value) and value not in allowed:
            detail = f"review_outcome '{value}' is not one of {', '.join(allowed)}"
            close = difflib.get_close_matches(value, allowed, n=1)
            if close:
                detail += f" (did you mean '{close[0]}'?)"
            findings.append(_request_finding(row, "invalid_review_outcome", detail))
    return findings


def check_inconsistent_dates(controls, requests, readiness):
    as_of = pd.Timestamp(config.AS_OF_DATE)
    findings = []
    for _, row in requests.iterrows():
        outcome = row["review_outcome"]
        submitted = row["submitted_date"]
        valid_until = row["valid_until_date"]

        if pd.notna(outcome) and pd.isna(submitted):
            findings.append(_request_finding(
                row, "inconsistent_dates",
                f"review_outcome is {outcome} but submitted_date is blank"))
        if pd.notna(submitted) and submitted > as_of:
            findings.append(_request_finding(
                row, "inconsistent_dates",
                f"submitted_date {submitted:%Y-%m-%d} is after the "
                f"as-of date {as_of:%Y-%m-%d}"))
        if pd.notna(submitted) and pd.notna(valid_until) and valid_until < submitted:
            findings.append(_request_finding(
                row, "inconsistent_dates",
                f"valid_until_date {valid_until:%Y-%m-%d} is before "
                f"submitted_date {submitted:%Y-%m-%d}"))
    return findings


def check_missing_valid_until(controls, requests, readiness):
    approved = requests[(requests["state"] == config.APPROVED)
                        & requests["valid_until_date"].isna()]
    return [
        _request_finding(row, "missing_valid_until",
                         f"{row['period']} evidence is Approved but "
                         f"valid_until_date is blank or not in YYYY-MM-DD format")
        for _, row in approved.iterrows()
    ]

# Add each new check function to this list.
CHECKS = [
    check_overdue_evidence,
    check_evidence_expired,
    check_no_evidence_requested,
    check_rejected_evidence,
    check_review_backlog,
    check_expiring_soon,
    check_duplicate_request_id,
    check_unknown_control_id,
    check_missing_owner,
    check_invalid_review_outcome,
    check_inconsistent_dates,
    check_missing_valid_until,
]

FINDING_COLUMNS = ["control_id", "request_id", "check", "severity", "detail"]


def run_all_checks(controls, requests, readiness):
    """Run every check and return one findings table with sequential IDs."""
    findings = []
    for check in CHECKS:
        findings.extend(check(controls, requests, readiness))
    result = pd.DataFrame(findings, columns=FINDING_COLUMNS)
    result.insert(0, "finding_id", [f"F-{i:03d}" for i in range(1, len(result) + 1)])
    return result