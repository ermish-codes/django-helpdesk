# SE3002 Final Report — django-helpdesk Automated Testing

**Team:** `[Member 1 Name — Roll No]`, `[Member 2 Name — Roll No]`, `[Member 3 Name — Roll No]`  
**Section:** `[Section A / B / C]`  
**Repository:** https://github.com/ermish-codes/django-helpdesk  
**Branch / Verified Commit:** `main` (`59848550`)  
**Baseline Commit:** `aa36108baf4c1f8fa2678176d72ef4b34b86d08a`  
**Upstream:** https://github.com/django-helpdesk/django-helpdesk  
**License:** BSD 3-Clause  
**Submission Date:** `[YYYY-MM-DD]`

---

## 1. Executive Summary

This report consolidates the end-to-end Software Quality Engineering (SE3002) verification suite for **django-helpdesk** across two core ticket management workflows:

- **Workflow 1 (WF1):** Ticket Submission (public/authenticated creation, field validation, initial state lock).
- **Workflow 2 (WF2):** Ticket Triage & Resolution (staff-only queue triage, status transitions, FollowUp audit persistence).

Starting from baseline commit `aa36108b`, our 3-member team integrated:

- Static code analysis & cyclomatic complexity reconciliation (SonarQube 9.9.8 LTS)
- White-box unit testing with MCC/MC/DC verification (`tests/team/unit/`)
- Custom domain AST mutation testing (`tests/team/mutation/`)
- OpenAPI 3.0 schema-driven EP/BVA test data generation (`tests/team/datagen/`)
- REST API & SQLite failure-recovery integration tests (`tests/team/api/`)
- Cross-browser Playwright E2E automation (`UC-01`–`UC-06`), `axe-core`, Lighthouse, Nikto, `pip-audit`, and k6 load testing (`tests/team/e2e/`)
- Zero-bypass 6-job GitHub Actions CI quality gate (`.github/workflows/ci-quality-gate.yml`)

### Consolidated Verification Results

- **86 White-Box Unit Tests:** 100% pass; `user.py` achieves **100% statement**, **97.1% branch**, and **99.03% combined** coverage; 16-row MCC + MC/DC pairs automated.
- **30 REST API & Recovery Tests:** 29 functional/BVA/defect tests + 1 mid-write SQLite exclusive-lock recovery test pass cleanly.
- **Playwright E2E Suites:** 10 Python scenarios (`UC-01`, `UC-02`) + 28 TypeScript items (`UC-03`–`UC-06`, `axe-core`, Lighthouse, replica, auth setup) pass cleanly.
- **14 Custom AST Mutants (`--custom-only`):** `13 KILLED`, `1 TIMEOUT` (`CUSTOM-PERM-03`), `0 SURVIVED` (**92.86% custom kill rate**).
- **CI Quality Gate:** Blocked PR `#14` (RED) and Fix PR `#15` (GREEN 6/6) remain **OPEN** on GitHub for live viva inspection.
- **Exit Criteria & Release Decision:** **3/4 exit criteria MET** (Unit Coverage, Performance SLA `p95=29.94ms`, Zero Critical Defects); Criterion #2 (`FR-05` live queue RBAC) is `PARTIAL` due to `TB-04`. Verdict in [`docs/test_completion_report.md`](docs/test_completion_report.md): **RELEASE WITH MONITORING**.

### Team Area Split

| Member | Area Ownership | Primary Repository Artifacts |
| :--- | :--- | :--- |
| **Member 1** | Static Analysis, CFG/$V(G)$, White-Box Unit (`BR-01`–`04`), MCC/MC/DC, Mutation, CI Gate, `UC-01`–`02` | `docs/phase2_static_cfg.md`–`phase6_ci_quality_gate.md`, `tests/team/unit/`, `tests/team/mutation/`, `test_uc01*.py`, `test_uc02*.py` |
| **Member 2** | OpenAPI Spec, EP/BVA Datagen, REST API & Recovery Suite, `UC-03`–`04`, Test Management & RCA | `tests/team/openapi.yaml`, `tests/team/datagen/`, `tests/team/api/`, `uc03*.ts`, `uc04*.ts`, `docs/test_plan.md`, `defect_log.md`, `rtm.md`, `test_completion_report.md` |
| **Member 3** | E2E `UC-05`–`06`, Accessibility (`axe-core`, Lighthouse, Replica, Keyboard), Security, k6 Load | `tests/team/e2e/MEMBER3_SUMMARY.md`, `rbac.spec.ts`, `keyboard.spec.ts`, `accessibility*.ts`, `lighthouse.spec.ts`, `performance-test.js` |

---

## 2. System Under Test & Scope (Component 1 — 5 marks)

### 2.1 Upstream Provenance, Setup & Reset Reproducibility

- **Upstream Repository:** `https://github.com/django-helpdesk/django-helpdesk` (`BSD-3-Clause` license via `LICENSE`)
- **Team Repository:** `https://github.com/ermish-codes/django-helpdesk`
- **Frozen Baseline Commit:** `aa36108baf4c1f8fa2678176d72ef4b34b86d08a`
- **Environment & Clean Reset ([`BASELINE_AND_SETUP.md`](BASELINE_AND_SETUP.md)):**
  - Create Python `>=3.11` virtual environment (`python -m venv venv`) and install editable + test extras (`pip install -e ".[test]"`).
  - Run `python manage.py migrate` and reset demo fixtures deterministically via `python manage.py demo_data --reset`.
  - Launch local server on port `8000` via `python manage.py runserver`.

### 2.2 Workflows in Scope & Shared Record (`Ticket`)

| Workflow | Starting Condition | User Action | Expected Outcome |
| :--- | :--- | :--- | :--- |
| **WF1: Ticket Submission** | Logged-in user or public `/tickets/submit/` with active queues. | Submit `queue`, `title` (`1..200`), `priority` (`1..5`), email. | `Ticket` saved forced to `status=1 (OPEN)`, `on_hold=False`; initial `FollowUp` created. |
| **WF2: Triage & Resolution** | Existing `OPEN`/`REOPENED` `Ticket` accessed by authorized staff. | Update fields or transition `OPEN->RESOLVED->CLOSED` (or `->REOPENED`). | Valid transitions update `Ticket.status` + persist `FollowUp`; unauthorized writes blocked. |

### 2.3 Functional Requirements (`FR-01`–`FR-08`) & Business Rules (`BR-01`–`BR-04`)

Detailed mappings live in [`docs/rtm.md`](docs/rtm.md) and [`docs/test_basis.md`](docs/test_basis.md) (`TB-01`–`TB-04`):

| ID | Rule / Requirement Summary | Type / Layer | Reference Module |
| :--- | :--- | :---: | :--- |
| **FR-01** | Priority bounded `[1, 5]`; `<= 0` or `>= 6` rejected (HTTP `400`). | FR (Unit/API/BVA) | `models.py`, `forms.py` |
| **FR-02** | Initial state lock forces `status = OPEN (1)` on creation. | FR (Unit/API/E2E) | `forms.py`, `serializers.py` |
| **FR-03** | Title non-empty (`>= 1`) and `<= 200` chars (truncated on save). | FR (Unit/API/BVA) | `models.py:save`, `forms.py` |
| **FR-04** | Customer (`is_staff=False`) isolation: view own tickets only. | FR (Unit/API/E2E) | `user.py:accessible_tickets_q` |
| **FR-05** | Multi-condition staff & per-queue RBAC permission guard. | FR (Unit / E2E partial) | `user.py:has_full_access`, `can_access_queue` |
| **FR-06** | State machine adheres to `TICKET_STATUS_CHOICES_FLOW`. | FR (Unit/API `DEF-01`/E2E) | `update_ticket.py`, `serializers.py` |
| **FR-07** | Status mutation creates persisted `FollowUp` audit record. | FR (Unit/API `DEF-02`/E2E) | `update_ticket.py`, `models.py` |
| **FR-08** | Non-staff `POST /api/tickets/` returns HTTP `403`. | FR (API/Unit/E2E) | `views/api.py` (`IsAdminUser`) |
| **BR-01** | **Boundary:** Priority `[1..5]`; title `[:197]+"..."` at `models.py:647-648`. | Business Rule | `models.py`, `forms.py` |
| **BR-02** | **Initial State & Isolation:** Forced `OPEN`, dropped flags, empty anon `Q`. | Business Rule | `forms.py`, `user.py:76-82` |
| **BR-03** | **Boolean Decision:** 4-variable authorization predicate in `has_full_access`. | Business Rule | `user.py:96-108`, `110-124` |
| **BR-04** | **State-Change & Audit:** Allowed status transitions & `FollowUp` save. | Business Rule | `update_ticket.py:152-180` |

### 2.4 User Roles & Seed Personas

- **Customer (`sam`, `is_staff=False`):**
  - Permitted: web ticket submission (`/tickets/submit/`), read-only `GET /api/user_tickets/`, viewing own tickets.
  - Denied: `POST /api/tickets/` (`403`), staff dashboard `/tickets/` (redirected), other users' tickets.
- **Staff (`alice`, `is_staff=True`):**
  - Permitted: full ticket API (`GET`/`POST`/`PATCH`), staff dashboard `/tickets/`, status transitions & FollowUp logging.
  - Note: limited-queue staff `bruno` (`is_staff=True`) is also seeded in `tests/team/e2e/tests/auth.setup.ts`.

---

## 3. Test Plan, Estimation & Traceability (Components 3, 4 — 12 marks)

### 3.1 IEEE 829 Test Plan (`docs/test_plan.md`)

[`docs/test_plan.md`](docs/test_plan.md) covers all 9 IEEE 829 sections:

- **Scope & Strategy:** WF1/WF2 on baseline `aa36108b`; High risk verified by API + Unit + Fault Injection, Medium by Playwright + Mutation, Low by targeted UI checks.
- **Roles & Environment:** Split across M1/M2/M3 on `http://localhost:8000`, SQLite `demodesk/db.sqlite3`, HTTP Basic Auth.
- **Test Data & Schedule:** OpenAPI-generated datasets + seeded personas across a 5-week schedule.
- **Entry, Exit & Suspension/Resumption:** Explicit preconditions (`demo_data --reset`), 4 measurable exit targets, and SQLite/500 halt/resume protocol.

### 3.2 Three-Point PERT Effort Estimation (`docs/estimation.md`)

Tracks `WP-01`–`WP-10` via $E = (O + 4M + P)/6$ and $\sigma = (P - O)/6$ in [`docs/estimation.md`](docs/estimation.md):

- **Team Total (`WP-01`–`10`):** $O = 38.0\text{h}$, $M = 62.0\text{h}$, $P = 102.0\text{h}$, Expected $E = \mathbf{64.67\text{h}}$, Actual = $\mathbf{63.5\text{h}}$ (**$-1.8\%$ variance**).
- **Member 1 (`WP-01`–`06`):** Expected $36.50\text{h}$ vs Actual $36.0\text{h}$ (`-1.37%` variance).
- **Member 2 (`WP-07`–`08`):** Expected $16.83\text{h}$ vs Actual $16.0\text{h}$ (`-4.8%` / `-5.0%` variance).
- **Shared (`WP-09`–`10`):** Expected $11.34\text{h}$ vs Actual $11.0\text{h}$ (`-2.8%` / `-3.3%` variance).

### 3.3 Risk Register & Exit Criteria Linkage (`docs/risk_register.md`)

[`docs/risk_register.md`](docs/risk_register.md) tracks **12 Product risks (`PR-01`–`PR-12`) + 2 Project risks (`PJ-01`–`PJ-02`)** scored on $5 \times 5$ ($L \times I$) with mapped mitigation techniques:

- **Pre-Mitigation Risk Score:** `180 / 350` (Average `12.86` — Medium).
- **Post-Mitigation Residual Score:** `53 / 350` (Average `3.79` — **LOW**, **70.56% risk reduction**).

| Exit Criterion (`docs/test_plan.md:81-84`) | Linked Top Risks | Actual Outcome | Verdict |
| :--- | :--- | :--- | :---: |
| 1. `100%` stmt/branch on critical logic & serializers | `PR-09`, `PR-10` | `100%` runtime target logic (`99.03%` `user.py`, `0%` unit `serializers.py`) | **MET** |
| 2. `8/8` FRs verified at API or E2E level | `PR-06`, `PR-02` | `7` Full + `1` Partial (`FR-05`, `TB-04`) | **NOT MET** |
| 3. `p95 <= 500ms` @ 5 VUs via k6 | `PR-12` | `29.94ms` p95, `0.00%` fail | **MET** |
| 4. Zero Critical defects open in GitHub Issues | `PR-01`, `PR-03` | `0` Critical (`2` High CAPA, `1` Med PR `#15`) | **MET** |

### 3.4 Requirements Traceability Matrix (`docs/rtm.md`)

[`docs/rtm.md`](docs/rtm.md) provides bidirectional links across `FR-01`–`FR-08` and `BR-01`–`BR-04` to unit, mutation, API, and E2E cases: `FR-01`–`04` and `FR-06`–`08` are `100% Covered`, while `FR-05` is **`PARTIAL (upstream limitation TB-04)`**.

---

## 4. Static Analysis & Metrics (Component 2 — 5 marks)

### 4.1 SonarQube 9.9.8 LTS Metrics (`docs/phase2_static_cfg.md`)

Baseline and coverage-imported metrics from [`docs/phase2_static_cfg.md`](docs/phase2_static_cfg.md) and [`docs/phase3_unit_mcc_mcdc.md`](docs/phase3_unit_mcc_mcdc.md):

| SonarQube Metric | Value / Rating | Interpretation |
| :--- | :---: | :--- |
| **Quality Gate** | **Passed** | Zero newly introduced blocker or critical static violations. |
| **Cyclomatic Complexity** | **988** total (`38` in `user.py`) | Branch concentration localized in authorization and ticket status updaters. |
| **Cognitive Complexity** | **972** total (`5` in `has_full_access`) | Quantifies nesting and short-circuit boolean comprehension load. |
| **Duplications** | **0.0%** (`0` blocks) **[A]** | Zero duplicate code blocks exceeding Sonar's 10-statement limit. |
| **Code Smells** | **133** **[A]** | Minor formatting/length/method-complexity items from upstream Django code. |
| **Technical Debt** | **1 day 1 hour** **[A]** | `< 1.0%` remediation ratio across `3,969` baseline NCLOC. |
| **Bugs** | **0** **[A]** | Zero static unreachable-code or syntax faults detected. |
| **Vulnerabilities / Hotspots** | **0 / 0** **[A]** | No SQL injection, command injection, or insecure crypto findings flagged. |
| **Coverage (Before $\to$ After)** | **0.0% $\to$ 31.4%** overall; **99%+ `user.py`** | Importing unit `coverage.xml` raised covered lines by `+1,782`. |

### 4.2 CFG & Hand Cyclomatic Complexity Verification

- **Primary Function — `HelpdeskUser.has_full_access` (`src/helpdesk/user.py:96-108`):**
  - Graph totals: $N = 13$ nodes, $E = 18$ edges, $P = 1$ component.
  - Euler: $V(G) = E - N + 2P = 18 - 13 + 2(1) = \mathbf{7}$.
  - Predicates: $P_d + 1 = 6 + 1 = \mathbf{7}$ (`is_superuser`, `PER_QUEUE_STAFF_PERMISSION`, `is_staff`, `callable(allow_non_staff)`, plus 2 short-circuit `and` operands).
  - Regions: $6\text{ enclosed} + 1\text{ external} = \mathbf{7}$.
  - **SonarQube Comparison:** AST McCabe (`1 + 4 if + 2 and = 7`, Cognitive `5`) matches hand calculation identically; 7 basis paths derived and verified.
- **Secondary Function — `get_and_set_ticket_status` (`src/helpdesk/update_ticket.py:152-179`):**
  - $N = 11$, $E = 14 \implies V(G) = 14 - 11 + 2 = \mathbf{5}$, matching SonarQube McCabe **`5`** (Cognitive `6`).

---

## 5. White-Box Unit Testing (Component 5 — 16 marks)

### 5.1 Suite Organization (`tests/team/unit/`)

All **86 collected pytest items** pass cleanly on `main`:

- [`test_br01_boundaries.py`](tests/team/unit/test_br01_boundaries.py) (**27 tests**): Priority `1..5` BVA/EP, title `1..200` validation & `Ticket.save()` truncation.
- [`test_br02_initial_state_isolation.py`](tests/team/unit/test_br02_initial_state_isolation.py) (**7 tests**): Forced `OPEN` status on save, anonymous `Q(pk__in=[])`, customer isolation.
- [`test_br03_boolean_permissions.py`](tests/team/unit/test_br03_boolean_permissions.py) (**30 tests**): 16-row MCC truth table, 4 minimal MC/DC pairs, `has_full_access`, `can_access_queue`.
- [`test_br04_state_transitions.py`](tests/team/unit/test_br04_state_transitions.py) (**22 tests**): Allowed/disallowed `TICKET_STATUS_CHOICES_FLOW` transitions & `FollowUp` creation.

### 5.2 Coverage, MCC/MC/DC & Custom Operators

- **`src/helpdesk/user.py` Coverage:** **100.0% statement (`69/69`)**, **97.1% branch (`33/34`)**, **99.03% combined** — only import-time guard `line 6->10` (`HELPDESK_KB_ENABLED`) is unexecuted (justified in [`docs/phase3_unit_mcc_mcdc.md`](docs/phase3_unit_mcc_mcdc.md#L127-L134)).
- **Target Logic Coverage:** `100%` branch coverage on `get_and_set_ticket_status` (`16/16` stmts, `6/6` branches) and `Ticket.save()` title truncation (`2/2` stmts, `2/2` branches).
- **`src/helpdesk/serializers.py` Gap:** **0% unit coverage** — exercised by Member 2's 30 REST API integration tests rather than unit tests, and therefore absent from unit `coverage.xml`.
- **MCC & MC/DC:** Complete 16-row truth table (`MCC-01..16`) and independent MC/DC pairs (`A`, `B`, `C`, `D`) automated in `test_br03_boolean_permissions.py`.
- **Custom AST Mutators:** 14 operators in [`tests/team/mutation/custom_mutators.py`](tests/team/mutation/custom_mutators.py) (`ASTBoundaryLimitMutator` `CUSTOM-BND-01..04`; `ASTPermissionLifecycleMutator` `CUSTOM-PERM-01..06`, `CUSTOM-FLOW-01..04`).

---

## 6. API & Integration Testing (Component 6 — 10 marks)

### 6.1 Test Harness & Scope

[`tests/team/api/`](tests/team/api) contains **30 tests** (**29** in `test_ticket_api.py` + **1** in `test_failure_recovery.py`) using `requests` + Basic Auth (`HELPDESK_STAFF_PASS`/`HELPDESK_CUSTOMER_PASS`) against `localhost:8000`:

### 6.2 EP, 3-Point BVA & Rejections

- **`priority` (`1..5`):**
  - Consumes `generated_data.json` `[0, 1, 2, 4, 5, 6]` (`1,2,4,5` $\to$ `201`; `3` nominal; `0,6` $\to$ `400`).
- **`title` (`1..200`):**
  - Consumes `["", "A", 200 chars, 201 chars]` (`""` and `201` $\to$ `400`; `1, 200` $\to$ `201`; indices `2,3` and `ep` unused).
- **`queue` (`1..N`):**
  - Valid queue `1` (`201`) vs missing / `99999` / `0` (`400` with `"queue"` error).
- **`status` (`1..5`):**
  - `PATCH` valid `[1..5]` (`200`) vs invalid `99` / `0` (`400`); `POST` overrides (`status=4`, `on_hold=True`, `resolution`) dropped (`OPEN=1`, `on_hold=False`).

### 6.3 Read-Back, Idempotency & Anchored Defects

- **Read-Back After Success & Rejection:** `GET /api/tickets/{id}/` verifies persistence after create, modifier strip, duplicate create, cross-workflow transition, and defect anchors; pre/post `GET` list count verifies zero write on invalid queue (`priority`/`title`/`status` rejections omit post-rejection `GET`).
- **Idempotency & Cross-Workflow:** `test_duplicate_submission_preserves_integrity` asserts `id1 != id2` on repeated `POST`; `test_cross_workflow_submission_to_resolution_to_close` verifies `POST -> PATCH 3 -> PATCH 4 -> GET`.
- **Anchored Endpoint Weaknesses:** `test_defect_api_bypasses_state_machine` (**`DEF-01`**: `CLOSED -> OPEN` returns `200`) and `test_defect_api_status_change_no_followup` (**`DEF-02`**: `followup_set` delta `== 0`).

---

## 7. Automated Test Data Generation (Component 7 — 7 marks)

- **OpenAPI 3.0 Spec ([`tests/team/openapi.yaml`](tests/team/openapi.yaml)):** `563`-line OpenAPI `3.0.3` specification documenting **6 endpoints** (`GET/POST /api/tickets/`, `GET/PATCH/PUT/DELETE /api/tickets/{id}/`, `POST /api/users/`, `GET /api/user_tickets/`, `POST /api/followups/`) and `7` schemas (`priority` `1..5`, `title` `1..200`, `status` `[1..5]`, `queue >= 1`).
- **Schema-Driven Generator ([`tests/team/datagen/generate_test_data.py`](tests/team/datagen/generate_test_data.py)):** Dynamically loads `openapi.yaml` via `PyYAML`, generates 4 EP classes + BVA lists for `priority`, `title`, and `status` into [`generated_data.json`](tests/team/datagen/generated_data.json), and drives parametrized API tests (`10` boundary tests from JSON; reported as `11` in early summaries).
- **Live Constraint-Change Task Ready:**
  1. Modify 2 bounds in `tests/team/openapi.yaml` (e.g., `priority.minimum: 1 -> 2` and `title.maxLength: 200 -> 150`).
  2. Run `python tests/team/datagen/generate_test_data.py` to regenerate `generated_data.json`.
  3. Run `pytest tests/team/api/ -v` — newly shifted boundary expectations fail cleanly against unmodified backend rules.

---

## 8. Use Case Specification & Automation (Components 8, 9 — 9 marks)

All **6 use cases (`UC-01`–`UC-06`)** in [`tests/team/e2e/use_cases.md`](tests/team/e2e/use_cases.md) contain Preconditions, Main Flow, 2 Alternate Flows, 2 Exception Flows, and Postconditions:

| UC | Owner | Use Case Scope | Automation Script & Count | Assertion Integrity & Gaps |
| :--- | :---: | :--- | :--- | :--- |
| **UC-01** | M1 | Public/user submission | `test_uc01_ticket_submission.py` (`5` Py) | All `5` check UI URL + Django ORM `Ticket` |
| **UC-02** | M1 | Staff resolve/close/reopen | `test_uc02_resolve_close.py` (`5` Py) | `4/5` check UI + ORM `Ticket`/`FollowUp`; E2 checks `404` |
| **UC-03** | M2 | Customer isolation & notes | `uc03_customer_isolation.spec.ts` (`5` TS) | Main/Alt2/Exc1 UI + API read-back; Alt1/Exc2 UI-only |
| **UC-04** | M2 | Staff triage & queue RBAC | `uc04_staff_dashboard_rbac.spec.ts` (`4` TS) | Main/Alt1/Exc1 UI + API; Exc2 UI-only; **Alt2 unautomated** |
| **UC-05** | M3 | Role access isolation | `rbac.spec.ts` (`7` TS) | HTTP/URL/DOM assertions only; **Alt1, Alt2, Exc2 unautomated** |
| **UC-06** | M3 | Keyboard navigation | `keyboard.spec.ts` (`3` TS) | Tab/`<label>`/submit checks; **Alt1, Exc1 & `activeElement` unautomated** |

*(Total: **29 UC scenarios** [`10` M1 Py + `9` M2 TS + `10` M3 TS]; full TS suite = **28 items** adding accessibility, lighthouse, replica, and auth setups.)*

---

## 9. Mutation Analysis & CI Quality Gate (Component 10 — 8 marks)

### 9.1 Mutation Engine & Score Reconciliation (`docs/phase4_mutation_analysis.md`)

- **Persisted Snapshot ([`mutation_results.json`](tests/team/mutation/mutation_results.json)):** `14` custom mutants under `--custom-only` (`StandardASTMutator` supported via `run_all()`, not in snapshot): **`13 KILLED`**, **`1 TIMEOUT`** (`CUSTOM-PERM-03` at `20.15s`, excluded from kill rate), **`0 SURVIVED`** = **`92.86%` (`13/14 + 1 timeout`)**.
- **Engine Remediation ([`mutation_engine.py`](tests/team/mutation/mutation_engine.py)):** Fixed line `296` Windows paths via `Path(rel_path).stem`, removed over-broad `models.py` equivalence rule (lines `336–340`), and excluded `TIMEOUT` from `KILLED` (line `375`).

### 9.2 Thresholds, Justification & 6-Job Zero-Bypass CI

- **Threshold Justification:** `--cov-fail-under=95` allows only import-time guard `user.py:6->10`; `--fail-under-adj 75.0` detects weak assertions on `BR-01`–`BR-04` domain faults without blocking on rare timeouts; `--fail-under-raw 60.0` tolerates equivalent mutants in ORM code during full AST runs.
- **6-Job Zero-Bypass Workflow ([`.github/workflows/ci-quality-gate.yml`](.github/workflows/ci-quality-gate.yml)):** `lint-and-hygiene`, `unit-test-coverage`, `mutation-gate`, `api-datagen-tests`, `playwright-e2e`, `playwright-ts-e2e` — zero `continue-on-error` and zero `|| true`.
- **Open Live Demo PRs ([`docs/phase6_ci_quality_gate.md`](docs/phase6_ci_quality_gate.md)):**
  - **Blocked PR `#14`** (`demo/m1-blocked-pr`, Issue `#12`): Fails **RED** on `Unit Tests & Branch Coverage Gate` (run `45870320235`) after inverting `is_superuser` at `user.py:97`.
  - **Fix PR `#15`** (`demo/m1-fix-pr`, Issue `#13`): Enforces `self.user.is_active` (`user.py:101`) + reproducing test + mutator regex fix $\to$ **6/6 GREEN** (runs `45871134055`, `45871828912`). Both PRs remain **OPEN** for viva.

---

## 10. Usability & Accessibility (Component 11 — 5 marks)

### 10.1 Automated Accessibility & Lighthouse Audits

- **`axe-core` Live Scans (`accessibility.spec.ts`):**
  - Homepage `/`: `3` critical violations documented.
  - Ticket Form `/tickets/submit/`: `2` critical violations documented.
  - Login `/login/`: `0` critical violations.
- **Lighthouse Audits (`lighthouse.spec.ts`):**
  - Homepage `/`: **A11y `87`**, **BP `96`**, **SEO `91`**.
  - Login `/login/`: **A11y `97`**, **BP `96`**, **SEO `100`**.

### 10.2 Before/After Replica Remediation & Keyboard Nav

- **Before/After Replica (`accessibility-replica.html`, `accessibility-replica.spec.ts`):** Isolated `#sidebarToggle` missing `button-name` (`1` critical before fix) $\to$ fixed via `aria-label="Toggle sidebar"` and `aria-hidden="true"` $\to$ `0` violations after fix.
- **Keyboard Navigation (`keyboard.spec.ts`):** Verifies `Tab` flow across form fields, `<label>` presence, HTML5 required block, and `Enter` submit.
- **Prioritised Findings (`MEMBER3_SUMMARY.md`):** High (`button-name`), Medium (`color-contrast`, `heading-order`, `list`, `landmark-one-main`).

---

## 11. Defensive Security (Component 12 — 6 marks)

### 11.1 Access Matrix & Automated RBAC (`rbac.spec.ts`)

- **5-Row Access Matrix (`MEMBER3_SUMMARY.md:141-150`):**
  - Customer (`sam`) `/` $\to$ Allowed
  - Customer `/tickets/1/` $\to$ Denied
  - Customer `/tickets/` $\to$ Denied
  - Unauthenticated `/tickets/` $\to$ Login Redirect
  - Staff (`alice`) `/tickets/` $\to$ Allowed
- **7 Automated RBAC Decisions (`rbac.spec.ts`):** **3 Allowed** + **4 Denied** across roles.

### 11.2 Security Controls, Nikto Scan & `pip-audit`

- **Security Controls Reviewed:**
  - Django session cookie & login redirect isolation.
  - `@helpdesk_staff_member_required` + DRF `IsAdminUser`.
- **Passive Scan (Nikto):** OWASP ZAP was unavailable in the environment; Nikto v2.5.0 provided baseline passive inspection, flagging missing `content-security-policy`, `strict-transport-security`, `permissions-policy` headers and `robots.txt` paths (`17` entries).
- **`pip-audit` & `DEF-03`:** `pip-audit` `2.10.1` reported `0` known vulnerabilities; inactive-staff `is_active` guard flaw (`DEF-03`) reproduced in PR `#14` and resolved on open PR `#15`.

---

## 12. Performance & Recovery (Component 13 — 5 marks)

### 12.1 k6 Load Benchmarking (`performance-test.js`)

- **Pre-Test Limits & Justification (`MEMBER3_SUMMARY.md:171-175`):**
  - `p95 <= 500ms` (10x margin over ~30ms SQLite writes)
  - Failure rate `< 1%`
  - `60s` steady-state window
  - `1 VU` baseline + `5 VU` concurrent load
- **k6 Load Results:** **`p95 = 29.94ms`**, **`0.00%` failure**, **`300 / 300` checks passed** (approx. `5 RPS`).

### 12.2 Failure & Recovery Atomicity (`test_failure_recovery.py`)

- Simulates SQLite `BEGIN EXCLUSIVE` lock + `OperationalError` on `Ticket.save()` during `PATCH` (`500`/`503`).
- Verifies `GET` read-back state unchanged (`status=1`, zero corruption).
- Retries `PATCH` (`200`) and confirms `1` record via search (zero duplicates).

---

## 13. Defect Management & RCA (Component 14 — 7 marks)

| ID | Summary | Severity / Status | Issue | RCA & Risk Link |
| :--- | :--- | :---: | :---: | :--- |
| **DEF-01** | `TicketSerializer.update` bypasses status flow | High / Open (Accepted) | `#1` | 5-Whys + Ishikawa + 4 CAPAs (`defect_log.md:26-74`) $\to$ `PR-01` |
| **DEF-02** | API `PATCH` omits `FollowUp` audit history | High / Open (Accepted) | `#2` | 5-Whys + Ishikawa + 4 CAPAs (`defect_log.md:78-125`) $\to$ `PR-03` |
| **DEF-03** | Inactive staff retains `has_full_access` | Medium / Fix PR `#15` | `#12`, `#13` | CFG inspection + PR `#14`/`#15` $\to$ `BR-03` auth |
| **M3 D1–D7** | Headers (`D1`), ARIA name (`D2`), Contrast/Landmarks/Robots (`D3–D7`) | 2 High, 4 Med, 1 Low | M3 Summary | 5-Whys/Ishikawa/CAPA for `D1`, `D2` (`MEMBER3_SUMMARY.md`) |

- **Pareto Insights:** `100%` (`2/2`) of API architectural defects fall under **Layer Separation** (`docs/defect_log.md:129-157`); M3 defects are `71%` (`5/7`) accessibility and `29%` (`2/7`) security hygiene.

---

## 14. Monitoring & Completion Report (Component 15 — 5 marks)

- **Weekly Monitoring ([`docs/weekly_report_week1.md`](docs/weekly_report_week1.md)):** Week 1 status (`8` done, `1` blocked on FR-05), 3 control actions (env vars, defect anchor tests, FR-05 RTM marking).
- **GQM Dashboard ([`docs/gqm_framework.md`](docs/gqm_framework.md), [`test_completion_report.md`](docs/test_completion_report.md#L156-L166)):**
  - Defect Density = **`0.018`** (`< 0.15` **MET**)
  - Reopen Rate = **`0.0%`** (**MET**)
  - Pass Rate = **`100%`** (**MET**)
  - Requirements Coverage = **`87.5%`** (`7` Full + `1` Partial `FR-05` $\to$ **NOT MET**)
- **Residual Risk & Verdict (`docs/test_completion_report.md`):** Risk exposure cut `180/350 -> 53/350` (**LOW**); **3/4 exit criteria MET**; recommendation = **RELEASE WITH MONITORING**.

---

## 15. Area Ownership

| Member | Assigned Scope | Marks |
| :--- | :--- | :---: |
| **Member 1** | Static analysis, CFG, white-box unit, MCC/MC/DC, mutation, CI gate, `UC-01`–`UC-02` | ~29 |
| **Member 2** | API + integration, OpenAPI data generation, failure recovery, test management, `UC-03`–`UC-04` | ~35 |
| **Member 3** | E2E `UC-05`–`UC-06`, usability, accessibility, defensive security, k6 performance | ~26 |
| **Shared** | Test plan, risk register, RTM, GQM, weekly report, Test Completion Report | ~30 |

---

## 16. AI Use Record (Viva — 20 marks)

- **Member 1 Log:** [`docs/ai_use_log_m1.md`](docs/ai_use_log_m1.md) (Phases 0–7 Hardening).
- **Member 2 Log:** [`docs/ai_use_log_m2.md`](docs/ai_use_log_m2.md) (9 sessions: OpenAPI, Datagen, API, Recovery, RCA, `UC-03`/`04`, PERT, TCR).
- **Member 3 Disclosure:** [`tests/team/e2e/MEMBER3_SUMMARY.md`](tests/team/e2e/MEMBER3_SUMMARY.md#L337-L350) (Section 9: 7-row task/tool/human-check log).
- **Tools & Verification:** Antigravity and ChatGPT/DeepSeek supported drafting and scaffolding alongside OSS tools; every test assertion, OpenAPI bound, commit message, RCA trace, and viva claim was manually verified against live source and executions.

---

## 17. Viva Readiness — Live Task Prep

### Live Task 1: Change 2 OpenAPI Constraints
1. Edit [`tests/team/openapi.yaml`](tests/team/openapi.yaml) (`priority.minimum: 1 -> 2`, `title.maxLength: 200 -> 150`).
2. Run `python tests/team/datagen/generate_test_data.py`.
3. Run `pytest tests/team/api/ -v` (with `:8000` live + `HELPDESK_STAFF_PASS` set) — boundary assertions fail cleanly on `priority=1` and `title` len `151`.
4. **CI Gate Prediction:** **`REST API & Test Data Generator Gate`** fails on OpenAPI contract mismatch.

### Live Task 2: Business Rule Change (`BR-04`)
1. Modify `TICKET_STATUS_CHOICES_FLOW` in `src/helpdesk/models.py` (e.g., permit `OPEN -> REOPENED`).
2. Run `pytest tests/team/unit/ -v` — failures surface in `test_br04_state_transitions.py`.
3. **CI Gate Prediction:** **`Unit Tests & Branch Coverage Gate`** fails and blocks downstream Mutation/API/E2E gates.

### Per-Member 2-Minute Runbooks
- **M1:**
  ```powershell
  .\venv\Scripts\pytest.exe tests/team/unit/ --cov=helpdesk.user --cov-branch --cov-fail-under=95
  .\venv\Scripts\python.exe -m tests.team.mutation.mutation_engine --custom-only
  .\venv\Scripts\pytest.exe tests/team/e2e/test_uc01_ticket_submission.py tests/team/e2e/test_uc02_resolve_close.py -v
  ```
- **M2:**
  ```powershell
  # Terminal 1: python manage.py demo_data --reset; python manage.py runserver 8000
  $env:HELPDESK_STAFF_PASS="Pa33w0rd"; $env:HELPDESK_CUSTOMER_PASS="Pa33w0rd"
  .\venv\Scripts\pytest.exe tests/team/api/ -v
  ```
- **M3:**
  ```powershell
  cd tests/team/e2e
  npx playwright test --reporter=list --workers=1
  k6 run performance-test.js
  ```

---

## 18. Evidence Index

| Deliverable | File Path | Owner |
| :--- | :--- | :---: |
| Setup & Reset Guide | [`BASELINE_AND_SETUP.md`](BASELINE_AND_SETUP.md) | M1/M2 |
| Test Basis & Limitations | [`docs/test_basis.md`](docs/test_basis.md) | M2 |
| Test Plan / PERT / Risks / RTM | [`docs/test_plan.md`](docs/test_plan.md), [`estimation.md`](docs/estimation.md), [`risk_register.md`](docs/risk_register.md), [`rtm.md`](docs/rtm.md) | M1/M2 |
| Phase 2–6 Reports | [`docs/phase2_static_cfg.md`](docs/phase2_static_cfg.md)–[`docs/phase6_ci_quality_gate.md`](docs/phase6_ci_quality_gate.md) | M1 |
| Defect RCA / GQM / Weekly / TCR | [`docs/defect_log.md`](docs/defect_log.md), [`gqm_framework.md`](docs/gqm_framework.md), [`weekly_report_week1.md`](docs/weekly_report_week1.md), [`test_completion_report.md`](docs/test_completion_report.md) | M1/M2/M3 |
| AI-Use & Viva Checklists | [`docs/ai_use_log_m1.md`](docs/ai_use_log_m1.md), [`ai_use_log_m2.md`](docs/ai_use_log_m2.md), [`demo_and_screenshots_checklist_m1.md`](docs/demo_and_screenshots_checklist_m1.md) | M1/M2 |
| Unit & Mutation Suites | [`tests/team/unit/`](tests/team/unit/), [`tests/team/mutation/`](tests/team/mutation/) | M1 |
| OpenAPI, Datagen & API Suites | [`tests/team/openapi.yaml`](tests/team/openapi.yaml), [`tests/team/datagen/`](tests/team/datagen/), [`tests/team/api/`](tests/team/api/) | M2 |
| E2E, A11y, Security & k6 | [`tests/team/e2e/`](tests/team/e2e/) (`use_cases.md`, `MEMBER3_SUMMARY.md`, `tests/*.spec.ts`, `test_uc01*.py`, `test_uc02*.py`, `performance-test.js`) | M1/M2/M3 |
| CI Workflow & Sonar Config | [`.github/workflows/ci-quality-gate.yml`](.github/workflows/ci-quality-gate.yml), [`sonar-project.properties`](sonar-project.properties) | M1 |

---

## 19. Screenshot Checklist

Replace each placeholder below with the captured PNG image prior to final PDF conversion:

<!-- SCREENSHOT: test_completion_report_section_6.png -->
- **`test_completion_report_section_6.png`:** Section 6.1–6.2 of `docs/test_completion_report.md` (release decision + exit criteria).

<!-- SCREENSHOT: ci_quality_gate_6_jobs_green.png -->
- **`ci_quality_gate_6_jobs_green.png`:** GitHub Actions `CI Quality Gate (SE3002 Team Zero-Bypass)` showing 6/6 jobs green.

<!-- SCREENSHOT: pr_14_blocked_red.png -->
- **`pr_14_blocked_red.png`:** PR `#14` failing `Unit Tests & Branch Coverage Gate` (RED).

<!-- SCREENSHOT: pr_15_fix_green.png -->
- **`pr_15_fix_green.png`:** PR `#15` passing 6/6 CI checks (GREEN).

<!-- SCREENSHOT: sonarqube_dashboard.png -->
- **`sonarqube_dashboard.png`:** SonarQube dashboard (`http://localhost:9000`) showing `31.4%` coverage & 0 bugs.

<!-- SCREENSHOT: playwright_report.png -->
- **`playwright_report.png`:** Playwright HTML report (`npx playwright show-report`).

<!-- SCREENSHOT: k6_results.png -->
- **`k6_results.png`:** k6 output showing `p95 = 29.94ms`, `0.00%` fail, `300/300` checks.

<!-- SCREENSHOT: accessibility_before_after.png -->
- **`accessibility_before_after.png`:** `accessibility-replica.html` before/after `axe-core` comparison.

<!-- SCREENSHOT: lighthouse_report.png -->
- **`lighthouse_report.png`:** Lighthouse audit report (Homepage / Login).

<!-- SCREENSHOT: pytest_coverage.png -->
- **`pytest_coverage.png`:** Coverage report showing `user.py` at `99%+` (`86` unit tests passing).

---

## 20. Final Submission Checklist

### PDF Report

- [ ] Insert all 10 captures per Section 19 placeholders.
- [ ] Convert `docs/FINAL_REPORT.md` to PDF (Pandoc / Word) and verify 25–35 rendered pages.
- [ ] Rename to `Project_<Roll1>_<Roll2>_<Roll3>_<Section>.pdf`.

### Zip Package

- [ ] Clone fresh repository with `.git/` history intact and verify `.git/`, `docs/`, and `tests/team/` are included.
- [ ] Confirm PRs `#14` and `#15` remain **OPEN** on GitHub.
- [ ] Rename archive to `Project_<Roll1>_<Roll2>_<Roll3>_<Section>.zip`.

### Live Demo Prep (Viva)

- [ ] Confirm all 3 members can execute their test suites cleanly on demand.
- [ ] M1 ready for mutation gate & OpenAPI constraint demo; M2 for API/datagen/recovery; M3 for Playwright/Lighthouse/k6.
- [ ] Bookmark PR `#14` and PR `#15` URLs on GitHub.

---

## 21. Known Gaps Acknowledged

- **`serializers.py` Unit Coverage = 0%:**
  - Exercised through Member 2's 30 API integration tests rather than unit tests (absent from unit `coverage.xml`).
- **FR-05 Queue-Scoped RBAC Partial (`TB-04`):**
  - Unit MCC/MC/DC covers 100% of boolean logic; live demo config leaves per-queue flag disabled.
- **Nikto Instead of OWASP ZAP:**
  - Used Nikto v2.5.0 for baseline passive inspection (`nikto-report.html` and raw `pip-audit` log not committed).
- **Partially Unautomated Use Case Flows:**
  - `UC-04 Alt2`, `UC-05 Alt1/Alt2/Exc2`, and `UC-06 Alt1/Exc1` remain spec-only; `rbac.spec.ts` / `keyboard.spec.ts` assert DOM/HTTP without DB read-back.
- **Open-PR `DEF-03` Status:**
  - `user.py:101` on `main` intentionally remains pre-fix while PR `#15` holds the fix for live viva PR comparison.

---

## 22. Team Reflection

### Strengths & Challenges

- **What Went Well:**
  - Combining domain-aware white-box unit/mutation tests with schema-driven API checks and Playwright E2E surfaced real serialization (`DEF-01`, `DEF-02`) and authorization (`DEF-03`) defects early, enforced by a zero-bypass 6-job CI pipeline.
- **Technical Challenges:**
  - Resolved Windows POSIX incompatibility (`mutmut`) via an atomic cross-platform AST mutation runner, eliminated CI SQLite locks with synchronized `demo_data --reset`, and reconciled coverage/mutation counts across docs.

### Member Reflections

- **Member 1:**
  - Building the AST mutation runner and zero-bypass CI gate demonstrated why MCC/MC/DC pairs and fault injection catch logic flaws missed by statement coverage alone.
- **Member 2:**
  - Schema-driven EP/BVA generation and real SQLite lock fault injection proved crucial for exposing API serializer bypasses (`DEF-01`, `DEF-02`) under failure.
- **Member 3:**
  - Pairing functional RBAC Playwright specs with `axe-core`, Lighthouse, Nikto, and k6 benchmarks surfaced critical ARIA and defensive header gaps invisible to functional tests.
