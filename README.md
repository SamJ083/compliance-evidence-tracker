# Compliance Evidence Tracker

A Python tool that reads a control master and an evidence request log, works out the state of every request and the readiness of every control, runs twelve evidence checks, and writes a findings file, a readiness table and an auditor-view Markdown summary. Built with Pandas only.

All data in this repository is synthetic, and Novari Finserv Ltd is a fictional NBFC. The sample data contains deliberately planted defects (and look-alike "decoys" that must not be flagged) so each check can be verified against a known answer.

## Quick start (Windows PowerShell)

```powershell
git clone https://github.com/SamJ083/compliance-evidence-tracker.git
cd compliance-evidence-tracker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.main
pytest -q
```

Tested with Python 3.13 and Pandas 3.1.1. Versions are pinned in `requirements.txt`.

## Usage

```powershell
python -m src.main                                   # defaults from src/config.py
python -m src.main --as-of 2027-01-20                # override the reporting date
python -m src.main --controls my_controls.csv --requests my_requests.csv --output-dir results
```

| Option | Default | Purpose |
|---|---|---|
| `--controls` | `data/controls.csv` | Control master CSV |
| `--requests` | `data/evidence_requests.csv` | Evidence request log CSV |
| `--output-dir` | `outputs/` | Where the three output files are written |
| `--as-of` | `2026-12-20` | Reporting date (YYYY-MM-DD) used to derive request states and check deadlines |

The default as-of date is fixed so results are repeatable. For real use, pass today's date.

Exit codes: `0` on success, `2` if an input file is missing, lacks a required column, or `--as-of` is not a valid date.

## Input format

`controls.csv` must contain these 6 columns:

`control_id, title, category, owner, evidence_frequency, linked_risk_ids`

- `linked_risk_ids` holds one or more risk IDs separated by `;` (for example `RISK-004;RISK-010`), intended to match the IDs used by the Risk Register Analyzer. The tool does not validate them.
- `category` uses the same category names as the Risk Register Analyzer so the two can be joined later.
- `evidence_frequency` is descriptive. The tool does not use it to calculate due dates.

`evidence_requests.csv` must contain these 10 columns:

`request_id, control_id, period, due_date, submitted_date, review_outcome, reviewer, reviewed_date, valid_until_date, evidence_ref`

- `review_outcome` is blank (not yet reviewed), `Approved` or `Rejected`.
- `valid_until_date` is set by the reviewer and says how long approved evidence stays in date.
- Dates use ISO format, `YYYY-MM-DD`.
- Cells that cannot be parsed (a malformed date) become blank. Extra columns are ignored.

## Request states and control readiness

Neither is stored in the CSVs. Both are derived from the data and the as-of date, so contradictory data is reported by the checks instead of being trusted.

**Request state** (the first rule that matches wins):

| State | Rule |
|---|---|
| Approved | Review outcome is Approved |
| Rejected | Review outcome is Rejected |
| Awaiting Review | Submitted, and no Approved or Rejected outcome |
| Awaiting Evidence | Nothing submitted and the due date is before the as-of date |
| Not Yet Due | Nothing submitted and the due date is on or after the as-of date |

**Control readiness** uses the control's latest request and whether it has in-date approved evidence (an Approved request whose `valid_until_date` is on or after the as-of date):

| Readiness | Rule |
|---|---|
| Ready | Has in-date approved evidence, and the latest request is not Awaiting Evidence or Rejected |
| At Risk | Has in-date approved evidence, but the latest request is Awaiting Evidence or Rejected |
| Not Ready | No in-date approved evidence at all |

Awaiting Review does not change readiness. It is reported as a separate pending count.

## Checks

| Check | Flags | Severity |
|---|---|---|
| `overdue_evidence` | Nothing submitted and the due date is before the as-of date | High |
| `evidence_expired` | The control has approved evidence, but its latest validity date is before the as-of date | High |
| `no_evidence_requested` | The control has no requests in the log | High |
| `rejected_evidence` | The control's latest request was rejected and not resubmitted | Medium |
| `review_backlog` | Submitted more than 10 days before the as-of date and still unreviewed | Medium |
| `expiring_soon` | The control's latest request is Approved and expires within 30 days of the as-of date | Medium |
| `duplicate_request_id` | The same `request_id` appears on more than one row (every occurrence is flagged) | High |
| `unknown_control_id` | The request's `control_id` is blank or not in the control master | High |
| `missing_owner` | The control has no owner | Medium |
| `invalid_review_outcome` | Outcome is filled but not exactly Approved or Rejected (a close match is suggested) | Medium |
| `inconsistent_dates` | An outcome with no submission date, a submission date after the as-of date, or a valid-until date before the submission date | Medium |
| `missing_valid_until` | Approved, but `valid_until_date` is blank or not in YYYY-MM-DD format | Medium |

## Outputs

- `outputs/findings.csv`: one row per finding (`finding_id, control_id, request_id, check, severity, detail`). Each detail starts with the source file and CSV line number (for example `Requests line 6:` or `Controls line 12:`) so a reviewer can find the row quickly.
- `outputs/control_readiness.csv`: one row per control (`control_id, title, category, owner, linked_risk_ids, latest_request_id, latest_state, evidence_valid_until_date, pending_review_count, readiness`).
- `outputs/summary.md`: an auditor-view report in this order: header, control readiness, request status with overdue ageing, findings by severity, exceptions requiring action (with the control owner), findings by check (including checks with zero findings), a control evidence register grouped by category, risk linkage for controls that are not Ready, and the basis of preparation.

The files in `outputs/` are a committed sample run on the synthetic data: 12 controls, 24 requests, 17 findings (High 8, Medium 9) across 11 distinct control IDs, and readiness of Ready 5, At Risk 2, Not Ready 5. One request points to a control that is not in the control master, which is why the findings cover a control ID that is not in the readiness table.

## Assumptions

These thresholds and rules are this project's own implementation assumptions. They are not requirements from NIST, ISO 27001, SOC 2 or any regulator. The thresholds live in `src/config.py`.

- **Overdue:** the due date is strictly before the as-of date. A request due on the as-of date is Not Yet Due.
- **Latest request:** the control's request with the latest due date, with ties going to the highest `request_id`. Rows are identified by CSV line, so duplicate request IDs cannot confuse the logic.
- **In-date evidence:** an Approved request whose `valid_until_date` is on or after the as-of date. An Approved request with no `valid_until_date` never counts.
- **Rejected with in-date prior evidence** is treated as At Risk, the same as Awaiting Evidence.
- **Review backlog:** more than 10 days. Exactly 10 days is not flagged.
- **Expiring soon:** 0 to 30 days left, inclusive, and only when the approved request is the control's latest.
- **Allowed values are matched exactly**, including capitalization. "approved" is flagged as an invalid review outcome, with "Approved" suggested.
- **Severities** are our own judgment of how urgently each finding type should be looked at.
- **BFSI setting:** the evidence types (access reviews, vendor assessments, backup tests, patching, incident drills) are chosen to resemble what an auditor of an Indian NBFC would ask for. The frequencies are synthetic and are not drawn from any RBI, SEBI or DPDP requirement, and no clause numbers are cited.

## Limitations

- The tool checks the evidence log, not the evidence. It cannot verify that an approved document is genuine, complete or sufficient, or that the reviewer was independent.
- It does not check whether every period implied by `evidence_frequency` has a request. A control with some requests but a missing period is not flagged.
- A request whose `due_date` or `submitted_date` is blank or malformed is not reported by any check. A blank due date is treated as Not Yet Due. This is a known gap.
- Linked risk IDs are reported as given and are not validated against a risk register.
- Date findings do not say whether a cell was blank or malformed. Both are reported as "blank or not in YYYY-MM-DD format".
- Only the synthetic sample data has been tested.

## Tests

```powershell
pytest -q
```

69 tests. The checks are tested against the answer key for the sample data: the exact list of 17 findings, decoys that must produce nothing, boundary tests on both sides of each threshold, and regression tests for duplicate request IDs. The status tests cover every request state, rule precedence, each readiness rule and the latest-request tie-break. The loader tests cover missing files and columns, bad dates and blank cells. The command-line tests cover exit codes, the `--as-of` override, a run where all evidence has expired, and a register with zero findings.

## Project layout

```
src/config.py      paths, as-of date, thresholds, state names, severities
src/loader.py      CSV loading and type handling
src/status.py      request states and control readiness
src/checks.py      the twelve checks
src/report.py      findings.csv, control_readiness.csv and summary.md
src/main.py        command-line entry point
data/              synthetic control master and evidence request log
outputs/           sample run output
tests/             pytest suite
```

## Changelog

- **v1.0:** first release.