# Three-Point Effort Estimation (PERT): SQE Test Areas

This document outlines the three-point effort estimation (PERT) for the Software Quality Engineering test engineering work packages on `django-helpdesk`. Effort is estimated in person-hours across three scenarios:
- **Optimistic ($O$):** Best-case execution with zero blockers or environmental drift.
- **Most Likely ($M$):** Realistic effort under typical development and debugging conditions.
- **Pessimistic ($P$):** Worst-case effort accounting for architectural constraints, upstream defects, and tooling setup challenges.
- **Expected Effort ($E$):** Calculated using the standard PERT weighted average formula:
  $$E = \frac{O + 4M + P}{6}$$

---

## 1. Estimation Table

| Area | O (hrs) | M (hrs) | P (hrs) | Expected E (hrs) | Actual (hrs) | Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **1. Baseline setup and test basis** (Member 2 share) | 2.0 | 4.0 | 6.0 | **4.0** | TBD | Environment setup, Python 3.14 venv, upstream commit verification, and initial defect discovery. |
| **2. OpenAPI spec authoring** | 2.0 | 3.5 | 6.0 | **3.7** | TBD | Authoring OpenAPI 3.0.3 YAML covering 6 core endpoints, request/response models, and error schemas. |
| **3. EP/BVA data generator** | 2.0 | 3.0 | 5.0 | **3.2** | TBD | Scripting PyYAML schema constraint extractor and generating Equivalence Partitioning & Boundary Value datasets. |
| **4. API integration tests** (26 test cases) | 4.0 | 6.0 | 10.0 | **6.3** | TBD | Pytest + requests test suite covering RBAC, creation-time constraints, BVA input validation, and known defects. |
| **5. Failure and recovery test** | 2.0 | 3.5 | 6.0 | **3.7** | TBD | Designing controlled mid-write failure via SQLite lock and unittest.mock, verifying atomicity and recovery retry. |
| **6. Test management documents** (Test Plan, Risk Register, RTM, Estimation) | 3.0 | 4.5 | 7.0 | **4.7** | TBD | Authoring IEEE 829 test plan, product/project risk assessment table, requirements traceability matrix, and estimates. |
| **7. Use cases UC-01 and UC-02** (spec + Playwright) | 4.0 | 6.0 | 9.0 | **6.2** | TBD | Documenting use cases and authoring Playwright E2E browser automation scripts for public & staff workflows. |
| **8. Viva preparation and walkthrough** | 3.0 | 5.0 | 8.0 | **5.2** | TBD | Demonstration rehearsal, test evidence packaging, slide preparation, and Q&A defense walkthrough. |
| **Total Project Effort** | **22.0** | **35.5** | **57.0** | **36.8** | **TBD** | Aggregated test engineering commitment across all deliverables. |

---

## 2. Variance Analysis and Post-Project Review

At the conclusion of the project lifecycle, actual recorded hours spent across each work package will be logged in the "Actual (hrs)" column. A post-mortem variance analysis will be conducted to evaluate estimation precision using the formula $\text{Variance} = \frac{\text{Actual} - E}{E} \times 100\%$. Deviations will be evaluated to determine whether discrepancies arose from specification ambiguities, upstream framework behaviors (such as multi-process test isolation or SQLite locking mechanisms), or test maintenance overhead. These findings will be summarized in the final SQE evaluation report to inform future test estimation models.
