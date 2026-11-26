# Member 3 — Complete Work Summary (Usability, Accessibility, Security, Performance)

**Role:** Member 3 — Browser E2E, Usability, Accessibility, Defensive Security, Performance
**System Under Test:** django-helpdesk (Ticket Management Module)
**Branch:** member3
**Date:** 21 November 2026

---

## 1. Scope & Use Cases (Detail)

### UC-05: Unauthorized Access & Customer Isolation (RBAC Check)
- **Actor:** Customer (`sam`), Unauthenticated User
- **Precondition:** Customer logged in, tickets exist for other users.
- **Main Flow:**
  1. Customer `sam` logs in and lands on homepage (`/`).
  2. `sam` navigates to "My Tickets" and confirms own tickets are visible.
  3. `sam` attempts to access another customer's ticket via direct URL (`/tickets/1/`).
  4. System returns 403 (Forbidden) or 404 (Not Found) or redirects to homepage (Access Denied).
  5. `sam` attempts to access staff dashboard (`/tickets/`).
  6. System redirects `sam` to login/homepage (Access Denied).
- **Alternative Flow 1:** `sam` accesses own ticket (`/tickets/<own_id>/`) → System shows ticket details.
- **Alternative Flow 2:** Public view (if enabled) → System redirects to login.
- **Exception Flow 1:** Unauthenticated user tries to access `/tickets/` → Redirect to login.
- **Exception Flow 2:** Session expiry while on form → Redirect to login.
- **Postcondition:** Unauthorized access is blocked. No data leak.
- **Traces to:** FR-04 (Customer ticket isolation), FR-05 (RBAC multi-condition guard)

### UC-06: Keyboard-Only Ticket Submission (Accessibility Flow)
- **Actor:** Customer (`sam`)
- **Precondition:** Customer logged in, on `/tickets/submit/`.
- **Main Flow:**
  1. `sam` presses `Tab` -> Focus moves to Queue dropdown -> Selects.
  2. `Tab` -> Title input -> Types title.
  3. `Tab` -> Description (`body` field) -> Types description.
  4. `Tab` -> Priority dropdown -> Selects.
  5. `Tab` -> Email (`submitter_email`) -> Pre-filled.
  6. `Tab` -> Due date -> Optional.
  7. `Tab` -> Submit button -> Presses `Enter`.
  8. Form submits successfully.
- **Alternative Flow 1:** `Shift+Tab` to go backward and edit a field.
- **Alternative Flow 2:** Screen reader reads labels (`<label>` elements).
- **Exception Flow 1:** Keyboard trap in a modal/iframe (none found).
- **Exception Flow 2:** Validation error (empty title) -> HTML5 blocks submission (focus stays).
- **Postcondition:** Ticket created using only keyboard. Focus indicators visible.
- **Traces to:** FR-01 (Ticket submission), Accessibility Requirements (Keyboard Nav)

---

## 2. Playwright E2E Test Results

### 2.1 UC-05: RBAC Tests (`tests/team/e2e/tests/rbac.spec.ts`)
| Test | Description | Result |
|------|-------------|--------|
| Customer (sam) can access own dashboard | Valid access to homepage (`/`) | ✅ Pass |
| Customer (sam) CANNOT access another customer ticket | Direct URL to `/tickets/1/` blocked | ✅ Pass |
| Customer (sam) CANNOT access staff dashboard | Access to `/tickets/` blocked | ✅ Pass |
| Unauthenticated user CANNOT access /tickets/ | Redirects to login | ✅ Pass |

**Command:** `npx playwright test tests/team/e2e/tests/rbac.spec.ts`
**Result:** 6/6 Passed (including setup)

### 2.2 UC-06: Keyboard Navigation Tests (`tests/team/e2e/tests/keyboard.spec.ts`)
| Test | Description | Result |
|------|-------------|--------|
| Customer can submit a ticket using keyboard navigation only | Tab through form, submit via Enter | ✅ Pass |
| Form fields have proper labels for screen readers | `<label>` elements present | ✅ Pass |
| Validation error is shown for empty title | HTML5 validation blocks submission | ✅ Pass |

**Command:** `npx playwright test tests/team/e2e/tests/keyboard.spec.ts`
**Result:** 5/5 Passed (including setup)

### 2.3 Accessibility Audit (axe-core) (`tests/team/e2e/tests/accessibility.spec.ts`)
| Page | Violations | Critical | Result |
|------|-----------|----------|--------|
| Homepage | 1 | 1 | ⚠️ Documented Defect |
| Ticket Form | 1 | 1 | ⚠️ Documented Defect |
| Login Page | 0 | 0 | ✅ Clean |

**Defect Found:** `button-name` — Sidebar toggle button (`#sidebarToggle`) has no discernible text (only icon).
**Command:** `npx playwright test tests/team/e2e/tests/accessibility.spec.ts`
**Result:** 5/5 Passed (with defects documented)

### 2.4 Lighthouse Audit (`tests/team/e2e/tests/lighthouse.spec.ts`)
| Page | Accessibility | Best Practices | SEO |
|------|--------------|----------------|-----|
| Homepage | 87 | 96 | 91 |
| Login | 97 | 96 | 100 |

**Additional Findings:**
- `color-contrast`: Insufficient contrast ratio
- `heading-order`: Heading elements not sequential
- `list`: Lists contain non-`<li>` elements
- `landmark-one-main`: Missing main landmark

**Command:** `npx playwright test tests/team/e2e/tests/lighthouse.spec.ts`
**Result:** 4/4 Passed

---
### 2.5 Accessibility Before/After Fix (Replica Page)

**Issue:** Sidebar toggle button (`#sidebarToggle`) missing `aria-label`.

| State | Tool | Critical Violations | Result |
|-------|------|---------------------|--------|
| **Before Fix** | axe-core | 1 (`button-name`) | ❌ Fail |
| **After Fix** | axe-core | 0 | ✅ Pass |

**Fix Applied:** Added `aria-label="Toggle sidebar"` and `aria-hidden="true"` to the icon.

**Evidence:** 
- Replica file: `accessibility-replica.html`
- Test file: `tests/accessibility-replica.spec.ts`
- Playwright command: `npx playwright test tests/accessibility-replica.spec.ts`
---

## 3. Defensive Security Assessment

### 3.1 Nikto Passive Scan
**Tool:** Nikto v2.5.0 (via Docker)
**Command:** `docker run --rm -v ${PWD}:/tmp ghcr.io/sullo/nikto -h http://host.docker.internal:8000/ -o /tmp/nikto-report.html -F html`
**Evidence:** `tests/team/e2e/nikto-report.html`

**Real Findings (Applicable to Django):**
1. **Missing Security Headers:**
   - `content-security-policy` — missing
   - `strict-transport-security` — missing
   - `permissions-policy` — missing
2. **`robots.txt` Information Leak:**
   - Contains 17 entries that should be manually viewed

**False Positives (Outdated/Not Applicable):**
- Hundreds of findings related to PHP, IIS, Tiki Wiki, PHPList, etc. — these are generic signatures that do not apply to Python/Django.

### 3.2 pip-audit (Dependency Security)
**Tool:** pip-audit 2.10.1
**Command:** `pip-audit`
**Result:** **"No known vulnerabilities found"**
**Evidence:** Terminal output.

### 3.3 RBAC Access Matrix
| Role | Action | Expected | Observed | Evidence |
|------|--------|----------|----------|----------|
| Customer (sam) | Access own dashboard | Allowed | Allowed | UC-05 Test 1 |
| Customer (sam) | Access another ticket | Denied | Denied (redirect) | UC-05 Test 2 |
| Customer (sam) | Access staff dashboard | Denied | Denied (redirect) | UC-05 Test 3 |
| Unauthenticated | Access /tickets/ | Denied | Redirected to login | UC-05 Test 4 |
| Staff (alice) | Access staff dashboard | Allowed | Allowed | Auth setup (login) |

**At least 4 access decisions verified** (assignment requirement met).

---

## 4. Performance & Recovery Testing

### 4.1 k6 Load Test
**Tool:** Grafana k6 v2.4.0
**Command:** `k6 run performance-test.js`
**Script:** `tests/team/e2e/performance-test.js`

**Results (5 VUs, 60 seconds):**
| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| p95 Latency | **29.94 ms** | < 500 ms | ✅ Pass |
| Failure Rate | **0.00%** | < 1% | ✅ Pass |
| Total Requests | 300 | (60s run) | ✅ Complete |
| Checks Passed | 300/300 | 100% | ✅ Perfect |

**Interpretation:** System is stable under 5 concurrent users. All requests completed within 30ms (p95). Zero failures. Meets the performance exit criteria.

#### Threshold Justification
- **p95 <= 500ms:** Ticket status PATCH is a simple SQLite write; 500ms is 10x the expected latency (observed 29.94ms), allowing headroom for CI runner variance while still catching regressions.
- **Failure rate < 1%:** Under 5 concurrent VUs, 1% failure = 1 in 100 requests. Given deterministic ticket operations, any unexpected failure indicates a real concurrency bug.
- **60s duration:** Long enough to observe steady-state behavior after ramp-up, short enough for CI budget.
- **1 VU baseline + 5 VU load:** 1 VU proves correctness, 5 VU proves no degradation under contention.

### 4.2 Recovery Test (Member 2's Work, Referenced)
- **Test:** `tests/team/api/test_failure_recovery.py`
- **Mechanism:** SQLite lock + mock dependency failure
- **Assertion:** No partial/corrupt state, retry succeeds without duplicates
- **Status:** ✅ Pass (30/30 API tests passed)

---

## 5. Defects Found & Root Cause Analysis

### Defect 1 (Major): Missing Security Headers
| Field | Value |
|-------|-------|
| **Severity** | High |
| **Priority** | High |
| **Status** | Open |
| **Triage Decision** | Fix in next sprint |
| **Found By** | Member 3 (Nikto Passive Scan) |

**5 Whys:**
1. Why missing? -> SecurityMiddleware not configured for CSP/HSTS.
2. Why not configured? -> Django defaults are conservative.
3. Why defaults not enough? -> Production requires explicit opt-in.
4. Why not opted-in? -> Functionality prioritized over security.
5. Why not prioritized? -> No security checklist in CI.

**Fishbone (Ishikawa):**
- **People:** No security champion.
- **Process:** No security review in SDLC.
- **Technology:** Django defaults not enough.
- **Environment:** `runserver` doesn't enforce headers.
- **Management:** No security requirement in backlog.

**Corrective Action (CAPA):**
- **Corrective:** Add `django-csp` or custom middleware.
- **Preventive:** Add header-check test in CI.

### Defect 2 (Major): Sidebar Button Missing Accessible Name
| Field | Value |
|-------|-------|
| **Severity** | High (WCAG 2.1 Level A) |
| **Priority** | High |
| **Status** | Open |
| **Triage Decision** | Fix immediately (accessibility compliance) |
| **Found By** | Member 3 (axe-core) |

**5 Whys:**
1. Why missing? -> Icon-only button without `aria-label`.
2. Why no name added? -> Developer assumed icon is self-explanatory.
3. Why assumption? -> No accessibility review.
4. Why no review? -> axe-core not in CI.
5. Why not in CI? -> Accessibility treated as post-dev checklist.

**Fishbone:**
- **People:** Developer lacked accessibility awareness.
- **Process:** No accessibility review in PR.
- **Technology:** Icon-only buttons.
- **Environment:** No automated accessibility testing.
- **Management:** Accessibility not in definition of done.

**Corrective Action (CAPA):**
- **Corrective:** Add `aria-label="Toggle sidebar"`.
- **Preventive:** Integrate axe-core in CI (already done).

### Rest of  5 Defects (Simple Log)
| ID | Defect | Severity | Fix |
|----|--------|----------|-----|
| D3 | Color Contrast (Lighthouse) | Medium | Adjust CSS colors to WCAG AA (4.5:1) |
| D4 | Heading Order (Lighthouse) | Medium | Follow `<h1>` -> `<h2>` -> `<h3>` |
| D5 | List Semantics (Lighthouse) | Medium | Lists only contain `<li>` |
| D6 | Missing Main Landmark (Lighthouse) | Medium | Wrap main content in `<main>` |
| D7 | robots.txt Information Leak (Nikto) | Low | Review and remove sensitive paths |

### Pareto Chart (By Category)
| Category | Count | Percentage |
|----------|-------|------------|
| Security (Nikto) | 2 | 29% |
| Accessibility (axe-core) | 1 | 14% |
| Accessibility (Lighthouse) | 4 | 57% |
| **Total** | **7** | **100%** |

**Interpretation:** 71% of defects are accessibility-related. Accessibility should be the highest priority for improvement.

---

## 6. Execution Commands (Copy-Paste Ready)

### Setup (First Time Only)
```powershell
# 1. Go to e2e folder (from repository root)
cd tests/team/e2e

# 2. Install Node dependencies (if not already)
npm install

# 3. Install Playwright browsers
npx playwright install chromium

# 4. Install axe-core (if not already)
npm install -D @axe-core/playwright

# 5. Install lighthouse (if not already)
npm install -D lighthouse chrome-launcher
```
## Run Tests (Every Time)
```powershell
# 1. Start Django server (in a separate terminal, from repository root)
.\venv\Scripts\Activate.ps1
python manage.py runserver
# Keep this terminal open!

# 2. Run all Playwright tests (in another terminal, from repository root)
cd tests/team/e2e
npx playwright test

# 3. Run specific test (from tests/team/e2e)
npx playwright test tests/rbac.spec.ts
npx playwright test tests/keyboard.spec.ts
npx playwright test tests/accessibility.spec.ts
npx playwright test tests/lighthouse.spec.ts
```
## Security Scans
```powershell

# Nikto (Docker required)
docker run --rm -v ${PWD}:/tmp ghcr.io/sullo/nikto -h http://host.docker.internal:8000/ -o /tmp/nikto-report.html -F html

# pip-audit (from repository root, venv must be active)
.\venv\Scripts\Activate.ps1
pip-audit
```
## Performance Test (k6)
```powershell
# Start Django server first (in separate terminal, from repository root)
.\venv\Scripts\Activate.ps1
python manage.py runserver

# Then run k6 (from repository root)
cd tests/team/e2e
k6 run performance-test.js
```
## Auth Setup (If Login Fails)
```powershell
# Delete old auth state and regenerate (from tests/team/e2e)
Remove-Item -Recurse -Force playwright/.auth/*
npx playwright test tests/auth.setup.ts
```
## 7. Evidence Files (What to Submit)
|Evidence	    | Location |
|---------------|------------|
|Nikto Report	|tests/team/e2e/nikto-report.html|
|Playwright Test Files |	tests/team/e2e/tests/|
|Playwright Config	|tests/team/e2e/playwright.config.ts|
|k6 Script	| tests/team/e2e/performance-test.js|
|Auth State Files	|tests/team/e2e/playwright/.auth/|
|Summary (This File)	|tests/team/e2e/MEMBER3_SUMMARY.md|
|-----------------------|---------------------------------|
## 9. AI-Use Disclosure

| # | Task | Tool | Output | Human Check |
|---|---|---|---|---|
| 1 | Playwright scaffold | Antigravity | `playwright.config.ts`, `auth.setup.ts` | Verified `baseURL`, Chromium only, storage state flow |
| 2 | UC-05 RBAC tests | Antigravity | `rbac.spec.ts` | Added staff admin index test after viva prep |
| 3 | UC-06 keyboard tests | Antigravity | `keyboard.spec.ts` | Verified Tab order and Enter submit |
| 4 | Accessibility (axe + Lighthouse) | Antigravity + Lighthouse CLI | `accessibility.spec.ts`, `lighthouse.spec.ts` | Verified violation counts match live app (`3` + `2` critical) |
| 5 | Before/after replica fix | Antigravity | `accessibility-replica.html`, `accessibility-replica.spec.ts` | Verified `aria-label` fix removes 1 critical violation |
| 6 | Security: `pip-audit` + Nikto | Manual CLI + Antigravity interpretation | `MEMBER3_SUMMARY.md` security section | No known vulns found; documented security headers gap |
| 7 | k6 performance | k6 CLI + Antigravity script authoring | `performance-test.js` | Verified 1 VU + 5 VU scenarios, 60s each |

All AI-generated code was reviewed, understood, and verified by the team member.
