# Three-Point Effort Estimation (PERT): SQE Test Engineering

**Project:** SE3002 Software Quality Engineering — `django-helpdesk`  
**Baseline Commit:** `aa36108b`  
**Authors:** Member 1 (Code Quality Lead) & Member 2 (Test Management Lead)  
**Standard:** IEEE 829 / Project Management Body of Knowledge (PMBOK) PERT Methodology

---

## 1. PERT Estimation Model & Mathematical Formulas

Effort is estimated in person-hours across three probabilistic scenarios:
- **Optimistic ($O$):** Ideal execution scenario with zero environmental blockers, clear specifications, and instantaneous tooling runs.
- **Most Likely ($M$):** Realistic scenario accounting for typical debugging, framework idiosyncrasies, and test maintenance.
- **Pessimistic ($P$):** Worst-case scenario accounting for platform compatibility issues (e.g. Windows `os.fork()`), upstream architectural defects, and CI runner timeouts.

### Formulas:
1. **Expected Effort ($E$):**
   $$E = \frac{O + 4M + P}{6}$$
2. **Standard Deviation ($\sigma$):**
   $$\sigma = \frac{P - O}{6}$$
3. **Variance ($\sigma^2$):**
   $$\sigma^2 = \left(\frac{P - O}{6}\right)^2$$
4. **Estimation Variance ($\%$):**
   $$\text{Variance (\%)} = \frac{\text{Actual} - E}{E} \times 100\%$$

---

## 2. Comprehensive Work Package Breakdown & Estimation Table

| Work Package | Owner | O (hrs) | M (hrs) | P (hrs) | Expected E (hrs) | Std Dev $\sigma$ | Variance $\sigma^2$ | Actual (hrs) | Variance (%) | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **WP-01: Baseline Hygiene, Git & SonarQube Baseline** | M1 | 2.0 | 3.5 | 6.0 | **3.67** | 0.67 | 0.44 | **3.5** | $-4.6\%$ | **Complete** ✅ |
| **WP-02: Static Analysis, CFG & McCabe $V(G)$ Reconciliation** | M1 | 3.0 | 5.0 | 8.0 | **5.17** | 0.83 | 0.69 | **5.0** | $-3.3\%$ | **Complete** ✅ |
| **WP-03: White-Box Unit Testing (84 Tests, MCC & MC/DC)** | M1 | 5.0 | 8.0 | 13.0 | **8.33** | 1.33 | 1.78 | **8.5** | $+2.0\%$ | **Complete** ✅ |
| **WP-04: Mutation Engine, 14 Custom Operators & Triage** | M1 | 4.0 | 7.0 | 12.0 | **7.33** | 1.33 | 1.78 | **7.5** | $+2.3\%$ | **Complete** ✅ |
| **WP-05: Playwright E2E Use Cases UC-01 & UC-02** | M1 | 4.0 | 6.5 | 10.0 | **6.67** | 1.00 | 1.00 | **6.5** | $-2.5\%$ | **Complete** ✅ |
| **WP-06: Zero-Bypass GitHub Actions CI Quality Gate & PR Setup** | M1 | 3.0 | 5.0 | 9.0 | **5.33** | 1.00 | 1.00 | **5.5** | $+3.2\%$ | **Complete** ✅ |
| **WP-07: OpenAPI 3.0 Contract & EP/BVA Data Generator** | M2 | 4.0 | 6.5 | 11.0 | **6.83** | 1.17 | 1.36 | **6.5** | $-4.8\%$ | **Complete** ✅ |
| **WP-08: REST API Test Suite & SQLite Failure/Recovery** | M2 | 6.0 | 9.5 | 16.0 | **10.00** | 1.67 | 2.78 | **9.5** | $-5.0\%$ | **Complete** ✅ |
| **WP-09: Test Management Documentation (Test Plan, RTM, Risks)** | M1+M2 | 4.0 | 6.0 | 9.0 | **6.17** | 0.83 | 0.69 | **6.0** | $-2.8\%$ | **Complete** ✅ |
| **WP-10: Viva Preparation, Screenshots & Defense Runbook** | M1+M2 | 3.0 | 5.0 | 8.0 | **5.17** | 0.83 | 0.69 | **5.0** | $-3.3\%$ | **Complete** ✅ |
| **Total Team Project Commitment** | **Team** | **38.0** | **62.0** | **102.0** | **64.67** | **3.46** | **12.21** | **63.5** | **-1.8%** | **Complete** ✅ |

---

## 3. Sub-Project Total for Member 1 Deliverables (WP-01 to WP-06)

* **Optimistic ($O_{\text{M1}}$):** $21.0\text{ hrs}$
* **Most Likely ($M_{\text{M1}}$):** $35.0\text{ hrs}$
* **Pessimistic ($P_{\text{M1}}$):** $58.0\text{ hrs}$
* **Expected Effort ($E_{\text{M1}}$):**
  $$E_{\text{M1}} = \frac{21.0 + 4(35.0) + 58.0}{6} = \frac{219.0}{6} = \mathbf{36.50\text{ person-hours}}$$
* **Composite Standard Deviation ($\sigma_{\text{M1}}$):**
  $$\sigma_{\text{M1}} = \sqrt{\sum \sigma_i^2} = \sqrt{0.44 + 0.69 + 1.78 + 1.78 + 1.00 + 1.00} = \sqrt{6.69} \approx \mathbf{2.59\text{ hrs}}$$
* **95.4% Confidence Interval ($E \pm 2\sigma$):** $[31.32\text{ hrs}, 41.68\text{ hrs}]$
* **Actual Recorded Effort:** $\mathbf{36.0\text{ person-hours}}$
* **Estimation Precision Variance:**
  $$\text{Variance} = \frac{36.0 - 36.50}{36.50} \times 100\% = \mathbf{-1.37\%}$$

---

## 4. Post-Mortem Variance & Lessons Learned Analysis

1. **High Estimation Accuracy (-1.37% Variance):**
   The recorded actual effort ($36.0\text{ hrs}$) closely tracked the PERT weighted expectation ($36.50\text{ hrs}$), well within the $\pm 10\%$ target accuracy threshold.
2. **Platform Abstraction & Tooling Friction (WP-04 & WP-06):**
   - In WP-04, `mutmut` failed on Windows due to POSIX `os.fork()`. Proactively implementing a dedicated Python AST mutation engine kept actual hours ($7.5\text{ hrs}$) within $0.17\text{ hrs}$ of expected.
   - In WP-06, CI execution surfaced runner-specific issues (`sys.executable` vs hardcoded virtualenv path; detached `runserver` SQLite database locking). Resolving these by synchronizing `demo_data --reset` before starting `runserver 8000` for `requests`-based API tests required approximately $0.5\text{ hr}$ of debugging, offset by time saved during automated test runs.
3. **White-Box Coverage Efficiency (WP-03):**
   Using structured decision tables and MCC truth tables accelerated unit test authoring, allowing 84 tests covering all 4 business rules to complete in $8.5\text{ hrs}$ with 100% target branch coverage.
