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

---

## UC-03: Customer Views Own Ticket History & Isolation Check (FR-04)

| Field | Details |
| :--- | :--- |
| **Use Case ID** | UC-03 |
| **Title** | Customer Views Own Ticket History & Isolation Check |
| **Actor** | Customer (`sam`), Unauthenticated User |
| **Preconditions** | 1. Customer `sam` is authenticated.<br>2. `sam` has at least one OPEN ticket (#136) and one CLOSED ticket (#134).<br>3. Other customers' tickets exist in the system (e.g., ticket #4 submitted by `lucas.moreau`).<br>4. *Architecture Note:* The `/tickets/` endpoint is staff-only by design; customer ticket history is served at `/tickets/my-tickets/` and detail views at `/view/?ticket=<id>&email=<email>`. |
| **Postconditions** | 1. Customer views only their own submitted tickets.<br>2. No unauthorized ticket data (such as other customers' titles/descriptions) is displayed.<br>3. Read and denied access attempts leave the database state completely unchanged. |
| **Traces to** | FR-04 (Customer ticket isolation) |

### Main Flow: Customer Lists Own Tickets
1. Customer `sam` navigates to `/tickets/my-tickets/`.
2. System queries the customer ticket endpoint (`/api/user_tickets/`) filtered strictly by the authenticated user session.
3. System renders the interactive tickets table showing only tickets submitted by `sam`.
4. `sam` confirms only their own tickets appear (e.g., tickets #134, #135, #136). Other users' tickets (e.g., ticket #4) are completely absent.
5. `sam` clicks a ticket link (`/view/?ticket=136&email=sam.rivera@example.com`).
6. System displays the ticket details along with public followup history.

### Alternative Flow 1: Filter and View Closed Tickets with Resolution
- **Trigger:** In the "My Tickets" view (`/tickets/my-tickets/`), `sam` unchecks the "Hide Closed Tickets" filter checkbox.
- **Outcome:** The table refreshes to include closed tickets (such as #134). `sam` opens the closed ticket detail view and inspects the resolution information.

### Alternative Flow 2: Customer Adds Follow-up Reply to Own Open Ticket
- **Trigger:** On their own OPEN ticket detail page (`/view/?ticket=136&email=sam.rivera@example.com`), `sam` types a public follow-up comment into the response form and clicks submit.
- **Outcome:** System appends the new public followup to the ticket history. The comment appears in the followup list, and the ticket status remains OPEN.

### Exception Flow 1: Customer Denied Access to Another User's Ticket URL
- **Trigger:** Customer `sam` attempts to directly access another customer's ticket (ticket #4 submitted by `lucas.moreau`) via `/tickets/4/` or by tampering with the view parameters (`/view/?ticket=4&email=sam.rivera@example.com` or without Lucas's secret key).
- **Outcome:** System blocks access (returns HTTP 403/404 or redirects to login/home). The page does not render ticket #4's title ("Agent cannot see tickets of the Website queue") or body. Database state remains unchanged.

### Exception Flow 2: Unauthenticated User Redirected to Login on Ticket Detail
- **Trigger:** An unauthenticated visitor (no active session cookies) attempts to access a direct ticket URL such as `/tickets/1/` or `/tickets/4/`.
- **Outcome:** System intercepts the request and redirects the user to `/login/?next=...`. No ticket details or metadata are exposed.

---

## UC-04: Staff Dashboard Triage & Queue-Scoped Access (FR-05, FR-08)

| Field | Details |
| :--- | :--- |
| **Use Case ID** | UC-04 |
| **Title** | Staff Dashboard Triage & Queue-Scoped Access |
| **Actor** | Staff (`alice`, `bruno`), Customer (`sam`) |
| **Preconditions** | 1. Staff users `alice` and `bruno` are active in the system.<br>2. Multiple queues exist (Queue 1 "Django Helpdesk", Queue 2 "Some Product", Queue 3 "IT Support", etc.).<br>3. At least one unassigned OPEN ticket exists in Queue 1/2.<br>4. *Upstream Note:* In the baseline demo configuration (`demodesk.config.settings`), `HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION` is disabled by default (see FR-05 PARTIAL in `docs/rtm.md` and `docs/test_basis.md` TB-04). |
| **Postconditions** | 1. Assigned staff user is correctly updated on `Ticket.assigned_to`.<br>2. Unauthorized customer attempts to access the staff dashboard are blocked without data leakage.<br>3. Database state is preserved and restored upon test completion. |
| **Traces to** | FR-05 (Staff queue guard), FR-08 (Staff-only dashboard & API enforcement) |

### Main Flow: Staff Dashboard Triage and Self-Assignment ("Take")
1. Staff member `alice` logs in and navigates to the staff dashboard (`/tickets/` or `/dashboard/`).
2. System renders the triage interface including queue overviews and unassigned ticket queues.
3. `alice` locates an unassigned OPEN ticket and opens its detail view (`/tickets/<id>/`).
4. `alice` clicks the "Take" action link (`?take`) to assign the ticket to herself.
5. System updates `Ticket.assigned_to` to `alice`, logs a followup record, and updates the assignee badge on the interface.

### Alternative Flow 1: Staff Reassigns Ticket to Another Staff Member
- **Trigger:** On a ticket assigned to `alice`, `alice` selects another staff member (`bruno`) from the assignee dropdown in the ticket table and submits the change.
- **Outcome:** System updates `Ticket.assigned_to` to `bruno` (user ID 3) and records the reassignment in the followup audit log.

### Alternative Flow 2: Global Queue Visibility under Default Configuration
- **Trigger:** Queue permissions remain disabled globally (`HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION = False`, upstream demo baseline).
- **Outcome:** Staff members (`alice`, `bruno`) can view and triage tickets across all configured queues without per-queue ACL restrictions.

### Exception Flow 1: Queue-Scoped Ticket Access under Demo Configuration (Upstream Limitation)
- **Trigger:** Staff member `bruno` attempts to view a ticket in Queue 1 (e.g., ticket #1 or #4).
- **Outcome:** In the demo baseline where per-queue staff permissions are left disabled, `bruno` can open the ticket. The test verifies this documented upstream limitation (FR-05 PARTIAL), asserting ticket accessibility while confirming read-only integrity (no data altered). When per-queue permissions are enabled in production, this flow asserts HTTP 403 denial.

### Exception Flow 2: Non-Staff Customer Denied Access to Staff Dashboard
- **Trigger:** Customer `sam` (authenticated with customer credentials) attempts to navigate directly to the staff dashboard (`/tickets/`).
- **Outcome:** System denies access via `@helpdesk_staff_member_required`, redirecting `sam` to `/login/` or returning HTTP 403. No staff triage widgets or internal queues are revealed.
