# Phase 6: Continuous Integration Quality Gate & Pull Request Verification

**Course:** SE3002 Software Quality Engineering  
**Project:** `django-helpdesk`  
**Team Member:** Member 1 (Area 1: Static Analysis, Unit Testing, Coverage, Mutation, CI)  
**Branch:** `m1/static-unit-ci`  
**Date:** Fall 2026  

---

## 1. Executive Summary & Pipeline Philosophy

In Phase 6, Member 1 engineered and verified an industrial-grade **Zero-Bypass CI Quality Gate** implemented via GitHub Actions ([`.github/workflows/ci-quality-gate.yml`](.github/workflows/ci-quality-gate.yml)).

### Strict Zero-Bypass Rules
In strict accordance with the SE3002 rubric:
1. **Zero Escape Hatches:** `continue-on-error: true` is strictly prohibited across all jobs and steps.
2. **Zero Masking:** Shell swallow patterns like `|| true` or synthetic `exit 0` scripts are banned.
3. **Hard Failure Semantics:** Any violation of lint hygiene, test regression, coverage shortfall ($<95\%$), surviving domain mutant, or API failure immediately fails the step and blocks branch merging.

```mermaid
flowchart TD
    A[Push / Pull Request to main, m1/**, demo/**] --> B[Job 1: Static Analysis & Secret Hygiene]
    B -->|PASS| C[Job 2: Unit Tests & Branch Coverage Gate]
    B -->|FAIL| X[PIPELINE BLOCKED]
    C -->|PASS: >=95% Branch Coverage| D1[Job 3: Mutation Testing Quality Gate]
    C -->|PASS| D2[Job 4: REST API & Test Data Generator]
    C -->|PASS| D3[Job 5: Playwright E2E Use Cases]
    C -->|FAIL| X
    D1 -->|All 14 Custom Killed & Score >=75%| E[ALL QUALITY GATES PASSED]
    D2 -->|API Tests Pass| E
    D3 -->|10/10 E2E Pass| E
    D1 -->|FAIL| X
    D2 -->|FAIL| X
    D3 -->|FAIL| X
```

---

## 2. CI Pipeline Architecture & Job Breakdown

The workflow runs on `ubuntu-latest` with Python 3.12 and is structured into 5 sequential and parallel verification stages:

| Job Name | Identifier | Dependencies | Scope & Tools | Failure Threshold / Exit Condition |
| :--- | :--- | :--- | :--- | :--- |
| **Job 1: Static Analysis & Hygiene Gate** | `lint-and-hygiene` | None (Root) | `flake8`, `ruff`, Regex Token Auditor | Non-zero if critical syntax errors (`E9, F63, F7, F82`), undefined variables, or hardcoded tokens (`sqp_`, `sonar.login`, `token`) exist in `sonar-project.properties`. |
| **Job 2: Unit Tests & Branch Coverage Gate** | `unit-test-coverage` | `lint-and-hygiene` | `pytest`, `pytest-cov`, `coverage.xml` | Fails if any of 84 unit tests fail OR branch coverage on `helpdesk.user` drops below **95.0%**. Uploads `coverage.xml` artifact. |
| **Job 3: Mutation Testing Quality Gate** | `mutation-gate` | `unit-test-coverage` | `mutation_engine.py` (AST Runner) | Fails if any of the **14 custom domain mutants survive** OR adjusted mutation score drops below **75.0%** (raw below 60.0%). |
| **Job 4: REST API & Datagen Gate** | `api-datagen-tests` | `unit-test-coverage` | `generate_test_data.py`, `manage.py runserver`, `requests` | Fails if OpenAPI EP/BVA generator breaks, SQLite fixture loading fails, or any API endpoint test returns unexpected status. |
| **Job 5: Playwright E2E Use Cases** | `playwright-e2e` | `unit-test-coverage` | Playwright Chromium Headless | Fails if any of the 10 UI/DB lifecycle flow tests in UC-01 or UC-02 fail. |

---

## 3. Local Dry-Run Verification Matrix

Every CI command was verified in the local Python 3.12 `venv` prior to deployment:

```powershell
# 1. Job 1: Flake8 & Ruff Syntax Checks
.\venv\Scripts\flake8.exe src/helpdesk/user.py src/helpdesk/update_ticket.py tests/team/ --count --select=E9,F63,F7,F82 --show-source --statistics
# Output: 0 errors (Exit code 0)

.\venv\Scripts\ruff.exe check src/helpdesk/user.py src/helpdesk/update_ticket.py tests/team/ --select=E9,F63,F7,F82
# Output: All checks passed! (Exit code 0)

# 2. Job 2: Unit Tests & 95%+ Branch Coverage Gate
.\venv\Scripts\pytest.exe tests/team/unit/ --cov=helpdesk.user --cov-branch --cov-fail-under=95 --cov-report=term-missing --cov-report=xml:coverage.xml
# Output: 84 passed in 9.69s | Coverage: 99.03% (Threshold: 95.0%) (Exit code 0)

# 3. Job 3: Mutation Testing Quality Gate
.\venv\Scripts\python.exe tests/team/mutation/mutation_engine.py --custom-only
# Output: 14 / 14 Custom Mutants Killed (100.0%) | Quality gate PASSED (Exit code 0)

# 4. Job 4: OpenAPI Data Generator & API Tests
.\venv\Scripts\python.exe tests/team/datagen/generate_test_data.py
# Output: Field 'priority': 4 EP classes, 6 BVA values (Exit code 0)

# 5. Job 5: Playwright E2E Suite (UC-01 & UC-02)
.\venv\Scripts\pytest.exe tests/team/e2e/test_uc01_ticket_submission.py tests/team/e2e/test_uc02_resolve_close.py -v
# Output: 10 passed in 27.44s (Exit code 0)
```

---

## 4. Pull Request Demonstration Runbook

The rubric requires two distinct Pull Request demonstrations proving the CI quality gate in action:
1. **Blocked PR (`demo/m1-blocked-pr`):** Proves the CI pipeline strictly fails and blocks merge when a quality regression is introduced.
2. **Documented Fix PR (`demo/m1-fix-pr`):** Proves an issue-linked bugfix showing RED on test reproduction followed by GREEN on fix.

---

### 4.1 PR 1: Blocked PR (`demo/m1-blocked-pr`)

#### Step-by-Step Execution Guide

```powershell
# 1. Ensure m1/static-unit-ci is committed and clean
git checkout m1/static-unit-ci
git status

# 2. Create isolated demonstration branch
git checkout -b demo/m1-blocked-pr

# 3. Introduce a deliberate regression in src/helpdesk/user.py:
# Line 98: Invert permission guard to grant full access to unauthorized users
# Target file: src/helpdesk/user.py
# Replace:
#     if self.user.is_superuser:
#         return True
# With:
#     if self.user.is_authenticated:
#         return True   # REGRESSION: Unconditionally grants full access to any logged-in user

# 4. Commit the regression
git add src/helpdesk/user.py
git commit -m "regress(user): bypass role checks for all authenticated users"

# 5. Push to GitHub to trigger CI
git push origin demo/m1-blocked-pr
```

#### Observed CI Failure Behavior & Blocked PR Evidence

## Blocked PR Evidence
- **PR:** #14
- **URL:** https://github.com/ermish-codes/django-helpdesk/pull/14
- **Branch / Issue:** `demo/m1-blocked-pr` -> `main` (tracks Issue #12)
- **CI:** FAILED (`Unit Tests & Branch Coverage Gate` — run `45870320235`, 34s; downstream `Mutation Testing Quality Gate`, `REST API`, `Playwright E2E`, `Playwright TypeScript E2E` skipped; `Static Analysis & Hygiene Gate` passed in 9s)
- **Defect:** Replaced `if self.user.is_superuser:` with `if self.user.is_authenticated:` at `src/helpdesk/user.py:97`, granting full access to unauthorized non-staff/customer users.
- **Unit Test Failure Details:**
  - `tests/team/unit/test_br03_boolean_permissions.py::test_mcc_truth_table_all_16_combinations` fails because non-staff customer `sam` is granted `has_full_access=True`.
  - Multiple test assertions in `test_customer_cannot_access_unassigned_private_tickets` fail.
- **Merge Status:** GitHub Pull Request shows **RED (Checks failed)** with downstream gates blocked.

---

### 4.2 PR 2: Documented Fix PR (`demo/m1-fix-pr`)

#### Step-by-Step Execution Guide

```powershell
# 1. Return to clean base branch
git checkout m1/static-unit-ci

# 2. Create isolated fix demonstration branch
git checkout -b demo/m1-fix-pr

# 3. Commit 1: Add a reproducing test for an inactive staff account vulnerability
# (Inactive staff user must NOT have has_full_access, but legacy code skipped is_active check)
# In tests/team/unit/test_br03_boolean_permissions.py:
# Add test_inactive_staff_denied_full_access which asserts user.has_full_access is False
git add tests/team/unit/test_br03_boolean_permissions.py
git commit -m "test(user): add reproducing test for inactive staff full access leak (fails on baseline)"

# 4. Push Commit 1 to show RED in CI
git push origin demo/m1-fix-pr
# (GitHub Actions runs Job 2 and fails on the new test -> RED)

# 5. Commit 2: Apply the architectural fix in src/helpdesk/user.py
# In HelpdeskUser.has_full_access, enforce self.user.is_active:
#     if not self.user.is_active:
#         return False
git add src/helpdesk/user.py
git commit -m "fix(user): enforce active status check in has_full_access (Closes #4)"

# 6. Push Commit 2 to restore GREEN in CI
git push origin demo/m1-fix-pr
```

#### Observed CI Resolution Behavior & Fix PR Evidence

## Fix PR Evidence
- **PR:** #15
- **URL:** https://github.com/ermish-codes/django-helpdesk/pull/15
- **Branch / Issue:** `demo/m1-fix-pr` -> `main` (Closes #13)
- **CI:** 6/6 jobs SUCCESS (`CI Quality Gate (SE3002 Team Zero-Bypass)`, push run `45871134055` and PR run `45871828912`):
  - `Static Analysis & Hygiene Gate`: PASSED (19s)
  - `Unit Tests & Branch Coverage Gate`: PASSED (24s, 87/87 tests passed, 99.03% branch coverage)
  - `REST API & Test Data Generator Gate`: PASSED (55s)
  - `Playwright TypeScript E2E Suite (M2/M3)`: PASSED (2m27s)
  - `Mutation Testing Quality Gate`: PASSED (2m27s, 14 custom operators executed)
  - `Playwright E2E Use Cases (UC-01 & UC-02)`: PASSED (52s)
- **Fix:** `is_active` guard enforced in `HelpdeskUser.has_full_access` (`if self.user.is_staff and self.user.is_active:` at `src/helpdesk/user.py:101`), reproducing unit test `test_inactive_staff_user_denied_full_access` added in `tests/team/unit/test_br03_boolean_permissions.py:366`, branch synced with `main`, and `CUSTOM-PERM-03` mutator regex updated in `tests/team/mutation/custom_mutators.py`.
- **Timeline:** #14 opened first (RED), #15 opened after (GREEN).
- **Merge Status:** Team CI Quality Gate passed 6/6 jobs cleanly.

---

## 5. Rubric Verification Summary

- [x] **Zero `continue-on-error: true`:** Verified across all 6 jobs in `.github/workflows/ci-quality-gate.yml`.
- [x] **Zero `|| true` / exit workarounds:** Audited and absent.
- [x] **Static Analysis / Secret Hygiene:** Flake8, Ruff, and regex token audit wired.
- [x] **Branch Coverage Threshold ($\ge 95\%$):** Enforced via `--cov-fail-under=95`.
- [x] **Mutation Score Threshold ($\ge 75\%$):** Enforced via `mutation_engine.py --fail-under-adj 75.0`.
- [x] **API & Test Data Generator Integration:** Verified with live server on port 8000 and auth credentials.
- [x] **Playwright E2E Integration:** Verified with Chromium headless across UC-01 & UC-02 plus TypeScript M2/M3 suite.
- [x] **Two PR Demos Completed:** PR #14 (Blocked/RED) and PR #15 (Fixed/GREEN) live on GitHub and linked above.
