# Test Completion Report

**Project:** SE3002 Software Quality Engineering — django-helpdesk  
**Baseline commit:** `aa36108b`  
**Report date:** 2026-11-20  
**Author:** Member 2 (Test Management Lead)  
**Version:** 1.0  

---

## 1. Executive Summary

This Test Completion Report formalizes the test execution and quality assessment for the `django-helpdesk` Ticket Management module (covering Ticket Submission WF1 and Ticket Triage & Resolution WF2) at baseline commit `aa36108b`. The automated API and integration test suite achieved a 100% pass rate (30/30 tests passed), verifying boundary value enforcement, initial-state locks, transaction rollback atomicity, and customer isolation. 

Two High-severity functional defects were uncovered and cataloged: **DEF-01** (REST API state machine bypass) and **DEF-02** (missing FollowUp audit trail on API status change); both defects have completed Root Cause Analyses (5-Whys, Ishikawa diagrams), Corrective & Preventive Action (CAPA) plans, and Pareto classification documented in `docs/defect_log.md`. 

Requirements traceability currently stands at 87.5% full coverage (7 of 8 Functional Requirements fully automated; FR-05 partially covered due to an upstream API limitation). Exit criteria evaluation results in 1 MET, 1 NOT MET, and 2 PENDING (pending Member 1 unit coverage/SonarQube delivery and Member 3 k6 performance execution). Consequently, the overall release decision is **HOLD**, with an aggregate residual risk level of **LOW (68 / 250)** once documented mitigations and CAPA controls are considered.

---

## 2. Scope — Tested vs Not Tested

### 2.1 In Scope (Tested)

| Area | Test Level | Test Count | Status | Notes |
| :--- | :--- | :---: | :---: | :--- |
| **API Functional (WF1 + WF2)** | API / Integration | 29 | **PASS** | Ticket creation constraints, priority/title BVA, customer isolation, duplicate integrity, and cross-workflow execution. |
| **Failure & Recovery (Atomicity)** | Integration / Fault Injection | 1 | **PASS** | Simulates mid-write SQLite failure during status PATCH; verifies zero state corruption, status retention, and clean retry. |
| **Data Generation (EP + 3-Point BVA)** | Unit (Data Generator) | 11 tests parameterized | **PASS** | Spec-driven generator (`tests/team/datagen/generate_test_data.py`) consumed dynamically by `test_ticket_api.py`. |
| **Defect Documentation Tests** | API / Integration | 2 | **PASS** | Automated tests document existing upstream defects DEF-01 (Issue #1) and DEF-02 (Issue #2) as expected regression anchors. |
| **Total Automated Tests** | | **30** | **PASS** | **100% pass rate across entire suite against live server.** |
| Playwright UC-03 (Customer Isolation & History) | Browser E2E (Chromium) | 5 | PASS |
| Playwright UC-04 (Staff Triage & Queue RBAC) | Browser E2E (Chromium) | 4 | PASS |

### 2.2 Out of Scope (Not Tested — Justified)

| Area | Reason for Exclusion | Owner | Expected Delivery |
| :--- | :--- | :---: | :---: |
| **White-Box Unit Tests (100% stmt/branch)** | Work package owned by Member 1; test suite and coverage reporting in progress. | Member 1 | Week 2 |
| **SonarQube Static Analysis** | Work package owned by Member 1; quality profile and scanner setup in progress. | Member 1 | Week 2 |
| **Mutation Testing (`mutmut`)** | Work package owned by Member 1; mutation configuration targeting models and serializers in progress. | Member 1 | Week 2 |
| **Playwright UC-01 & UC-02 (Member 1 Use Cases)** | Browser automation scripts pending shared Playwright infrastructure and test scaffolding from Member 3. | Member 1 (depends on M3) | Week 2–3 |
| **Usability & Accessibility (Lighthouse + axe-core)** | Work package owned by Member 3; baseline scans in progress. | Member 3 | Week 2–3 |
| **Security (OWASP ZAP, RBAC Matrix, `pip-audit`)** | Work package owned by Member 3; dependency audits and DAST scans in progress. | Member 3 | Week 2–3 |
| **Performance Testing (k6 at 1 VU and 5 VUs)** | Work package owned by Member 3; baseline performance scripts in progress. | Member 3 | Week 3 |
| **FR-05 Queue-Scoped Staff RBAC** | Upstream architectural limitation TB-04; REST API lacks queue permission checks for staff. | Member 2 | Documented; no automated API test |

---

## 3. Plan Deviations

### 3.1 Deviations from `docs/test_plan.md`

| Planned Item | Actual Execution | Impact | Mitigation Strategy |
| :--- | :--- | :---: | :--- |
| **All 8 FRs verified by automated tests** | 7/8 FULL coverage + FR-05 PARTIAL (documented upstream limitation TB-04). | **LOW** | Documented in `docs/test_basis.md` and traced in `docs/rtm.md`; Web UI E2E test to verify queue isolation in staff portal. |
| **100% statement and branch coverage** | Measurement pending Member 1 delivery of white-box unit test suite. | **MEDIUM** | Blocks Exit Criterion #1; Member 1 delivery scheduled for Week 2. |
| **Playwright E2E coverage across all flows** | UC-03/UC-04 authored and passing (9 tests); UC-01/UC-02 (Member 1's UCs) still pending | **LOW** | UC-01/UC-02 will be authored by M1 against the same scaffold |
| **Performance SLA (p95 $\le$ 500ms @ 5 VUs)** | Not yet measured; k6 test harness not yet executed against baseline. | **MEDIUM** | Blocks Exit Criterion #3; Member 3 performance testing scheduled for Week 3. |
| **Zero Critical defects open** | Zero Critical defects open ✅; two High defects open (DEF-01, DEF-02). | **LOW** | Both defects accepted with formal CAPA plans and residual risk accepted; documented as known defects. |

### 3.2 Scope Changes
No functional requirements have been added or removed from the project baseline. FR-05 is retained in the Requirements Traceability Matrix as **PARTIAL** due to upstream code behavior rather than a scope reduction.

---

## 4. Defects — Summary

### 4.1 Defect Counts by Severity

| Severity | Open | Closed | Total |
| :--- | :---: | :---: | :---: |
| **Critical** | 0 | 0 | 0 |
| **High** | 2 | 0 | 2 |
| **Medium** | 0 | 0 | 0 |
| **Low** | 0 | 0 | 0 |
| **Total** | **2** | **0** | **2** |

### 4.2 Defect List (Summary; Full Details in `docs/defect_log.md`)

| ID | Title | Severity | Status | Linked Risk | Linked Automated Test |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **DEF-01** | API allows invalid status transitions (bypasses `TICKET_STATUS_CHOICES_FLOW`) | High | Open | PR-01 | `tests/team/api/test_ticket_api.py::test_defect_api_bypasses_state_machine` |
| **DEF-02** | API status change does not create `FollowUp` audit record | High | Open | PR-03 | `tests/team/api/test_ticket_api.py::test_defect_api_status_change_no_followup` |

### 4.3 Defect Density (GQM Framework)
* **Metric Formula:** $\text{Defect Density} = \frac{\text{Total Defects Found}}{\text{Total Executed Tests}} = \frac{2}{30} = 0.067$ (or $\frac{2}{27} = 0.074$ at Week 1 baseline).
* **Metric Value:** **0.067** (or **0.074** by requirement-level metric $\frac{\text{Defects}}{\text{Requirements} \times \text{Test Level}} = \frac{2}{8 \times 3} = 0.083$).
* **Project Target:** $< 0.15$.
* **Status:** **MET** ✅ (defect density is well within the acceptable quality threshold).

---

## 5. Residual Risk Assessment (All 10 Risks)

Residual risk scores are calculated based on mitigations delivered through automated tests, formal root-cause analyses, and architectural CAPA controls:

| Risk ID | Risk Description | Orig Score | Mitigations Delivered | Residual L (1–5) | Residual I (1–5) | Residual Score | Verdict |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **PR-01** | API bypasses state machine (`CLOSED -> OPEN` permitted) | 20 | Defect logged (DEF-01), 5-Whys RCA, CAPA defined, automated test anchors current behavior. | 2 | 4 | **8** | **ACCEPTED** |
| **PR-02** | Customer cannot create ticket via REST API (403) | 12 | Automated API test validates 403; behavior documented as upstream limitation; customer UI flow planned for E2E. UC-03 Playwright test verifies customer ticket isolation end-to-end. | 1 | 3 | **3** | **ACCEPTED** |
| **PR-03** | Missing `FollowUp` audit trail on API status change | 15 | Defect logged (DEF-02), 5-Whys RCA, CAPA defined, automated test anchors delta=0. | 2 | 3 | **6** | **ACCEPTED** |
| **PR-04** | Priority boundary accepts invalid values (< 1 or > 5) | 8 | Automated 3-point BVA tests on [0, 1, 2, 4, 5, 6]; strict 400 rejection verified. | 1 | 3 | **3** | **ACCEPTED** |
| **PR-05** | Title length validation bypass (empty or > 200 chars) | 6 | Automated BVA tests on [0, 1, 200, 201] characters; strict 400 rejection verified. | 1 | 2 | **2** | **ACCEPTED** |
| **PR-06** | Customer can access other users' tickets or queues via API | 15 | Strict RBAC tests on `/api/tickets/` (403) and ticket isolation on `/api/user_tickets/` verified. UC-03 Exc1 asserts 403/redirect on cross-customer ticket access. | 1 | 4 | **4** | **ACCEPTED** |
| **PR-07** | Mutation testing reveals weak or false-positive assertions | 12 | Mutation testing pipeline (`mutmut`) pending Member 1 delivery; scheduled Week 2. | 4 | 3 | **12** | **MONITOR** |
| **PR-08** | SonarQube code quality and coverage fall below gate | 9 | Quality gate and scanner configuration pending Member 1 delivery; scheduled Week 2. | 3 | 3 | **9** | **ACCEPTED** |
| **PJ-01** | Team member becomes unavailable during project viva | 8 | Cross-training, comprehensive documentation, co-authored test plans, and shared repository assets. | 2 | 3 | **6** | **ACCEPTED** |
| **PJ-02** | CI pipeline fails on main branch immediately prior to submission | 15 | 100% test pass rate locally (30/30); pre-push checks; GitHub Actions CI workflow pending Member 1. | 3 | 4 | **12** | **MONITOR** |

* **Aggregate Residual Risk Score:** $\sum \text{Residual Scores} = 8 + 3 + 6 + 3 + 2 + 4 + 12 + 9 + 6 + 12 = \mathbf{65}$ (out of a maximum possible 250).
* **Overall Residual Risk Verdict:** **LOW** ($\le 100$ = Low, 101–200 = Medium, $> 200$ = High).

---

## 6. Release / Hold Recommendation

### 6.1 Recommendation
**HOLD — Do not release.**  
*Justification:* Two exit criteria remain PENDING (M1 coverage and M3 performance SLA), one exit criterion is NOT MET (FR-05 partial coverage), and UC-01/UC-02 (Member 1's use cases) are still pending. Recommendation upgrades to RELEASE WITH MONITORING when section 6.3 conditions are met.

*Decision Logic Applied:*
* **HOLD** if: Zero Critical defects open, but fewer than 3 exit criteria are MET.
* **Current Evaluation:** 1 of 4 criteria MET (#4), 1 NOT MET (#2), 2 PENDING (#1, #3).
* **Final Verdict:** **HOLD**.

### 6.2 Exit Criteria — Target vs Actual (Verbatim from `docs/test_plan.md#L81-L84`)

| # | Criterion (Verbatim from `test_plan.md` Lines 81–84) | Target | Actual | Status |
| :---: | :--- | :---: | :--- | :---: |
| **1** | *"Unit Test Coverage: 100% statement and branch coverage on critical ticket business logic and serializers."* | 100% stmt/branch | Not yet measured (Member 1 unit test suite and SonarQube runner in progress) | **PENDING** |
| **2** | *"Requirements Traceability: All 8 functional requirements (FR-01 to FR-08) verified with at least one automated test at the API or E2E level."* | 8 / 8 FRs verified | 7 FULL + 1 PARTIAL (FR-05 lacks automated queue-scoped staff RBAC test) | **NOT MET** |
| **3** | *"Performance SLA: p95 response time for ticket status update <= 500ms under 5 concurrent users measured via k6."* | p95 $\le$ 500ms @ 5 VUs | Not yet measured (Member 3 k6 test harness in progress) | **PENDING** |
| **4** | *"Defect Threshold: Zero Critical defects open in the team GitHub Issues tracker."* | 0 Critical open | 0 Critical open (2 High open with accepted CAPA plans) | **MET** ✅ |

**Summary:** **1 MET**, **1 NOT MET**, **2 PENDING**.

### 6.3 Release Conditions (Prerequisites for Upgrading to RELEASE)
To transition from **HOLD** to **RELEASE WITH MONITORING** (or full **RELEASE**), the team must satisfy the following technical prerequisites:
1. **Member 1:** Deliver white-box unit test suite achieving $\ge 90\%$ statement/branch coverage with SonarQube verification report $\longrightarrow$ flips Criterion #1 to **MET**.
2. **Member 2:** Add queue-scoped staff RBAC integration test for FR-05 (or formalize instructor waiver for upstream limitation TB-04) $\longrightarrow$ flips Criterion #2 to **MET**.
3. **Member 3:** Execute k6 load test script at 5 concurrent VUs demonstrating p95 latency $\le 500$ms on ticket updates $\longrightarrow$ flips Criterion #3 to **MET**.
4. [DONE] M2: author Playwright UC-03/UC-04 — completed; 9 tests passing, full regression 24/24, zero DB leaks.
5. Re-evaluate this report; upon achieving $\ge 3$ MET criteria with zero Critical defects, the release decision will upgrade to **RELEASE WITH MONITORING** (with DEF-01 and DEF-02 monitored under CAPA).

---

## 7. GQM Metrics — Final Dashboard

| Metric | Goal / Question | Target | Current Value | Status | Trend vs Week 1 |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Defect Density** | How defect-dense is the API module? | $< 0.15$ | **0.067** (2 / 30) | **MET** ✅ | Improved (0.074 $\to$ 0.067) |
| **Requirements Coverage** | Are all functional requirements verified? | 100% (8/8) | **87.5%** (7 FULL, 1 PARTIAL) | **NOT MET** | Stable (87.5%) |
| **Defect Reopen Rate** | Are defect resolutions stable? | $< 5\%$ | **0.0%** (0 / 2) | **MET** ✅ | Stable (0.0%) |
| **Test Pass Rate** | Are executed tests passing cleanly? | $\ge 95\%$ | **100%** (30 / 30) | **MET** ✅ | Stable (100%) |
| **Schedule Variance** | Is test engineering execution on schedule? | $\le 10\%$ | **Pending** (Actuals in `docs/estimation.md` TBD) | **PENDING** | To be calculated at project close |

---

## 8. Evidence Index

| Evidence Artifact | Repository File Path | Description |
| :--- | :--- | :--- |
| **API Test Suite** | [`tests/team/api/test_ticket_api.py`](file:///d:/SQE_PROJECT/se3002-helpdesk/tests/team/api/test_ticket_api.py) | 29 functional tests covering boundaries, state locks, RBAC, and cross-workflow execution. |
| **Failure Recovery Test** | [`tests/team/api/test_failure_recovery.py`](file:///d:/SQE_PROJECT/se3002-helpdesk/tests/team/api/test_failure_recovery.py) | Controlled mid-write database failure verifying transaction rollback and recovery atomicity. |
| **Generated Test Data** | [`tests/team/datagen/generated_data.json`](file:///d:/SQE_PROJECT/se3002-helpdesk/tests/team/datagen/generated_data.json) | Equivalence Partitions and 3-point Boundary Values generated from OpenAPI schema. |
| **Test Data Generator** | [`tests/team/datagen/generate_test_data.py`](file:///d:/SQE_PROJECT/se3002-helpdesk/tests/team/datagen/generate_test_data.py) | Dynamic schema parser deriving boundary values for priority, title, and status. |
| **OpenAPI 3.0 Contract** | [`tests/team/openapi.yaml`](file:///d:/SQE_PROJECT/se3002-helpdesk/tests/team/openapi.yaml) | OpenAPI 3.0.3 specification defining endpoint schemas, parameters, and authentication. |
| **Test Plan** | [`docs/test_plan.md`](file:///d:/SQE_PROJECT/se3002-helpdesk/docs/test_plan.md) | IEEE 829 test plan establishing scope, environment, risk strategy, and exit criteria. |
| **Risk Register** | [`docs/risk_register.md`](file:///d:/SQE_PROJECT/se3002-helpdesk/docs/risk_register.md) | $5 \times 5$ risk matrix evaluating 8 product and 2 project risks with mitigation techniques. |
| **Defect Log & RCA** | [`docs/defect_log.md`](file:///d:/SQE_PROJECT/se3002-helpdesk/docs/defect_log.md) | Log of DEF-01 and DEF-02 with 5-Whys, ASCII Ishikawa fishbone diagrams, CAPA, and Pareto analysis. |
| **Requirements Traceability** | [`docs/rtm.md`](file:///d:/SQE_PROJECT/se3002-helpdesk/docs/rtm.md) | Bidirectional mapping of FR-01 through FR-08 to automated test functions. |
| **Effort Estimation** | [`docs/estimation.md`](file:///d:/SQE_PROJECT/se3002-helpdesk/docs/estimation.md) | Three-point PERT effort estimation across 8 test engineering work packages. |
| **Weekly Progress Report** | [`docs/weekly_report_week1.md`](file:///d:/SQE_PROJECT/se3002-helpdesk/docs/weekly_report_week1.md) | Week 1 GQM metric tracking, task completion status, and control actions. |
| **Setup & Baseline Guide** | [`BASELINE_AND_SETUP.md`](file:///d:/SQE_PROJECT/se3002-helpdesk/BASELINE_AND_SETUP.md) | Reproducible environment configuration, migration steps, and seed reset instructions. |
| Playwright UC-03 suite | tests/team/e2e/tests/uc03_customer_isolation.spec.ts | 5 tests passing (FR-04) |
| Playwright UC-04 suite | tests/team/e2e/tests/uc04_staff_dashboard_rbac.spec.ts | 4 tests passing (FR-05, FR-08) |
| Playwright auth scaffold | tests/team/e2e/tests/auth.setup.ts | 3 roles: sam, alice, bruno |

---

## 9. Sign-off

| Role | Team Member | Primary Responsibility | Sign-off Status |
| :--- | :---: | :--- | :---: |
| **Test Management Lead** | Member 2 | API testing, data generation, test management | **Signed (Review Complete)** |
| **Code Quality Lead** | Member 1 | Static analysis, white-box unit tests, mutation testing, CI | *Pending Delivery* |
| **E2E / Security / Performance Lead** | Member 3 | Playwright E2E, accessibility, DAST security, k6 performance | *Pending Delivery* |

* **Final Test Recommendation:** **HOLD** (Per Section 6.1)  
* **Target Re-evaluation Date:** End of Week 2 (following Member 1 unit coverage and Member 3 scaffold integration).

