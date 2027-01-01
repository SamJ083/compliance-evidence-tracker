"""Write the findings CSV, the readiness CSV and the auditor-view summary."""

from pathlib import Path

import pandas as pd

from src import config

SEVERITY_RANK = ["Critical", "High", "Medium", "Low"]
SEVERITY_ORDER = [s for s in SEVERITY_RANK if s in config.SEVERITY.values()]
READINESS_ORDER = [config.READY, config.AT_RISK, config.NOT_READY]
STATE_ORDER = [
    config.APPROVED, config.AWAITING_REVIEW, config.REJECTED,
    config.AWAITING_EVIDENCE, config.NOT_YET_DUE,
]
READINESS_COLUMNS = [
    "control_id", "title", "category", "owner", "linked_risk_ids",
    "latest_request_id", "latest_state", "evidence_valid_until_date",
    "pending_review_count", "readiness",
]


def _md_table(headers, rows):
    """Build a Markdown table from a header list and a list of row tuples."""
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def _header(controls, requests, findings, as_of):
    return [
        "# Compliance Evidence Summary",
        "",
        f"- Organisation: {config.ORGANISATION}",
        f"- As-of date: {as_of:%Y-%m-%d}",
        f"- Controls in scope: {len(controls)}",
        f"- Evidence requests reviewed: {len(requests)}",
        f"- Findings: {len(findings)} across "
        f"{findings['control_id'].nunique()} distinct control IDs",
        "",
    ]


def _readiness_section(readiness):
    counts = readiness["readiness"].value_counts()
    pending = int(readiness["pending_review_count"].sum())
    pending_controls = int((readiness["pending_review_count"] > 0).sum())
    return [
        "## Control readiness",
        "",
        _md_table(["Readiness", "Controls"],
                  [(r, int(counts.get(r, 0))) for r in READINESS_ORDER]),
        "",
        f"{pending} request(s) across {pending_controls} control(s) are "
        f"awaiting review. Pending review does not change readiness.",
        "",
    ]


def _request_status_section(requests, as_of):
    counts = requests["state"].value_counts()
    lines = [
        "## Request status",
        "",
        _md_table(["State", "Requests"],
                  [(s, int(counts.get(s, 0))) for s in STATE_ORDER]),
        "",
        "### Overdue evidence ageing",
        "",
    ]
    overdue = requests[requests["state"] == config.AWAITING_EVIDENCE]
    days = (as_of - overdue["due_date"]).dt.days
    rows = []
    for label, low, high in config.AGEING_BUCKETS:
        in_bucket = days >= low
        if high is not None:
            in_bucket &= days <= high
        rows.append((label, int(in_bucket.sum())))
    lines += [_md_table(["Days overdue", "Requests"], rows), ""]
    return lines

def _severity_section(findings):
    counts = findings["severity"].value_counts()
    return [
        "## Findings by severity",
        "",
        _md_table(["Severity", "Findings"],
                  [(s, int(counts.get(s, 0))) for s in SEVERITY_ORDER]),
        "",
    ]


def _exceptions_section(controls, findings):
    lines = ["## Exceptions requiring action", ""]
    if findings.empty:
        return lines + ["No exceptions.", ""]

    owners = controls.set_index("control_id")["owner"]

    def owner_of(control_id):
        if control_id not in owners.index:
            return "(not in control master)"
        return owners[control_id] if pd.notna(owners[control_id]) else "(no owner)"

    rank = {s: i for i, s in enumerate(SEVERITY_ORDER)}
    ordered = findings.assign(_rank=findings["severity"].map(rank)).sort_values(
        ["_rank", "finding_id"])
    rows = [
        (row["finding_id"], row["severity"], row["control_id"],
         row["request_id"] if pd.notna(row["request_id"]) else "-",
         owner_of(row["control_id"]), row["check"], row["detail"])
        for _, row in ordered.iterrows()
    ]
    lines.append(_md_table(
        ["Finding", "Severity", "Control", "Request", "Owner", "Check", "Detail"],
        rows))
    return lines + [""]


def _by_check_section(findings):
    counts = findings["check"].value_counts()
    return [
        "## Findings by check",
        "",
        _md_table(["Check", "Severity", "Findings"],
                  [(check, sev, int(counts.get(check, 0)))
                   for check, sev in config.SEVERITY.items()]),
        "",
    ]

def _fmt_date(value):
    return f"{value:%Y-%m-%d}" if pd.notna(value) else "-"


def _register_section(readiness):
    lines = ["## Control evidence register", ""]
    table = readiness.assign(category=readiness["category"].fillna("(no category)"))
    table = table.sort_values(["category", "control_id"])
    for category, group in table.groupby("category", sort=True):
        rows = [
            (row["control_id"], row["title"],
             row["owner"] if pd.notna(row["owner"]) else "(no owner)",
             row["latest_request_id"] if pd.notna(row["latest_request_id"]) else "-",
             row["latest_state"] if pd.notna(row["latest_state"]) else "-",
             _fmt_date(row["evidence_valid_until_date"]),
             row["readiness"])
            for _, row in group.iterrows()
        ]
        lines += [
            f"### {category}", "",
            _md_table(["Control", "Title", "Owner", "Latest request",
                       "Latest state", "Evidence valid until", "Readiness"], rows),
            "",
        ]
    return lines


def _risk_linkage_section(readiness):
    lines = [
        "## Risk linkage",
        "",
        "Controls that are Not Ready or At Risk, with the risk IDs they are "
        "linked to. Risk IDs are reported as given in the control master.",
        "",
    ]
    weak = readiness[readiness["readiness"].isin([config.NOT_READY, config.AT_RISK])]
    if weak.empty:
        return lines + ["All controls are Ready.", ""]

    rank = {config.NOT_READY: 0, config.AT_RISK: 1}
    weak = weak.assign(_rank=weak["readiness"].map(rank)).sort_values(
        ["_rank", "control_id"])
    rows = [
        (row["control_id"], row["title"], row["readiness"],
         str(row["linked_risk_ids"]).replace(config.RISK_ID_SEPARATOR, ", ")
         if pd.notna(row["linked_risk_ids"]) else "-")
        for _, row in weak.iterrows()
    ]
    lines.append(_md_table(["Control", "Title", "Readiness", "Linked risk IDs"], rows))
    return lines + [""]


def _basis_section():
    return [
        "## Basis of preparation",
        "",
        "These rules and thresholds are this project's own implementation "
        "assumptions, not requirements from NIST, ISO 27001, SOC 2 or any "
        "regulator. All data is synthetic.",
        "",
        "- Request state, first match wins: reviewer outcome Approved or "
        "Rejected; otherwise Awaiting Review if submitted; otherwise Awaiting "
        "Evidence if the due date is before the as-of date; otherwise Not Yet Due",
        "- Latest request: the control's request with the latest due date "
        "(ties go to the highest request_id)",
        "- In-date evidence: an Approved request whose valid_until_date is on "
        "or after the as-of date; an Approved request with no valid_until_date "
        "never counts",
        "- Ready: has in-date evidence and the latest request is not Awaiting "
        "Evidence or Rejected",
        "- At Risk: has in-date evidence but the latest request is Awaiting "
        "Evidence or Rejected",
        "- Not Ready: no in-date approved evidence",
        "- Awaiting Review does not change readiness",
        f"- Review backlog: submitted more than {config.REVIEW_BACKLOG_DAYS} "
        f"days before the as-of date and still unreviewed",
        f"- Expiring soon: the control's latest request is Approved and "
        f"expires within {config.EXPIRY_WARNING_DAYS} days of the as-of date",
        "- Linked risk IDs are not validated against a risk register",
        "",
    ]

def build_summary(controls, requests, readiness, findings, as_of=None):
    """Return the summary report as a Markdown string.

    'requests' must already carry the derived 'state' column.
    """
    as_of = pd.Timestamp(as_of if as_of is not None else config.AS_OF_DATE)
    lines = []
    lines += _header(controls, requests, findings, as_of)
    lines += _readiness_section(readiness)
    lines += _request_status_section(requests, as_of)
    lines += _severity_section(findings)
    lines += _exceptions_section(controls, findings)
    lines += _by_check_section(findings)
    lines += _register_section(readiness)
    lines += _risk_linkage_section(readiness)
    lines += _basis_section()
    return "\n".join(lines)


def write_findings(findings, output_dir=config.OUTPUT_DIR):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "findings.csv"
    findings.to_csv(path, index=False, encoding="utf-8")
    return path


def write_readiness(readiness, output_dir=config.OUTPUT_DIR):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "control_readiness.csv"
    readiness[READINESS_COLUMNS].to_csv(path, index=False, encoding="utf-8")
    return path


def write_summary(text, output_dir=config.OUTPUT_DIR):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "summary.md"
    path.write_text(text, encoding="utf-8")
    return path