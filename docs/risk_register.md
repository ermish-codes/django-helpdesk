# Risk Register: django-helpdesk SQE Project

This register documents the identified product and project risks, evaluated based on Likelihood (1–5) and Impact (1–5), resulting in an overall Risk Score (Likelihood × Impact) and Risk Level (Low: 1–6, Medium: 7–14, High: 15–25).

| ID | Risk Description | Type | Likelihood (1-5) | Impact (1-5) | Score | Level | Mitigation / Technique |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **PR-01** | API bypasses state machine (`CLOSED -> OPEN` permitted via PATCH) | Product | 5 | 4 | 20 | **High** | API tests document bug as known defect; negative assertions assert 200 until upstream fix. |
| **PR-02** | Customer cannot create ticket via REST API (`POST /api/tickets/` returns 403) | Product | 4 | 3 | 12 | **Medium** | E2E Playwright tests cover customer ticket submission via web UI; API tests assert 403. |
| **PR-03** | Missing `FollowUp` audit trail on API status change via `PATCH` | Product | 5 | 3 | 15 | **High** | Automated tests assert current bug (delta = 0) to avoid false failures; defect logged in GitHub. |
| **PR-04** | Priority boundary accepts invalid values (< 1 or > 5) | Product | 2 | 4 | 8 | **Medium** | Automated Boundary Value Analysis (BVA) tests for 0, 1, 2, 4, 5, 6 with assert 400. |
| **PR-05** | Title length validation bypass (empty string or string > 200 chars) | Product | 2 | 3 | 6 | **Low** | BVA test coverage on title boundaries ("", 1, 200, 201 characters). |
| **PR-06** | Customer can access other users' tickets or queues via API | Product | 3 | 5 | 15 | **High** | Strict RBAC authorization tests validating 403 on `/api/tickets/` and isolation on `/api/user_tickets/`. |
| **PR-07** | Mutation testing reveals weak or false-positive assertions in test suite | Product | 4 | 3 | 12 | **Medium** | Mutation analysis (mutmut/cosmic-ray) to evaluate test suite quality and reinforce assertions. |
| **PR-08** | SonarQube code quality and test coverage fall below project gate threshold | Product | 3 | 3 | 9 | **Medium** | Automated CI pipeline gate enforcing code coverage thresholds before merging. |
| **PJ-01** | Team member becomes unavailable during project viva or evaluation week | Project | 2 | 4 | 8 | **Medium** | Cross-training across modules; shared documentation and co-authored test plans. |
| **PJ-02** | CI pipeline fails on main branch immediately prior to submission | Project | 3 | 5 | 15 | **High** | GitHub branch protection rules, required PR status checks, and local test verification before pushing. |
