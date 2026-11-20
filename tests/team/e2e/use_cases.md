# End-to-End Use Case Specifications: Ticket Lifecycle

*These use cases are derived from the test basis in docs/test_basis.md and will be automated with Playwright in tests/team/e2e/.*

---

## UC-01: Submit Ticket with Priority and Initial State Enforcement

- **Actors:** Customer (`sam`), Staff (`alice`)
- **Preconditions:**
  - User is authenticated in the system.
  - At least one active and accessible Queue exists.
- **Main Flow (Normal Submission):**
  1. Actor navigates to the ticket submission form (`/tickets/submit/`).
  2. Actor selects an active Queue from the dropdown.
  3. Actor enters a valid Ticket Title (summary of problem).
  4. Actor enters a descriptive Issue Description.
  5. Actor selects Priority `3` (Normal).
  6. Actor clicks the "Submit Ticket" button.
  7. System validates inputs and creates the ticket.
  8. System redirects Actor to the confirmation/view page displaying the newly assigned Ticket ID.
- **Alternative Flow A1 (Minimum Boundary Priority):**
  - In step 5, Actor selects Priority `1` (1. Critical).
  - System successfully creates the ticket with `priority = 1`.
- **Alternative Flow A2 (Maximum Boundary Priority):**
  - In step 5, Actor selects Priority `5` (5. Very Low).
  - System successfully creates the ticket with `priority = 5`.
- **Exception Flow E1 (Empty Title):**
  - In step 3, Actor leaves the Title input empty.
  - System halts submission, displays an inline validation error ("This field is required."), and does not create any Ticket record in the database.
- **Exception Flow E2 (Out-of-Bounds Priority or Missing Queue):**
  - In step 5, Actor submits a payload with priority `0` or `6`, or omits the mandatory Queue selection.
  - System rejects the submission with a validation error; total database Ticket count remains unchanged.
- **Postconditions:**
  - Exactly one new Ticket record is created in the database.
  - Initial `status` is strictly enforced as `OPEN` (`1`).
  - Ticket fields (`queue`, `title`, `description`, `priority`) match user inputs.
- **Traces to:** `FR-01`, `FR-02`, `FR-03`

---

## UC-02: Resolve and Close an Open Ticket

- **Actors:** Staff (`alice`)
- **Preconditions:**
  - An `OPEN` ticket created in UC-01 exists.
  - Staff actor `alice` is authenticated and has permission to access the ticket's assigned Queue.
- **Main Flow (Two-Step Resolution & Closure):**
  1. Actor navigates to the staff ticket detail view (`/tickets/<id>/`).
  2. Actor enters a resolution comment in the response form.
  3. Actor selects the new status `RESOLVED` (`3`) from the allowed status dropdown.
  4. Actor submits the update form.
  5. System validates the transition (`OPEN -> RESOLVED`), updates `Ticket.status` to `3`, and records a new `FollowUp` entry.
  6. Actor enters a closing comment.
  7. Actor selects the new status `CLOSED` (`4`) from the allowed status dropdown.
  8. Actor submits the update form.
  9. System validates the transition (`RESOLVED -> CLOSED`), updates `Ticket.status` to `4`, and records a second `FollowUp` entry.
- **Alternative Flow A1 (Mark as Duplicate):**
  - In step 3, Actor selects status `DUPLICATE` (`5`) instead of `RESOLVED`.
  - System validates the transition (`OPEN -> DUPLICATE`), persists `Ticket.status = 5`, and records the corresponding `FollowUp` record.
- **Alternative Flow A2 (Comment Without Status Change):**
  - In step 2, Actor enters a public followup comment.
  - In step 3, Actor retains the current status as `OPEN` (`1`).
  - System records the new `FollowUp` entry while `Ticket.status` remains unchanged as `1`.
- **Exception Flow E1 (Disallowed State Transition):**
  - Actor attempts an illegal status transition from `OPEN` directly to `REOPENED` (`2`) (disallowed by `TICKET_STATUS_CHOICES_FLOW`).
  - System rejects the update request with a validation error; `Ticket.status` remains unchanged as `OPEN`.
- **Exception Flow E2 (Non-Existent Ticket ID):**
  - Actor attempts to navigate to or submit an update for an invalid or non-existent ticket ID.
  - System responds with HTTP `404 Not Found` (or an appropriate object-not-found error page).
- **Postconditions:**
  - `Ticket.status` is updated to `CLOSED` (`4`) or `DUPLICATE` (`5`).
  - Associated `FollowUp` audit records are created and linked to the ticket for each transition.
- **Traces to:** `FR-06`, `FR-07`
