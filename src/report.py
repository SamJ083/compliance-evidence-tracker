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