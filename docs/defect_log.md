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

---

## Defect Root Cause Investigations

### DEF-01: Root Cause Analysis

#### 5 Whys
| # | Why | Answer |
|---|-----|--------|
| 1 | Why does the API bypass the ticket state machine? | `TicketViewSet` (`src/helpdesk/views/api.py:104-146`) has no `update` / `partial_update` / `perform_update` override, so DRF's default `UpdateModelMixin` calls `serializer.save()` directly. |
| 2 | Why does `serializer.save()` not consult the state machine? | `TicketSerializer` (`src/helpdesk/serializers.py:304-307`) only performs a `ChoiceField` membership check on `status` (integer in 1..5). It does not import or call `Ticket._get_allowed_status_flow`. |
| 3 | Why wasn't `_get_allowed_status_flow` invoked from the serializer or model save? | The state machine lives as a model instance method (`src/helpdesk/models.py:817-834`) and is CALLED from staff UI (`src/helpdesk/views/staff.py:780-840`) and public views (`src/helpdesk/views/public.py:241,396`) as imperative code — it was never wired as a validation hook (`clean()` / `full_clean()` / `post_save`). |
| 4 | Why was the state machine kept as an imperative call rather than a hook? | Original django-helpdesk design pre-dates the REST API. The state machine was implemented to satisfy the UI forms specifically. The REST API was added later as a thin CRUD wrapper without refactoring the state machine into an enforced layer. |
| 5 | Why wasn't API parity enforced when the API was added? | No test, CI gate, or review checklist required API/UI business-rule parity at the time the API PR landed. FR-06 specified the workflow but not explicitly "for every entry point". |

**Root cause (systemic):** Business rules (state machine) exist as instance methods called imperatively from UI views, not as validation hooks on the model/serializer layer. Every non-UI entry point silently bypasses them.

#### Ishikawa (Fishbone) — Category Breakdown (ASCII)
```text
                      API bypasses state machine (DEF-01)
                                      ▲
   ┌───────────┬───────────┬──────────┴──────────┬───────────┬───────────┐
 People     Process      Code                  Data     Environment Requirements
   │           │           │                     │           │           │
No API-QA   No parity   State machine         Ticket      API added   FR-06 defined
review for  gate in CI  is imperative         model has   later as    UI workflow;
API PRs     for business method called        no clean()  thin CRUD   API parity
            rules       only from UI          hook on     wrapper     never written
                        (staff.py,            status
                        public.py);           validation
                        TicketSerializer
                        skips it
```

- **People:** No API-specific QA review during the API PR.
- **Process:** No code review gate checking UI/API business-rule parity.
- **Code:** State machine implemented only in `staff.py` and `public.py`, not extracted to a domain service.
- **Data:** `Ticket` model has no `clean()` / transition validation; no shared layer.
- **Environment:** API added later as thin CRUD wrapper, no architectural refactor.
- **Requirements:** FR-06 defined UI workflow but did not explicitly mandate API parity (parity was assumed).

#### CAPA — Corrective & Preventive Actions
| Type | Action | Owner | Effort | Verification |
|---|---|---|---|---|
| Corrective | Extract `_get_allowed_status_flow` into a reusable `TicketTransitionService.validate(current, target)` and invoke it from `TicketViewSet.perform_update` | Backend | 2h | Unit test: PATCH OPEN→REOPENED returns 400 with `allowed_transitions` in error body |
| Corrective | Add API test `test_api_rejects_invalid_transition` | QA (M2) | 30m | Test fails before fix, passes after |
| Preventive | Add model-level `clean()` override on `Ticket` that validates status transitions — enforced on `full_clean()` and called by the serializer's `validate()` | Backend | 3h | SonarQube shows single source of truth; duplication score unchanged |
| Preventive | CI gate: any module that mutates `Ticket.status` must import `TicketTransitionService` (custom flake8 check + review checklist) | DevOps (M1) | 1h | CI fails if `status` is set outside the service |

#### Severity Reclassification Justification
- **Severity:** High (confirmed)
- **Justification:** State-machine bypass allows API clients (mobile apps, scripts) to reopen CLOSED tickets or jump OPEN→CLOSED directly, bypassing SLA and audit requirements. Reports grouping by status become unreliable. Direct user impact: SLA tracking and compliance metrics break for programmatic clients.
- **Residual risk after CAPA:** Low (with the `clean()` hook + CI gate).

---

### DEF-02: Root Cause Analysis

#### 5 Whys
| # | Why | Answer |
|---|-----|--------|
| 1 | Why does an API status change create zero FollowUp rows? | The API update path (`TicketViewSet` → `serializer.save()`) never calls `update_ticket()` from `src/helpdesk/update_ticket.py`, which is the ONLY function that creates FollowUp rows on status change (lines 305-365). |
| 2 | Why doesn't `Ticket.save()` create a FollowUp? | `Ticket.save()` (`src/helpdesk/models.py:646-650`) only truncates the title and calls `super().save()`. No status-change detection, no FollowUp creation. |
| 3 | Why is there no `post_save` signal creating a FollowUp? | Zero `post_save` signals are connected to the `Ticket` model. The only `post_save` in the codebase attaches to `User` (`src/helpdesk/models.py:1848`). |
| 4 | Why is FollowUp creation only in `update_ticket.py` called from `staff.py`? | Original design: `update_ticket()` is a utility designed for the staff UI form submission flow (`src/helpdesk/views/staff.py:824`). When the REST API was added, it saved the Ticket directly without routing through `update_ticket()`. |
| 5 | Why wasn't audit-trail parity between UI and API tested? | FR-07 specified "follow-ups persist" but not "every status change creates a FollowUp regardless of entry point". No CI check asserted parity. |

**Root cause (systemic):** Audit-trail logic is imperative code in a UI-specific utility (`update_ticket.py`) rather than a model-level hook or domain service. Every non-UI entry point silently skips it.

#### Ishikawa (Fishbone) — Category Breakdown (ASCII)
```text
                  API status change → no FollowUp (DEF-02)
                                      ▲
   ┌───────────┬───────────┬──────────┴──────────┬───────────┬───────────┐
 People     Process      Code                  Data     Environment Requirements
   │           │           │                     │           │           │
No audit    No parity   FollowUp              FollowUp    API added   FR-07 only
parity      test in CI  created in            schema has  later as    said "follow-ups
review                  update_ticket.py      no auto-    thin CRUD   persist" not
                        called only from      create      wrapper     "every status
                        staff.py;             hook on                 change creates
                        no post_save          Ticket                  one regardless
                        signal                                        of entry point"
```

- **People:** No reviewer responsible for audit-trail parity.
- **Process:** CI has no test asserting "every status change → 1 FollowUp".
- **Code:** FollowUp creation is inline in `update_ticket.py`; no `post_save` signal on `Ticket`.
- **Data:** FollowUp schema has no automatic hook; created only when explicitly written.
- **Environment:** API added post-hoc; no architectural refactor.
- **Requirements:** FR-07 ambiguous — "follow-ups persist" not "follow-ups auto-created on every status change".

#### CAPA — Corrective & Preventive Actions
| Type | Action | Owner | Effort | Verification |
|---|---|---|---|---|
| Corrective | Add `post_save` signal on `Ticket` that detects `status` change and creates a FollowUp row (`title="Status: {old}→{new}"`, `user` from middleware threadlocal) | Backend | 3h | PATCH status → `GET /api/followups/?ticket={id}` returns exactly 1 new row |
| Corrective | Backfill FollowUp rows for tickets already updated via API in the demo DB | Backend | 30m | Row count matches historical PATCH count |
| Preventive | Update existing test `test_cross_workflow_submission_to_resolution_to_close` — after the fix, change the assertion from "documents 0 followups (DEF-02)" to "asserts 2 followups created" | QA (M2) | 30m | Test passes post-fix |
| Preventive | CI check: any code path mutating `Ticket.status` must trigger `FollowUp` creation (code-review checklist + custom lint) | DevOps (M1) | 1h | Checklist + lint failure when violated |

#### Severity Reclassification Justification
- **Severity:** High (confirmed)
- **Justification:** Audit trail is a compliance requirement (SOC 2, ISO 27001). Missing FollowUp rows on API status changes break the audit trail for programmatic clients (mobile apps, integrations). Risk of failed audit or inability to reconstruct ticket history for API-driven changes.
- **Residual risk after CAPA:** Low.

---

## Pareto Analysis — Defect Categories

### Root Cause Categories (across all logged defects)
| Category | Defect(s) | Frequency | Cumulative % |
|---|---|---|---|
| Layer separation (business logic in UI-call path, not a model/serializer hook) | DEF-01, DEF-02 | 2 | 100% |
| Field-level validation | — | 0 | 100% |
| Concurrency / atomicity | — (recovery test passed) | 0 | 100% |
| Access control / RBAC | — | 0 | 100% |

### Pareto Insight (80/20)
**100% of current defects share a single systemic root cause:** business rules are implemented as imperative code called from UI views (`_get_allowed_status_flow` called by `staff.py`, `update_ticket()` called by `staff.py`), not as model/serializer hooks. The REST API — added later — silently bypasses both.

**High-leverage action:** Extract the two rules (state machine + audit trail) into a shared `src/helpdesk/domain/` service layer invoked from both `staff.py` and `api.py`. A single architectural fix prevents both current defects AND future regressions whenever new entry points (CLI, webhooks, GraphQL) are added.

### Defect Severity Distribution
| Severity | Count | Defects |
|---|---|---|
| Critical | 0 | — |
| High | 2 | DEF-01, DEF-02 |
| Medium | 0 | — |
| Low | 0 | — |

### Recommended Architectural Refactor (tied to Pareto)
1. Create `src/helpdesk/domain/transitions.py` — pure function `validate_transition(current_status, target_status) -> bool` (source of truth for state machine).
2. Create `src/helpdesk/domain/audit.py` — `create_audit_followup(ticket, old_status, new_status, user)` (single source for FollowUp creation).
3. Invoke both from `TicketViewSet.perform_update` AND from `update_ticket()` (so UI and API become equivalent).
4. Add model `clean()` override on `Ticket` that calls `validate_transition` when `status` changes.
5. CI gate: any module that mutates `Ticket.status` must import from `domain/`.
