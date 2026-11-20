# Test Plan: django-helpdesk Ticket Management Module

---

## 1. Scope
- **Target Application:** `django-helpdesk` (Ticket Management Module)
- **Workflows in Scope:**
  - Ticket Submission (Public, Staff, and API endpoints)
  - Ticket Triage, Assignment, and Status Resolution Workflows
- **Baseline Commit:** `aa36108b`
- **Upstream Repository:** `https://github.com/django-helpdesk/django-helpdesk`

---

## 2. Approach by Risk Level
Testing techniques and depths are determined based on assessed risk levels from the Risk Register:

- **High Risk:** 
  - Comprehensive API integration tests, unit test suites, and state machine transition tests.
  - Focuses on access control boundaries (RBAC), data corruption prevention, and defect documentation.
- **Medium Risk:** 
  - Automated Playwright End-to-End (E2E) tests covering web UI workflows, boundary input handling, and mutation testing analysis.
- **Low Risk:** 
  - Targeted manual exploratory testing and spot checks for UI styling, static text rendering, and informational messages.

---

## 3. Roles and Responsibilities
- **Member 1 (Unit & CI):** 
  - Unit test design and execution
  - Mutation testing analysis
  - GitHub Actions CI pipeline configuration and maintenance
- **Member 2 (API & Test Data Generation):** 
  - OpenAPI 3.0 specification authoring
  - Automated Equivalence Partitioning (EP) and Boundary Value Analysis (BVA) test data generators
  - REST API integration test suite development
- **Member 3 (E2E, Security & Performance):** 
  - Playwright E2E browser automation workflows
  - Security vulnerability scanning and credential safety
  - Performance and load testing (k6)
- **Shared Responsibility:** 
  - All team members contribute to and review test plan updates, risk management, and defect logging.

---

## 4. Test Environment
- **Web & Application Server:** Local Django development server running on `http://localhost:8000`
- **Database:** SQLite database seeded via demo fixtures (`demodesk/db.sqlite3`)
- **Authentication:** HTTP Basic Authentication (`Authorization: Basic <base64>`)
- **Runtime Dependencies:** Python 3.14 / 3.11+, Django >= 5.2, Django REST Framework >= 3.18, pytest, requests, PyYAML

---

## 5. Test Data Strategy
- **Synthetic Test Datasets:** Generated programmatically via [tests/team/datagen/generate_test_data.py](file:///d:/SQE_PROJECT/se3002-helpdesk/tests/team/datagen/generate_test_data.py) based on constraints extracted from OpenAPI schema (`tests/team/datagen/generated_data.json`).
- **Standard Personas & Seed Accounts:**
  - `admin` (Staff / Superuser administrator, `is_staff=True`)
  - `sam` (Customer / External user, `is_staff=False`)
  - `alice` (Staff Support Agent, `is_staff=True`)

---

## 6. Schedule
- **Week 1:** Project baseline setup, repository mirroring, environment initialization, and test basis definition.
- **Week 2:** OpenAPI 3.0 specification definition, automated test data generation (EP/BVA), and core API test suite execution.
- **Week 3:** Unit test expansion, mutation analysis, CI pipeline implementation, and automated regression checks.
- **Week 4:** Playwright E2E test suite implementation, security scanning, and k6 performance testing.
- **Week 5:** Final verification, defect validation, traceability reconciliation, and final test report generation.

---

## 7. Entry Criteria
1. Baseline commit `aa36108b` tagged, mirrored, and frozen.
2. Demo database seeded with all required fixtures via `python manage.py demo_data --reset`.
3. REST API endpoint confirmed active (`HELPDESK_API_ENABLED = True`).
4. Test environment prerequisites (Python, pytest, dependencies) verified.

---

## 8. Exit Criteria
1. **Unit Test Coverage:** 100% statement and branch coverage on critical ticket business logic and serializers.
2. **Requirements Traceability:** All 8 functional requirements (FR-01 to FR-08) verified with at least one automated test at the API or E2E level.
3. **Performance SLA:** p95 response time for ticket status update <= 500ms under 5 concurrent users measured via k6.
4. **Defect Threshold:** Zero Critical defects open in the team GitHub Issues tracker.

---

## 9. Suspension and Resumption Criteria
- **Suspension Criteria:**
  - Local Django development server fails to start or continuously crashes.
  - The SQLite database file becomes locked, corrupt, or inaccessible.
  - API endpoints consistently return unexpected HTTP 500 errors across all requests.
- **Resumption Criteria:**
  - Environment restored and database cleanly re-seeded via `uv run manage.py demo_data --reset` (or `python manage.py demo_data --reset`).
  - Health check verification (`GET /api/tickets/` with staff credentials) successfully returns HTTP 200.

---

## 10. Risks
Detailed product and project risks, their likelihood, impact, and mitigation strategies are documented in the [Risk Register](file:///d:/SQE_PROJECT/se3002-helpdesk/docs/risk_register.md).
