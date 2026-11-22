# Phase 5: End-to-End Playwright Automation (UC-01 & UC-02)

**Course:** SE3002 Software Quality Engineering  
**Project:** `django-helpdesk`  
**Team Member:** Member 1 (Area 1: Static Analysis, Unit Testing, Coverage, Mutation, CI)  
**Branch:** `m1/static-unit-ci`  
**Date:** Fall 2026  

---

## 1. Executive Summary

In Phase 5, Member 1 automated and validated the primary ticket lifecycle end-to-end workflows using **Playwright for Python** (`playwright==1.65.2`, `pytest-playwright==0.10.0`) in combination with `pytest-django`'s `live_server` fixture.

### Key Architectural Highlights
1. **Self-Contained & Deterministic:**
   - Both test suites ([`tests/team/e2e/test_uc01_ticket_submission.py`](file:///e:/sqe/django-helpdesk/tests/team/e2e/test_uc01_ticket_submission.py) and [`tests/team/e2e/test_uc02_resolve_close.py`](file:///e:/sqe/django-helpdesk/tests/team/e2e/test_uc02_resolve_close.py)) automatically start an ephemeral live Django HTTP server via `live_server` with transactional database isolation (`@pytest.mark.django_db(transaction=True)`).
   - Uses `os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"` to permit concurrent synchronous Playwright API interactions and Django ORM assertions without deadlocks.
   - Fully automated and portable: runs natively on local Windows workstations and identically in Linux CI environments (`ubuntu-latest`) without requiring a pre-existing manual server process.
2. **Robust Multi-Form DOM Selector Strategy:**
   - Identified that `django-helpdesk` base templates render multiple forms on public and staff pages (such as header language selection forms and search modals containing generic `button[type="submit"]` elements).
   - Replaced fragile blanket submit selectors with exact accessible locator queries (`page.get_by_role("button", name="Create Ticket")` and `page.get_by_role("button", name="Update Ticket")`).
3. **Dual-Layer Verification (UI Flow + Deep Database Assertions):**
   - In addition to browser-level assertions (URL redirections, status messages, 404 responses), every test directly queries the underlying SQLite database via the Django ORM to prove state persistence, field boundaries, and `FollowUp` audit trail integrity.
4. **100% Pass Rate:** All **10 automated test scenarios** (5 for UC-01 and 5 for UC-02) pass cleanly in ~27 seconds.

---

## 2. Requirements Traceability Matrix (Use Cases to Tests)

| Use Case ID | Scenario Name | Test Function Name | Functional Requirements | DB Assertions | Result |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **UC-01** | Main Flow: Valid Submission | `test_uc01_main_flow_valid_submission` | `FR-01`, `FR-02`, `FR-03` | Status = `OPEN` (1), Priority = 3, Queue assigned | **PASSED** |
| **UC-01** | Alt Flow A1: Min Boundary Priority | `test_uc01_alt_flow_minimum_boundary_priority_1` | `FR-01`, `FR-02` | Status = `OPEN` (1), Priority = 1 (Critical) | **PASSED** |
| **UC-01** | Alt Flow A2: Max Boundary Priority | `test_uc01_alt_flow_maximum_boundary_priority_5` | `FR-01`, `FR-02` | Status = `OPEN` (1), Priority = 5 (Very Low) | **PASSED** |
| **UC-01** | Exception E1: Blank Title | `test_uc01_exception_flow_empty_title` | `FR-01` | Submission blocked; 0 DB tickets created | **PASSED** |
| **UC-01** | Exception E2: Missing Queue | `test_uc01_exception_flow_missing_queue` | `FR-02` | Submission blocked; 0 DB tickets created | **PASSED** |
| **UC-02** | Main Flow: Two-Step Resolve & Close | `test_uc02_main_flow_resolve_and_close_ticket` | `FR-06`, `FR-07` | `OPEN (1) -> RESOLVED (3) -> CLOSED (4)`; 2 FollowUps | **PASSED** |
| **UC-02** | Alt Flow A1: Mark as Duplicate | `test_uc02_alt_flow_mark_as_duplicate` | `FR-06`, `FR-07` | `OPEN (1) -> DUPLICATE (5)`; FollowUp logged | **PASSED** |
| **UC-02** | Alt Flow A2: Followup Comment | `test_uc02_alt_flow_comment_without_status_change` | `FR-07` | Status remains `OPEN (1)`; FollowUp logged | **PASSED** |
| **UC-02** | Exception E1: Disallowed State Transition | `test_uc02_exception_flow_disallowed_state_transition` | `FR-03`, `FR-06` | Illegal status (`REOPENED`) excluded from UI | **PASSED** |
| **UC-02** | Exception E2: Non-Existent Ticket ID | `test_uc02_exception_flow_non_existent_ticket_id` | Robustness | HTTP 404 response returned | **PASSED** |

---

## 3. UC-01 Detailed Implementation: Ticket Submission

**File:** [`tests/team/e2e/test_uc01_ticket_submission.py`](file:///e:/sqe/django-helpdesk/tests/team/e2e/test_uc01_ticket_submission.py)  
**Target View:** [`src/helpdesk/views/public.py`](file:///e:/sqe/django-helpdesk/src/helpdesk/views/public.py) (`create_ticket`, `PublicTicketForm`)  
**Actors:** Customer (`sam`), Support Queue (`network-support`)

```mermaid
sequenceDiagram
    autonumber
    actor Sam as Customer (sam)
    participant Browser as Playwright Chromium
    participant Django as Django Live Server
    participant DB as SQLite DB

    Sam->>Browser: Navigate /login/?next=/tickets/submit/
    Browser->>Django: POST credentials (sam/Pa33w0rd)
    Django-->>Browser: Session Cookie + 302 Redirect to /tickets/submit/
    Sam->>Browser: Select Queue, Title, Body, Priority=3
    Sam->>Browser: Click "Create Ticket"
    Browser->>Django: POST /tickets/submit/ (PublicTicketForm)
    Django->>DB: INSERT Ticket (status=1, priority=3, queue_id=1)
    DB-->>Django: Ticket ID #1 saved
    Django-->>Browser: 302 Redirect to /tickets/view/?ticket=...
    Browser-->>Sam: Ticket View Confirmation Page
```

### Flow Specifications & Assertions

#### 1. Main Flow: Normal Ticket Submission
- **Scenario:** Customer submits a valid ticket with title `"Network Connectivity Outage in Building B"`, body description, and Priority `3` (Normal).
- **UI Assertion:** URL navigates away from `/tickets/submit/` to `/tickets/view/?ticket=...`.
- **Database Assertion:**
  ```python
  assert Ticket.objects.count() == initial_count + 1
  ticket = Ticket.objects.latest("id")
  assert ticket.priority == 3
  assert ticket.status == Ticket.OPEN_STATUS  # Strictly 1
  assert ticket.queue.slug == "network-support"
  ```

#### 2. Alternative Flows A1 & A2: Boundary Priority Values
- **A1 (Minimum Boundary):** Priority `1` (Critical) submitted. Database asserts `ticket.priority == 1` and `ticket.status == Ticket.OPEN_STATUS`.
- **A2 (Maximum Boundary):** Priority `5` (Very Low) submitted. Database asserts `ticket.priority == 5` and `ticket.status == Ticket.OPEN_STATUS`.

#### 3. Exception Flows E1 & E2: Input Validation & Zero DB Pollution
- **E1 (Empty Title):** Title left blank. Uses `ticket_form.evaluate('el => el.setAttribute("novalidate", "novalidate")')` to bypass client-side HTML5 restrictions and assert server-side validation enforcement. The page remains on `/tickets/submit/` and `Ticket.objects.count() == initial_count`.
- **E2 (Missing Queue):** Queue selection omitted (`value = ""`). The submission is rejected; `Ticket.objects.count() == initial_count`.

---

## 4. UC-02 Detailed Implementation: Resolve and Close Ticket Lifecycle

**File:** [`tests/team/e2e/test_uc02_resolve_close.py`](file:///e:/sqe/django-helpdesk/tests/team/e2e/test_uc02_resolve_close.py)  
**Target View:** [`src/helpdesk/views/staff.py`](file:///e:/sqe/django-helpdesk/src/helpdesk/views/staff.py) (`view_ticket`, `TicketOptionForm`)  
**Actors:** Staff (`alice`), Target Ticket (`Ticket #1`)

```mermaid
sequenceDiagram
    autonumber
    actor Alice as Staff (alice)
    participant Browser as Playwright Chromium
    participant Django as Django Live Server
    participant DB as SQLite DB

    Alice->>Browser: Navigate /tickets/1/
    Browser->>Django: GET /tickets/1/
    Django-->>Browser: Staff Ticket View (Status: OPEN)
    Alice->>Browser: Select Status=3 (RESOLVED), Comment="Root cause fixed"
    Alice->>Browser: Click "Update Ticket"
    Browser->>Django: POST /tickets/1/ (new_status=3)
    Django->>DB: UPDATE Ticket (status=3); INSERT FollowUp(3)
    DB-->>Django: Saved
    Django-->>Browser: 302 Redirect /tickets/1/ (Status Badge: Resolved)
    Alice->>Browser: Select Status=4 (CLOSED), Comment="Confirmed with client"
    Alice->>Browser: Click "Update Ticket"
    Browser->>Django: POST /tickets/1/ (new_status=4)
    Django->>DB: UPDATE Ticket (status=4); INSERT FollowUp(4)
    DB-->>Django: Saved
    Django-->>Browser: 302 Redirect /tickets/1/ (Status Badge: Closed)
```

### Flow Specifications & Assertions

#### 1. Main Flow: Two-Step Resolution & Closure
- **Step 1 (Open -> Resolved):** Staff member `alice` enters comment `"Subnet gateway ARP cache cleared. Connectivity restored."`, selects `new_status = 3` (`RESOLVED`), and clicks `Update Ticket`.
  - Database asserts `ticket.status == Ticket.RESOLVED_STATUS` (`3`).
  - Audit trail asserts `FollowUp.objects.filter(ticket=ticket).count() == 1` with matching comment text and `user = alice`.
- **Step 2 (Resolved -> Closed):** Staff member enters comment `"User verified all workstations operational. Closing ticket."`, selects `new_status = 4` (`CLOSED`), and clicks `Update Ticket`.
  - Database asserts `ticket.status == Ticket.CLOSED_STATUS` (`4`).
  - Audit trail asserts `FollowUp.objects.filter(ticket=ticket).count() == 2`.

#### 2. Alternative Flows A1 & A2: Duplicate & Comment Updates
- **A1 (Mark as Duplicate):** Staff selects `new_status = 5` (`DUPLICATE`) with comment `"Duplicate of Network Incident INC-102"`. Database asserts `ticket.status == Ticket.DUPLICATE_STATUS` and 1 `FollowUp` recorded.
- **A2 (Comment Without Status Change):** Staff enters public update `"Investigating switch port configurations."` while maintaining `new_status = 1` (`OPEN`). Database asserts `ticket.status == Ticket.OPEN_STATUS` and 1 `FollowUp` comment recorded.

#### 3. Exception Flows E1 & E2: Disallowed Transitions & 404 Guard
- **E1 (Disallowed State Transition):** Verifies that the staff UI dynamically enforces `get_allowed_status_flow` (derived from `TICKET_STATUS_CHOICES_FLOW`). For an `OPEN` ticket, `REOPENED` (`2`) is strictly excluded from UI options.
- **E2 (Non-Existent Ticket ID):** Staff navigates to `/tickets/999999/`. Playwright captures the HTTP response and asserts `response.status == 404`.

---

## 5. End-to-End Test Execution Results

```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
django: version: 6.1.3, settings: tests.test_settings (from ini)
rootdir: E:\sqe\django-helpdesk
configfile: pytest.ini
plugins: cov-7.1.0, django-4.14.0, playwright-0.10.0
collected 10 items

tests/team/e2e/test_uc01_ticket_submission.py::test_uc01_main_flow_valid_submission[chromium] PASSED [ 10%]
tests/team/e2e/test_uc01_ticket_submission.py::test_uc01_alt_flow_minimum_boundary_priority_1[chromium] PASSED [ 20%]
tests/team/e2e/test_uc01_ticket_submission.py::test_uc01_alt_flow_maximum_boundary_priority_5[chromium] PASSED [ 30%]
tests/team/e2e/test_uc01_ticket_submission.py::test_uc01_exception_flow_empty_title[chromium] PASSED [ 40%]
tests/team/e2e/test_uc01_ticket_submission.py::test_uc01_exception_flow_missing_queue[chromium] PASSED [ 50%]
tests/team/e2e/test_uc02_resolve_close.py::test_uc02_main_flow_resolve_and_close_ticket[chromium] PASSED [ 60%]
tests/team/e2e/test_uc02_resolve_close.py::test_uc02_alt_flow_mark_as_duplicate[chromium] PASSED [ 70%]
tests/team/e2e/test_uc02_resolve_close.py::test_uc02_alt_flow_comment_without_status_change[chromium] PASSED [ 80%]
tests/team/e2e/test_uc02_exception_flow_disallowed_state_transition[chromium] PASSED [ 90%]
tests/team/e2e/test_uc02_exception_flow_non_existent_ticket_id[chromium] PASSED [100%]

======================= 10 passed, 2 warnings in 27.44s =======================
```

---

## 6. Viva Demonstration & Verification Guide

### Live Demo Commands
```powershell
# Run the complete Playwright E2E suite for UC-01 and UC-02
.\venv\Scripts\pytest.exe tests/team/e2e/test_uc01_ticket_submission.py tests/team/e2e/test_uc02_resolve_close.py -v

# Run individual use cases
.\venv\Scripts\pytest.exe tests/team/e2e/test_uc01_ticket_submission.py -v
.\venv\Scripts\pytest.exe tests/team/e2e/test_uc02_resolve_close.py -v

# Run combined full test suite (84 Unit Tests + 10 E2E Tests = 94 Tests)
.\venv\Scripts\pytest.exe tests/team/unit/ tests/team/e2e/ -q
```
