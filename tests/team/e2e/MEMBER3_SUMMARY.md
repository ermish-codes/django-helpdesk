# Member 3 — Complete Work Summary

**Role:** Member 3 — Browser E2E, Usability, Accessibility, Defensive Security, Performance
**System Under Test:** django-helpdesk (Ticket Management Module)
**Branch:** member3

## 1. Scope & Use Cases

### UC-05: Unauthorized Access & Customer Isolation (RBAC Check)
- **Actor:** Customer (`sam`), Unauthenticated User
- **Main Flow:** Customer accesses own tickets -> Attempts to access another customer's ticket -> Blocked (403/404/redirect) -> Attempts to access staff dashboard -> Blocked.
- **Traces to:** FR-04 (Customer ticket isolation), FR-05 (RBAC multi-condition guard)

### UC-06: Keyboard-Only Ticket Submission (Accessibility Flow)
- **Actor:** Customer (`sam`)
- **Main Flow:** Navigate form using only `Tab` key -> Fill all fields -> Submit -> Confirmation displayed.
- **Traces to:** FR-01 (Ticket submission), Accessibility Requirements (Keyboard Nav)

## 2. Playwright E2E Test Results

### 2.1 UC-05: RBAC Tests (`tests/rbac.spec.ts`)
| Test | Result |
|------|--------|
| Customer (sam) can access own dashboard | Pass |
| Customer (sam) CANNOT access another customer ticket | Pass |
| Customer (sam) CANNOT access staff dashboard | Pass |
| Unauthenticated user CANNOT access /tickets/ | Pass |

**Command:** `npx playwright test rbac.spec.ts` | **Result:** 6/6 Passed

### 2.2 UC-06: Keyboard Navigation Tests (`tests/keyboard.spec.ts`)
| Test | Result |
|------|--------|
| Customer can submit a ticket using keyboard navigation only | Pass |
| Form fields have proper labels for screen readers | Pass |
| Validation error is shown for empty title | Pass |

**Command:** `npx playwright test keyboard.spec.ts` | **Result:** 5/5 Passed

### 2.3 Accessibility Audit (axe-core) (`tests/accessibility.spec.ts`)
| Page | Critical Violations | Result |
|------|---------------------|--------|
| Homepage | 1 | Documented |
| Ticket Form | 1 | Documented |
| Login Page | 0 | Clean |

**Defect Found:** `button-name` — Sidebar toggle button (`#sidebarToggle`) has no discernible text.
**Command:** `npx playwright test accessibility.spec.ts` | **Result:** 5/5 Passed

### 2.4 Lighthouse Audit (`tests/lighthouse.spec.ts`)
| Page | Accessibility | Best Practices | SEO |
|------|--------------|----------------|-----|
| Homepage | 87 | 96 | 91 |
| Login | 97 | 96 | 100 |

**Command:** `npx playwright test lighthouse.spec.ts` | **Result:** 4/4 Passed

## 3. Defensive Security Assessment

### 3.1 Nikto Passive Scan
**Tool:** Nikto v2.5.0 | **Evidence:** `nikto-report.html`
**Real Findings:**
1. Missing Security Headers (CSP, HSTS, Permissions-Policy)
2. `robots.txt` Information Leak (17 entries)
*(Hundreds of PHP/IIS findings are false positives).*

### 3.2 pip-audit (Dependency Security)
**Tool:** pip-audit 2.10.1 | **Result:** **"No known vulnerabilities found"**

### 3.3 RBAC Access Matrix
| Role | Action | Expected | Observed |
|------|--------|----------|----------|
| Customer (sam) | Access own dashboard | Allowed | Allowed |
| Customer (sam) | Access another ticket | Denied | Denied (redirect) |
| Customer (sam) | Access staff dashboard | Denied | Denied (redirect) |
| Unauthenticated | Access /tickets/ | Denied | Redirected to login |
| Staff (alice) | Access staff dashboard | Allowed | Allowed |

## 4. Performance & Recovery Testing

### 4.1 k6 Load Test
**Tool:** Grafana k6 v2.4.0 | **Script:** `performance-test.js`
| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| p95 Latency | **29.94 ms** | < 500 ms | Pass |
| Failure Rate | **0.00%** | < 1% | Pass |
| Total Requests | 300 | (60s run) | Complete |

**Command:** `k6 run performance-test.js`

### 4.2 Recovery Test (Member 2's Work)
**Test:** `tests/team/api/test_failure_recovery.py` | **Status:** Pass (30/30 API tests passed)

## 5. Defects Found & Root Cause Analysis

### Defect 1 (Major): Missing Security Headers
- **Severity:** High | **Priority:** High | **Status:** Open
- **5 Whys:** SecurityMiddleware not configured -> Django defaults conservative -> Production requires explicit opt-in -> Functionality prioritized -> No security checklist in CI.
- **Fishbone:** People (no champion), Process (no review), Technology (defaults), Environment (runserver), Management (no requirement).
- **CAPA:** Add `django-csp` or custom middleware. Add header-check test in CI.

### Defect 2 (Major): Sidebar Button Missing Accessible Name
- **Severity:** High (WCAG 2.1 Level A) | **Priority:** High | **Status:** Open
- **5 Whys:** Icon-only button without aria-label -> Developer assumed icon clear -> No accessibility review -> axe-core not in CI -> Accessibility post-dev checklist.
- **Fishbone:** People (awareness), Process (no review), Technology (icon-only), Environment (no automated test), Management (not in definition of done).
- **CAPA:** Add `aria-label="Toggle sidebar"`. Integrate axe-core in CI.

### Baaki 5 Defects (Simple Log)
| ID | Defect | Severity | Fix |
|----|--------|----------|-----|
| D3 | Color Contrast (Lighthouse) | Medium | Adjust CSS colors to WCAG AA |
| D4 | Heading Order (Lighthouse) | Medium | Follow h1->h2->h3 order |
| D5 | List Semantics (Lighthouse) | Medium | Lists only contain li |
| D6 | Missing Main Landmark (Lighthouse) | Medium | Wrap main content in main |
| D7 | robots.txt Information Leak (Nikto) | Low | Review and remove sensitive paths |

### Pareto Chart (By Category)
| Category | Count | Percentage |
|----------|-------|------------|
| Security (Nikto) | 2 | 29% |
| Accessibility (axe-core) | 1 | 14% |
| Accessibility (Lighthouse) | 4 | 57% |
| **Total** | **7** | **100%** |

**Interpretation:** 71% of defects are accessibility-related.

## 6. Execution Commands (Copy-Paste Ready)

### Setup (First Time Only)
~~~powershell
cd "D:\Semester 5\SQE\project\django-helpdesk\tests\team\e2e"
npm install
npx playwright install chromium
npm install -D @axe-core/playwright
npm install -D lighthouse chrome-launcher
~~~

### Run Tests (Every Time)
~~~powershell
# Start Django server first (Terminal 1)
cd "D:\Semester 5\SQE\project\django-helpdesk"
.\venv\Scripts\Activate.ps1
python manage.py runserver
~~~
~~~powershell
# Run Playwright tests (Terminal 2)
cd "D:\Semester 5\SQE\project\django-helpdesk\tests\team\e2e"
npx playwright test
~~~

### Security Scans
~~~powershell
# Nikto (Docker)
docker run --rm -v ${PWD}:/tmp ghcr.io/sullo/nikto -h http://host.docker.internal:8000/ -o /tmp/nikto-report.html -F html

# pip-audit
cd "D:\Semester 5\SQE\project\django-helpdesk"
.\venv\Scripts\Activate.ps1
pip-audit
~~~

### Performance Test (k6)
~~~powershell
# Start Django server first (Terminal 1)
cd "D:\Semester 5\SQE\project\django-helpdesk"
.\venv\Scripts\Activate.ps1
python manage.py runserver
~~~
~~~powershell
# Run k6 (Terminal 2)
cd "D:\Semester 5\SQE\project\django-helpdesk\tests\team\e2e"
k6 run performance-test.js
~~~

## 7. Evidence Files (What to Submit)
| Evidence | Location |
|----------|----------|
| Nikto Report | `nikto-report.html` |
| Playwright Test Files | `tests/` |
| Playwright Config | `playwright.config.ts` |
| k6 Script | `performance-test.js` |
| Auth State Files | `playwright/.auth/` |

## 8. Viva Preparation
1. **UC-05 (RBAC):** Why test customer isolation? (FR-04, FR-05). Result: All blocked.
2. **UC-06 (Keyboard):** Why keyboard navigation? (Accessibility). Result: All passed.
3. **axe-core:** Found `button-name` critical violation.
4. **Lighthouse:** Scores: 87/96/91 (homepage), 97/96/100 (login).
5. **Nikto:** Real findings: Missing headers, robots.txt. False positives: PHP/IIS.
6. **pip-audit:** No vulnerabilities.
7. **k6:** p95=29.94ms, 0% failures, 300 requests.
8. **Defects:** 7 total (2 security, 5 accessibility).
9. **RCA:** 5 Whys + Fishbone for 2 major defects.

## 9. AI-Use Disclosure
Generated with assistance of Antigravity (repo analysis) and DeepSeek Chat (guidance/code generation). All code reviewed and verified.

**End of Summary**
