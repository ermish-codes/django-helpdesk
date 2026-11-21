# Member 3 — Complete Work Summary (Usability, Accessibility, Security, Performance)

**Role:** Member 3 — Browser E2E, Usability, Accessibility, Defensive Security, Performance
**System Under Test:** django-helpdesk (Ticket Management Module)
**Branch:** member3
**Date:** 21 November 2026

---

## 1. Scope & Use Cases

### UC-05: Unauthorized Access & Customer Isolation (RBAC Check)
- **Main Flow:** Customer accesses own tickets → Attempts to access another customer's ticket → Blocked (403/404/redirect) → Attempts to access staff dashboard → Blocked.
- **Traces to:** FR-04 (Customer ticket isolation), FR-05 (RBAC multi-condition guard)

### UC-06: Keyboard-Only Ticket Submission (Accessibility Flow)
- **Main Flow:** Navigate form using only `Tab` key → Fill all fields → Submit → Confirmation displayed.
- **Traces to:** FR-01 (Ticket submission), Accessibility Requirements (Keyboard Nav)

---

## 2. Playwright E2E Test Results

### 2.1 UC-05: RBAC Tests (`tests/rbac.spec.ts`)
| Test | Result |
|------|--------|
| Customer (sam) can access own dashboard | ✅ Pass |
| Customer (sam) CANNOT access another customer ticket | ✅ Pass |
| Customer (sam) CANNOT access staff dashboard | ✅ Pass |
| Unauthenticated user CANNOT access /tickets/ | ✅ Pass |

**Command:** `npx playwright test rbac.spec.ts` | **Result:** 6/6 Passed

### 2.2 UC-06: Keyboard Navigation Tests (`tests/keyboard.spec.ts`)
| Test | Result |
|------|--------|
| Customer can submit a ticket using keyboard navigation only | ✅ Pass |
| Form fields have proper labels for screen readers | ✅ Pass |
| Validation error is shown for empty title | ✅ Pass |

**Command:** `npx playwright test keyboard.spec.ts` | **Result:** 5/5 Passed

### 2.3 Accessibility Audit (axe-core) (`tests/accessibility.spec.ts`)
| Page | Critical Violations | Result |
|------|---------------------|--------|
| Homepage | 1 | ⚠️ Documented |
| Ticket Form | 1 | ⚠️ Documented |
| Login Page | 0 | ✅ Clean |

**Defect Found:** `button-name` — Sidebar toggle button (`#sidebarToggle`) has no discernible text.

**Command:** `npx playwright test accessibility.spec.ts` | **Result:** 5/5 Passed

### 2.4 Lighthouse Audit (`tests/lighthouse.spec.ts`)
| Page | Accessibility | Best Practices | SEO |
|------|--------------|----------------|-----|
| Homepage | 87 | 96 | 91 |
| Login | 97 | 96 | 100 |

**Command:** `npx playwright test lighthouse.spec.ts` | **Result:** 4/4 Passed

---

## 3. Defensive Security Assessment

### 3.1 Nikto Passive Scan
**Tool:** Nikto v2.5.0 | **Evidence:** `nikto-report.html`
**Real Findings:**
1. Missing Security Headers (CSP, HSTS, Permissions-Policy)
2. `robots.txt` Information Leak (17 entries)
*(Hundreds of PHP/IIS findings are false positives — not applicable to Python/Django).*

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

---

## 4. Performance & Recovery Testing

### 4.1 k6 Load Test
**Tool:** Grafana k6 v2.4.0 | **Script:** `performance-test.js`
| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| p95 Latency | **29.94 ms** | < 500 ms | ✅ Pass |
| Failure Rate | **0.00%** | < 1% | ✅ Pass |
| Total Requests | 300 | (60s run) | ✅ Complete |

**Command:** `k6 run performance-test.js`

### 4.2 Recovery Test (Member 2's Work)
**Test:** `tests/team/api/test_failure_recovery.py` | **Status:** ✅ Pass (30/30 API tests passed)

---

## 5. Defects Found & How to Log Them

### Defect 1: Missing Security Headers (Nikto)
- **Severity:** High | **Where to Log:** GitHub Issues → `defect`, `security`
- **Title:** "Missing Security Headers: CSP, HSTS, Permissions-Policy"
- **Fix:** Add middleware to set these headers.

### Defect 2: Accessibility — Button Missing Discernible Text (axe-core)
- **Severity:** High (WCAG 2.1 Level A) | **Where to Log:** GitHub Issues → `defect`, `accessibility`
- **Title:** "Sidebar Toggle Button Missing Accessible Name"
- **Fix:** Add `aria-label="Toggle sidebar"` to the button.

### Defect 3: Accessibility — Color Contrast (Lighthouse)
- **Severity:** Medium | **Fix:** Adjust CSS colors to meet WCAG AA contrast ratio.

### Defect 4: Heading Order (Lighthouse)
- **Severity:** Medium | **Fix:** Ensure headings follow `<h1>` → `<h2>` → `<h3>` order.

### Defect 5: List Semantics (Lighthouse)
- **Severity:** Medium | **Fix:** Ensure lists only contain `<li>` elements.

### Defect 6: Missing Main Landmark (Lighthouse)
- **Severity:** Medium | **Fix:** Wrap main content in `<main>` element.

### Defect 7: robots.txt Information Leak (Nikto)
- **Severity:** Low | **Fix:** Review `robots.txt` and remove sensitive paths.

---

## 6. Commands to Reproduce All Tests

| Test | Command |
|------|---------|
| Playwright (all) | `npx playwright test` |
| UC-05 RBAC | `npx playwright test rbac.spec.ts` |
| UC-06 Keyboard | `npx playwright test keyboard.spec.ts` |
| Accessibility (axe) | `npx playwright test accessibility.spec.ts` |
| Lighthouse | `npx playwright test lighthouse.spec.ts` |
| Nikto (Docker) | `docker run --rm -v ${PWD}:/tmp ghcr.io/sullo/nikto -h http://host.docker.internal:8000/ -o /tmp/nikto-report.html -F html` |
| pip-audit | `pip-audit` |
| k6 Performance | `k6 run performance-test.js` |

---

## 7. Evidence Files (What to Submit)

| Evidence | Location |
|----------|----------|
| Nikto Report | `nikto-report.html` |
| Test Files | `tests/` |
| Config | `playwright.config.ts` |
| k6 Script | `performance-test.js` |

---

## 8. Viva Preparation (Key Points to Remember)

1. **UC-05 (RBAC):** Why test customer isolation? (FR-04, FR-05). Result: All blocked.
2. **UC-06 (Keyboard):** Why keyboard navigation? (Accessibility). Result: All passed.
3. **axe-core:** Found `button-name` critical violation. Fix: Add `aria-label`.
4. **Lighthouse:** Scores: 87/96/91 (homepage), 97/96/100 (login).
5. **Nikto:** Real findings: Missing security headers, robots.txt. False positives: PHP/IIS.
6. **pip-audit:** No vulnerabilities.
7. **k6:** p95=29.94ms, 0% failures, 300 requests.
8. **Defects:** 7 total (2 security, 5 accessibility).

---

## 9. AI-Use Disclosure

This work was completed with the assistance of:
- **Antigravity (AI coding agent):** Used for repository analysis and defect identification.
- **DeepSeek Chat (AI assistant):** Used for step-by-step guidance, test code generation, and documentation.

All AI-generated code was reviewed, understood, and verified by the team member.

---

**End of Summary**
