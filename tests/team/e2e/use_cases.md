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
## UC-05: Unauthorized Access & Customer Isolation (RBAC Check)

| Field | Details |
| :--- | :--- |
| **Use Case ID** | UC-05 |
| **Title** | Unauthorized Access & Customer Isolation (RBAC Check) |
| **Actor** | Customer (`sam`), Unauthenticated User |
| **Preconditions** | 1. Customer `sam` is authenticated.<br>2. Other customers' tickets exist in the database.<br>3. Staff dashboard URL is known. |
| **Postconditions** | 1. Unauthorized access attempts are blocked (403/404/Redirect).<br>2. No sensitive data (other users' tickets) is leaked.<br>3. Customer can still access their own resources normally. |
| **Traces to** | FR-04 (Customer ticket isolation), FR-05 (RBAC multi-condition guard) |

### Main Flow: Customer Attempts Unauthorized Access (Denied)
1. Customer `sam` logs into the system and lands on the homepage (`/`).
2. `sam` navigates to the "My Tickets" view and confirms their own tickets are visible.
3. `sam` attempts to access another customer's ticket by directly manipulating the URL (e.g., `/tickets/<other_id>/`).
4. **System response:** Returns HTTP 403 (Forbidden) or 404 (Not Found), blocking access.
5. `sam` attempts to access the staff dashboard (`/tickets/`).
6. **System response:** Redirects `sam` to the login page or homepage with an access denied message.

### Alternative Flow 1: Valid Customer Action (Allowed)
- **Trigger:** `sam` accesses their own ticket via `/tickets/<own_id>/`.
- **Outcome:** System displays the ticket details successfully. No access denied error.

### Alternative Flow 2: Public View Access (If Enabled)
- **Trigger:** A feature flag (e.g., `HELPDESK_VIEW_A_TICKET_PUBLIC`) is enabled, and a user tries to view a ticket without logging in.
- **Outcome:** System either displays the ticket publicly (if configured) or redirects to the login page. *This flow tests the system's configuration boundary.*

### Exception Flow 1: Unauthenticated Access
- **Trigger:** A completely unauthenticated user (no session) tries to access `/tickets/` (staff dashboard).
- **Outcome:** System immediately redirects to `/login/?next=/tickets/`. Access is completely denied.

### Exception Flow 2: Session Expiry
- **Trigger:** `sam`'s session expires while they are on the ticket submission page and they try to submit.
- **Outcome:** System rejects the submission and redirects to the login page with a session expired message. No orphaned ticket is created.

---

## UC-06: Keyboard-Only Ticket Submission (Accessibility Flow)

| Field | Details |
| :--- | :--- |
| **Use Case ID** | UC-06 |
| **Title** | Keyboard-Only Ticket Submission (Accessibility Flow) |
| **Actor** | Customer (`sam`) |
| **Preconditions** | 1. Customer `sam` is authenticated.<br>2. The ticket submission form is open (`/tickets/submit/`). |
| **Postconditions** | 1. Ticket successfully created using only the keyboard.<br>2. Focus indicators are visible at every step.<br>3. Error messages (if any) are announced and focused correctly. |
| **Traces to** | FR-01 (Ticket submission), Accessibility Requirements (Keyboard Nav) |

### Main Flow: Successful Keyboard Navigation & Submission
1. `sam` opens the ticket submission form and presses `Tab`.
2. Focus moves logically to the **Queue** dropdown. `sam` selects an option using arrow keys.
3. `sam` presses `Tab` -> Focus moves to **Title** input. Types a valid title.
4. `sam` presses `Tab` -> Focus moves to **Description** input. Types a valid description.
5. `sam` presses `Tab` -> Focus moves to **Priority** dropdown. Selects Priority `3` using arrow keys.
6. `sam` presses `Tab` -> Focus moves to the **Submit** button.
7. `sam` presses `Enter`.
8. Form submits successfully; confirmation page is displayed.

### Alternative Flow 1: Backward Navigation (`Shift+Tab`)
- **Trigger:** In step 4, `sam` realizes a mistake in the Title.
- **Outcome:** `sam` presses `Shift+Tab` to move focus backward to the Title field, edits it, and then uses `Tab` again to proceed forward to submission.

### Alternative Flow 2: Screen Reader Label Association
- **Trigger:** `sam` uses a screen reader while navigating via keyboard.
- **Outcome:** Every focused field reads its associated `<label>` (e.g., "Title, edit text"). The submit button reads "Submit Ticket, button". No unlabeled fields exist.

### Exception Flow 1: Keyboard Trap
- **Trigger:** `sam` uses `Tab` to navigate, but focus gets stuck in a modal, iframe, or complex UI component (e.g., a date picker) and cannot escape using `Tab` or `Esc`.
- **Outcome:** This is a defect. The test asserts that focus does *not* get trapped and can always move away from the component.

### Exception Flow 2: Error Focus on Validation Failure
- **Trigger:** `sam` submits the form with an empty Title.
- **Outcome:** The page reloads with an inline validation error. The test asserts that focus is automatically moved to the error message (or the invalid Title field) so that screen reader users are immediately aware of the error. The form is not submitted.