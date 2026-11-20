# Defect Log

## Summary
Two defects were found during API testing of the django-helpdesk Ticket Management module. Both are documented as GitHub Issues in the repository. This log records their triage decisions, severity, priority, and current status.

## Defect Table
| Defect ID | GitHub Issue | Title | Severity | Priority | Status | Triage Decision | Found By | Test Reference |
|---|---|---|---|---|---|---|---|---|
| DEF-01 | #1 | API allows invalid status transitions (bypasses TICKET_STATUS_CHOICES_FLOW) | High | P2 | Open | Accepted as defect — will be re-tested when upstream fixes serializer validation | Member 2 | tests/team/api/test_ticket_api.py::test_defect_api_bypasses_state_machine |
| DEF-02 | #2 | API status change does not create FollowUp audit record | High | P2 | Open | Accepted as defect — audit gap, logged for upstream | Member 2 | tests/team/api/test_ticket_api.py::test_defect_api_status_change_no_followup |

## Triage Notes
- Both defects are in the REST API layer, not the Web UI layer.
- Both are documented as "known defects" in the test suite: the tests assert the current buggy behavior and include comments referencing the GitHub Issue and docs/test_basis.md TB-02/TB-03.
- When upstream fixes these defects, the tests must be updated to assert the correct behavior (400 for invalid transition, FollowUp created on status change).
- Neither defect blocks the Web UI workflows (UC-01, UC-02) because the Web UI uses update_ticket() which enforces the state machine and creates FollowUps.

## Linked Risks
- DEF-01 → Risk PR-01 (API bypasses state machine)
- DEF-02 → Risk PR-03 (Missing FollowUp audit trail)
