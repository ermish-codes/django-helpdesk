# Requirements Traceability Matrix (RTM)

This matrix maps the 8 functional requirements (FR-01 through FR-08) of the `django-helpdesk` Ticket Management module to automated test cases implemented in the repository.

| FR ID | Requirement Summary | Test Level | Test File / Function | Status |
| :--- | :--- | :---: | :--- | :---: |
| **FR-01** | **Priority Boundary:** Priority values must be strictly validated between 1 and 5; values <= 0 or >= 6 must be rejected with HTTP 400. | API / Integration | `tests/team/api/test_ticket_api.py::test_priority_boundary_valid`<br>`tests/team/api/test_ticket_api.py::test_priority_boundary_invalid` | **Covered** |
| **FR-02** | **Forced OPEN Status:** Creating a ticket via API must set status to OPEN (1) regardless of status provided in the creation payload. | API / Integration | `tests/team/api/test_ticket_api.py::test_post_forces_open_status` | **Covered** |
| **FR-03** | **Title & Queue Boundary:** Ticket title must not be empty (minLength: 1) and must not exceed 200 characters; valid lengths (1, 200) succeed. | API / Integration | `tests/team/api/test_ticket_api.py::test_title_boundary` | **Covered** |
| **FR-04** | **Customer Isolation:** Customers (`is_staff=False`) must not view tickets belonging to other queues or customers via `/api/tickets/`. | API / Integration | `tests/team/api/test_ticket_api.py::test_customer_cannot_list_tickets`<br>`tests/team/api/test_ticket_api.py::test_customer_can_list_own_tickets` | **Covered** |
| **FR-05** | **Staff Queue Guard:** Staff users must only view and manage tickets belonging to queues they are assigned to. | API / E2E | `tests/team/api/test_ticket_api.py` (API queue restriction check missing upstream; Web UI E2E test pending) | **Partial** |
| **FR-06** | **State Machine Transition:** Status changes must follow `TICKET_STATUS_CHOICES_FLOW` (e.g. CLOSED cannot directly transition to OPEN). | API / Integration | `tests/team/api/test_ticket_api.py::test_defect_api_bypasses_state_machine` (documents known defect TB-02) | **Covered** |
| **FR-07** | **FollowUp Persistence:** Modifying ticket status must create an audit record in `FollowUp` documenting the state change. | API / Integration | `tests/team/api/test_ticket_api.py::test_defect_api_status_change_no_followup` (documents known defect TB-03) | **Covered** |
| **FR-08** | **Staff-Only API Guard:** Non-staff customer accounts must be blocked from creating tickets via the REST API (`POST /api/tickets/`). | API / Integration | `tests/team/api/test_ticket_api.py::test_customer_cannot_create_ticket` | **Covered** |
