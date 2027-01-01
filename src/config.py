"""Configuration for the Compliance Evidence Tracker.

Every threshold below is this project's own implementation assumption.
None of them is a requirement taken from NIST, ISO 27001, SOC 2, or any
Indian regulator. All data is synthetic and the organisation is fictional.
"""

from datetime import date
from pathlib import Path

# --- Paths (built from this file's location, so they work on any machine) ---
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONTROLS_PATH = PROJECT_ROOT / "data" / "controls.csv"
REQUESTS_PATH = PROJECT_ROOT / "data" / "evidence_requests.csv"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

# --- Setting and reporting date (fixed so results are repeatable) ---
ORGANISATION = "Novari Finserv Ltd (fictional NBFC)"
AS_OF_DATE = date(2026, 12, 20)

# --- Thresholds (our own assumptions) ---
REVIEW_BACKLOG_DAYS = 10    # submitted evidence unreviewed for more than this is a backlog finding
EXPIRY_WARNING_DAYS = 30    # approved evidence expiring within this many days is flagged

# Overdue-evidence ageing buckets for the report: (label, min days, max days or None)
AGEING_BUCKETS = [
    ("1-7 days", 1, 7),
    ("8-30 days", 8, 30),
    ("More than 30 days", 31, None),
]

# --- Expected data format ---
CONTROL_REQUIRED_COLUMNS = [
    "control_id", "title", "category", "owner",
    "evidence_frequency", "linked_risk_ids",
]
REQUEST_REQUIRED_COLUMNS = [
    "request_id", "control_id", "period", "due_date", "submitted_date",
    "review_outcome", "reviewer", "reviewed_date", "valid_until_date",
    "evidence_ref",
]
VALID_REVIEW_OUTCOMES = ["Approved", "Rejected"]  # blank means not yet reviewed
RISK_ID_SEPARATOR = ";"  # linked_risk_ids holds Week 1 IDs, e.g. "RISK-007;RISK-011"

# --- Request states (derived from the data, never stored in it) ---
NOT_YET_DUE = "Not Yet Due"
AWAITING_EVIDENCE = "Awaiting Evidence"
AWAITING_REVIEW = "Awaiting Review"
APPROVED = "Approved"
REJECTED = "Rejected"

# --- Control readiness (derived) ---
READY = "Ready"
AT_RISK = "At Risk"
NOT_READY = "Not Ready"

# --- Finding severity per check (our own assumptions, not framework requirements) ---
SEVERITY = {
    "overdue_evidence": "High",
    "evidence_expired": "High",
    "no_evidence_requested": "High",
    "rejected_evidence": "Medium",
    "review_backlog": "Medium",
    "expiring_soon": "Medium",
    "duplicate_request_id": "High",
    "unknown_control_id": "High",
    "missing_owner": "Medium",
    "invalid_review_outcome": "Medium",
    "inconsistent_dates": "Medium",
    "missing_valid_until": "Medium",
}