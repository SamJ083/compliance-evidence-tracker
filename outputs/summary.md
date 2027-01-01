# Compliance Evidence Summary

- Organisation: Novari Finserv Ltd (fictional NBFC)
- As-of date: 2026-12-20
- Controls in scope: 12
- Evidence requests reviewed: 24
- Findings: 17 across 11 distinct control IDs

## Control readiness

| Readiness | Controls |
| --- | --- |
| Ready | 5 |
| At Risk | 2 |
| Not Ready | 5 |

3 request(s) across 3 control(s) are awaiting review. Pending review does not change readiness.

## Request status

| State | Requests |
| --- | --- |
| Approved | 14 |
| Awaiting Review | 3 |
| Rejected | 2 |
| Awaiting Evidence | 2 |
| Not Yet Due | 3 |

### Overdue evidence ageing

| Days overdue | Requests |
| --- | --- |
| 1-7 days | 1 |
| 8-30 days | 1 |
| More than 30 days | 0 |

## Findings by severity

| Severity | Findings |
| --- | --- |
| High | 8 |
| Medium | 9 |

## Exceptions requiring action

| Finding | Severity | Control | Request | Owner | Check | Detail |
| --- | --- | --- | --- | --- | --- | --- |
| F-001 | High | CTL-002 | REQ-005 | Ravi Menon | overdue_evidence | Requests line 6: Q4 2026 evidence due 2026-12-15 is 5 days before 2026-12-20 and nothing has been submitted |
| F-002 | High | CTL-008 | REQ-017 | Priya Nair | overdue_evidence | Requests line 18: Nov 2026 evidence due 2026-12-05 is 15 days before 2026-12-20 and nothing has been submitted |
| F-003 | High | CTL-003 | - | Meera Iyer | evidence_expired | Controls line 4: latest approved evidence expired 2026-12-10, 10 days before 2026-12-20, and no approved evidence is still in date |
| F-004 | High | CTL-008 | - | Priya Nair | evidence_expired | Controls line 9: latest approved evidence expired 2026-12-05, 15 days before 2026-12-20, and no approved evidence is still in date |
| F-005 | High | CTL-012 | - | Aisha Rahman | no_evidence_requested | Controls line 13: no evidence requests are logged for this control |
| F-009 | High | CTL-010 | REQ-020 | Carlos Mendes | duplicate_request_id | Requests line 21: request_id REQ-020 appears more than once |
| F-010 | High | CTL-010 | REQ-020 | Carlos Mendes | duplicate_request_id | Requests line 23: request_id REQ-020 appears more than once |
| F-011 | High | CTL-099 | REQ-023 | (not in control master) | unknown_control_id | Requests line 25: control_id CTL-099 is not in the control master |
| F-006 | Medium | CTL-005 | REQ-013 | Lena Fischer | rejected_evidence | Requests line 14: latest request (H1 2026) was rejected and has not been resubmitted |
| F-007 | Medium | CTL-004 | REQ-010 | Meera Iyer | review_backlog | Requests line 11: H2 2026 evidence submitted 2026-12-03 has waited 17 days for review (limit 10) |
| F-008 | Medium | CTL-006 | REQ-014 | Sofia Alvarez | expiring_soon | Requests line 15: FY2025-26 evidence expires 2027-01-19, 30 days after 2026-12-20, and no newer request is logged |
| F-012 | Medium | CTL-011 | - | (no owner) | missing_owner | Controls line 12: no owner assigned |
| F-013 | Medium | CTL-009 | REQ-019 | Daniel Okafor | invalid_review_outcome | Requests line 20: review_outcome 'Pending' is not one of Approved, Rejected |
| F-014 | Medium | CTL-003 | REQ-006 | Meera Iyer | inconsistent_dates | Requests line 7: review_outcome is Approved but submitted_date is blank |
| F-015 | Medium | CTL-005 | REQ-011 | Lena Fischer | inconsistent_dates | Requests line 12: valid_until_date 2025-07-15 is before submitted_date 2025-08-01 |
| F-016 | Medium | CTL-010 | REQ-021 | Carlos Mendes | inconsistent_dates | Requests line 22: submitted_date 2027-07-30 is after the as-of date 2026-12-20 |
| F-017 | Medium | CTL-011 | REQ-022 | (no owner) | missing_valid_until | Requests line 24: Q3 2026 evidence is Approved but valid_until_date is blank or not in YYYY-MM-DD format |

## Findings by check

| Check | Severity | Findings |
| --- | --- | --- |
| overdue_evidence | High | 2 |
| evidence_expired | High | 2 |
| no_evidence_requested | High | 1 |
| rejected_evidence | Medium | 1 |
| review_backlog | Medium | 1 |
| expiring_soon | Medium | 1 |
| duplicate_request_id | High | 2 |
| unknown_control_id | High | 1 |
| missing_owner | Medium | 1 |
| invalid_review_outcome | Medium | 1 |
| inconsistent_dates | Medium | 3 |
| missing_valid_until | Medium | 1 |

## Control evidence register

### Access Control

| Control | Title | Owner | Latest request | Latest state | Evidence valid until | Readiness |
| --- | --- | --- | --- | --- | --- | --- |
| CTL-001 | Quarterly user access review | Tom Brennan | REQ-003 | Not Yet Due | 2027-01-15 | Ready |
| CTL-002 | Privileged access review | Ravi Menon | REQ-005 | Awaiting Evidence | 2027-01-15 | At Risk |

### Business Continuity

| Control | Title | Owner | Latest request | Latest state | Evidence valid until | Readiness |
| --- | --- | --- | --- | --- | --- | --- |
| CTL-005 | Backup restoration test | Lena Fischer | REQ-013 | Rejected | 2027-01-31 | At Risk |
| CTL-006 | Disaster recovery failover test | Sofia Alvarez | REQ-014 | Approved | 2027-01-19 | Ready |
| CTL-007 | Incident response tabletop drill | Sofia Alvarez | REQ-015 | Approved | 2027-11-30 | Ready |

### Data Protection

| Control | Title | Owner | Latest request | Latest state | Evidence valid until | Readiness |
| --- | --- | --- | --- | --- | --- | --- |
| CTL-010 | Log retention verification | Carlos Mendes | REQ-020 | Not Yet Due | 2027-01-31 | Ready |
| CTL-011 | Laptop encryption compliance report | (no owner) | REQ-022 | Approved | - | Not Ready |
| CTL-012 | Data retention schedule enforcement | Aisha Rahman | - | - | - | Not Ready |

### Third-Party Risk

| Control | Title | Owner | Latest request | Latest state | Evidence valid until | Readiness |
| --- | --- | --- | --- | --- | --- | --- |
| CTL-003 | Critical vendor security assessment | Meera Iyer | REQ-008 | Not Yet Due | - | Not Ready |
| CTL-004 | Contractor onboarding checklist review | Meera Iyer | REQ-010 | Awaiting Review | 2027-01-31 | Ready |

### Vulnerability Management

| Control | Title | Owner | Latest request | Latest state | Evidence valid until | Readiness |
| --- | --- | --- | --- | --- | --- | --- |
| CTL-008 | Critical server patch compliance report | Priya Nair | REQ-017 | Awaiting Evidence | - | Not Ready |
| CTL-009 | Firewall rule review | Daniel Okafor | REQ-019 | Awaiting Review | - | Not Ready |

## Risk linkage

Controls that are Not Ready or At Risk, with the risk IDs they are linked to. Risk IDs are reported as given in the control master.

| Control | Title | Readiness | Linked risk IDs |
| --- | --- | --- | --- |
| CTL-003 | Critical vendor security assessment | Not Ready | RISK-012, RISK-020 |
| CTL-008 | Critical server patch compliance report | Not Ready | RISK-001, RISK-015 |
| CTL-009 | Firewall rule review | Not Ready | RISK-013 |
| CTL-011 | Laptop encryption compliance report | Not Ready | RISK-008 |
| CTL-012 | Data retention schedule enforcement | Not Ready | RISK-028 |
| CTL-002 | Privileged access review | At Risk | RISK-004, RISK-010 |
| CTL-005 | Backup restoration test | At Risk | RISK-007 |

## Basis of preparation

These rules and thresholds are this project's own implementation assumptions, not requirements from NIST, ISO 27001, SOC 2 or any regulator. All data is synthetic.

- Request state, first match wins: reviewer outcome Approved or Rejected; otherwise Awaiting Review if submitted; otherwise Awaiting Evidence if the due date is before the as-of date; otherwise Not Yet Due
- Latest request: the control's request with the latest due date (ties go to the highest request_id)
- In-date evidence: an Approved request whose valid_until_date is on or after the as-of date; an Approved request with no valid_until_date never counts
- Ready: has in-date evidence and the latest request is not Awaiting Evidence or Rejected
- At Risk: has in-date evidence but the latest request is Awaiting Evidence or Rejected
- Not Ready: no in-date approved evidence
- Awaiting Review does not change readiness
- Review backlog: submitted more than 10 days before the as-of date and still unreviewed
- Expiring soon: the control's latest request is Approved and expires within 30 days of the as-of date
- Linked risk IDs are not validated against a risk register
