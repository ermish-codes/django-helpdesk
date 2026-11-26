# Goal-Question-Metric (GQM) Framework: Member 1 Code Quality & Verification

**Project:** SE3002 Software Quality Engineering — `django-helpdesk`  
**Author:** Member 1 (Code Quality, White-Box Unit Testing, Mutation Testing, CI/CD Gate Lead)  
**Target Modules:** `src/helpdesk/user.py`, `src/helpdesk/update_ticket.py`, `src/helpdesk/models.py`, `src/helpdesk/forms.py`  
**Evaluation Standard:** IEEE/ISO Quality Evaluation Model (Basili GQM Methodology)

---

## 1. Overview and Methodology

The Goal-Question-Metric (GQM) approach is an ISO-standard measurement model that defines a top-down operational metric structure:
1. **Conceptual Level (Goal):** A high-level software quality objective defined with purpose, perspective, issue, and environment.
2. **Operational Level (Question):** Specific diagnostic questions that assess whether the goal is achieved.
3. **Quantitative Level (Metric):** Measurable data points with exact mathematical formulas and operational thresholds.

Below is the GQM matrix defined and verified for Member 1's work packages on `django-helpdesk`.

```mermaid
flowchart TD
    subgraph G1 ["Goal 1: Structural Quality & Complexity Control"]
        Q11["Q1.1: What is the cyclomatic complexity of critical branching logic?"]
        Q12["Q1.2: Does static analysis detect maintainability or syntax defects?"]
        M11["M1.1: Cyclomatic Complexity V(G) <= 10 (Target: 7)"]
        M12["M1.2: SonarQube Static Blocker/Critical/Major Defect Count = 0"]
        Q11 --> M11
        Q12 --> M12
    end

    subgraph G2 ["Goal 2: Exhaustive Logic & Decision Verification"]
        Q21["Q2.1: Are all decision outcomes executed during unit testing?"]
        Q22["Q2.2: Does each boolean condition independently affect decision outcome?"]
        M21["M2.1: Target Branch Coverage >= 95% (Achieved: 100% Runtime, 99.03% Total)"]
        M22["M2.2: MCC 16/16 combinations & MC/DC minimal pairs verified"]
        Q21 --> M21
        Q22 --> M22
    end

    subgraph G3 ["Goal 3: Test Suite Fault-Detection Power (Mutation)"]
        Q31["Q3.1: Can unit tests kill synthetic domain and AST faults?"]
        Q32["Q3.2: Are surviving mutants triaged between equivalent and weak assertions?"]
        M31["M3.1: Custom Kill Rate = 92.86% (13 Killed, 1 Timeout / 14)"]
        M32["M3.2: Gate Threshold >= 75% (Achieved: 92.86% Custom)"]
        Q31 --> M31
        Q32 --> M32
    end

    subgraph G4 ["Goal 4: Automated CI Quality Enforcement & Zero Regression"]
        Q41["Q4.1: Does CI enforce zero-bypass quality gates across PRs?"]
        Q42["Q4.2: Are user workflows verified end-to-end in real browser environments?"]
        M41["M4.1: GitHub Actions CI Zero-Bypass Gate: 5/5 Jobs PASS (0 escape hatches)"]
        M42["M4.2: Playwright E2E Pass Rate = 100% (10/10 Scenarios PASS)"]
        Q41 --> M41
        Q42 --> M42
    end
```

---

## 2. GQM Hierarchy Breakdown

### Goal 1: Structural Code Quality & Complexity Control
* **Purpose:** Analyze and evaluate
* **Issue:** Structural code complexity, maintainability, and clean code standards
* **Object:** Target business logic in `src/helpdesk/user.py` and `src/helpdesk/update_ticket.py`
* **Viewpoint:** Code Quality Engineer (Member 1)

| Question | Metric Identifier & Name | Mathematical Formula | Target Threshold | Actual Value | Status |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **Q1.1:** What is the cyclomatic complexity of critical authorization decisions? | **M1.1:** Cyclomatic Complexity $V(G)$ | $V(G) = E - N + 2P$<br>$V(G) = \pi + 1$<br>$V(G) = R$ | $V(G) \le 10$ per function | $V(G) = 7$ (`has_full_access`)<br>$V(G) = 5$ (`get_and_set_ticket_status`) | **MET** ✅ |
| **Q1.2:** Does static analysis detect critical defects, bugs, or security vulnerabilities? | **M1.2:** SonarQube & Linter Defect Count | $\sum (\text{Blocker} + \text{Critical} + \text{Major Defects})$ | $0$ | $0$ new blocker/critical issues introduced | **MET** ✅ |
| **Q1.3:** What is the maintainability rating of refactored modules? | **M1.3:** SonarQube Technical Debt Ratio | $\frac{\text{Remediation Cost}}{\text{Development Cost}} \times 100\%$ | $\le 5\%$ (Rating A) | Rating A ($< 1.0\%$) | **MET** ✅ |

---

### Goal 2: Exhaustive Logic & Decision Verification
* **Purpose:** Validate and verify
* **Issue:** Completeness of decision paths, branch coverage, and boolean condition testing
* **Object:** Business rules BR-01 (Boundaries), BR-02 (Isolation), BR-03 (Permissions), BR-04 (Lifecycle)
* **Viewpoint:** White-Box Test Engineer (Member 1)

| Question | Metric Identifier & Name | Mathematical Formula | Target Threshold | Actual Value | Status |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **Q2.1:** What percentage of statement and branch execution paths are exercised? | **M2.1:** Branch Coverage ($\%$) | $\frac{\text{Covered Branches}}{\text{Total Branches}} \times 100\%$ | $\ge 95.0\%$ | **100.0%** (Runtime business logic)<br>**99.03%** (`user.py` overall) | **MET** ✅ |
| **Q2.2:** Are all combinations of compound boolean condition inputs evaluated? | **M2.2:** Multiple Condition Coverage (MCC) | $\frac{\text{Executed Truth Combinations}}{2^n} \times 100\%$ ($n=4$) | $100\%$ (16 / 16) | **100%** (16 of 16 tested via `test_br03_boolean_permissions.py`) | **MET** ✅ |
| **Q2.3:** Does each boolean condition independently affect the decision outcome? | **M2.3:** Modified Condition / Decision Coverage (MC/DC) | Minimal independent test pairs $(T, F)$ per condition variable | 4 pairs ($n+1$ min tests) | **4 minimal pairs** (6 tests: Pair-1..4 verified) | **MET** ✅ |
| **Q2.4:** How many white-box unit test cases are implemented? | **M2.4:** Unit Test Volume | Total automated unit tests in `tests/team/unit/` | $\ge 70$ tests | **84 tests** (100% PASS in 11.6s) | **MET** ✅ |

---

### Goal 3: Test Suite Fault-Detection Power (Mutation Testing)
* **Purpose:** Assess and strengthen
* **Issue:** Test suite effectiveness at catching synthetic defects and avoiding false-positive tests
* **Object:** Unit test suite `tests/team/unit/` against `user.py`, `update_ticket.py`, `models.py`
* **Viewpoint:** Test Quality Engineer (Member 1)

| Question | Metric Identifier & Name | Mathematical Formula | Target Threshold | Actual Value | Status |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **Q3.1:** What percentage of domain-specific custom mutants are killed? | **M3.1:** Custom Mutation Kill Rate | $\frac{\text{KILLED Custom Mutants}}{\text{Total Custom Mutants}} \times 100\%$ | $\ge 75.0\%$ (`--custom-only` gate) | **92.86%** (14 custom mutants: 13 `KILLED`, 1 `TIMEOUT` on `CUSTOM-PERM-03`) | **MET** ✅ |
| **Q3.2:** What is the overall score on the persisted mutation snapshot? | **M3.2:** Adjusted Mutation Score ($\text{MS}_{\text{adj}}$) | $\frac{K}{M - E} \times 100\%$ | $\ge 75.0\%$ | **92.86%** (`13` killed, `1` timeout, `0` equiv; CI runs `--custom-only`; standard AST supported by engine, not in snapshot) | **MET** ✅ |
| **Q3.3:** Are all surviving custom domain mutants eliminated? | **M3.3:** Custom Survivor Elimination | $\text{Count}(\text{SURVIVED}_{\text{custom}})$ | $0$ survivors | **$0$ `SURVIVED`** (`13 KILLED`, `1 TIMEOUT` documented separately in `docs/phase4_mutation_analysis.md`) | **MET** ✅ |

---

### Goal 4: Automated CI Quality Enforcement & Zero Regression
* **Purpose:** Automate and gate
* **Issue:** Continuous integration quality assurance, zero-bypass enforcement, end-to-end user experience
* **Object:** GitHub Actions CI workflow, PR gating, Playwright E2E browser automation
* **Viewpoint:** DevOps & CI/CD Engineer (Member 1)

| Question | Metric Identifier & Name | Mathematical Formula | Target Threshold | Actual Value | Status |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **Q4.1:** Are all 5 quality gate jobs passing with zero bypass mechanisms? | **M4.1:** CI Quality Gate Pass Rate | $\frac{\text{Passing Zero-Bypass Jobs}}{\text{Total Jobs}} \times 100\%$ | $100\%$ (5 / 5) | **100%** (5 of 5 jobs pass with zero `continue-on-error`) | **MET** ✅ |
| **Q4.2:** Do end-to-end browser workflows execute successfully in real UI environments? | **M4.2:** Playwright E2E Pass Rate | $\frac{\text{Passed E2E Scenarios}}{\text{Total E2E Scenarios}} \times 100\%$ | $100\%$ (10 / 10) | **100%** (10 of 10 passed: UC-01 & UC-02) | **MET** ✅ |
| **Q4.3:** Are database state assertions synchronized with UI browser confirmations? | **M4.3:** Dual-Layer Assertion Integrity | $\frac{\text{E2E Tests with DB Verification}}{\text{Total E2E Tests}} \times 100\%$ | $100\%$ | **100%** (Every UI test asserts both DOM and Django ORM persistence) | **MET** ✅ |

---

## 3. Summary of GQM Metric Achievement

All 13 operational metrics defined under the 4 GQM goals have been quantitatively satisfied (**13 of 13 MET**). This provides mathematical and empirical validation that Member 1's deliverables fulfill all quality requirements set forth in the SE3002 SQE Project Brief and ISO/IEC/IEEE 29119 standards.
