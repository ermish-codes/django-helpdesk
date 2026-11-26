# Risk Register: django-helpdesk SQE Project

**Project:** SE3002 Software Quality Engineering — `django-helpdesk`  
**Authors:** Member 1 (Code Quality Lead) & Member 2 (Test Management Lead)  
**Evaluation Standard:** ISO 31000 / IEEE 829 Risk Management Framework  
**Risk Scoring:** Likelihood ($1–5$) $\times$ Impact ($1–5$) $\to$ Overall Score ($1–25$):  
- **Low Risk:** $1–6$  
- **Medium Risk:** $7–14$  
- **High Risk:** $15–25$

---

## 1. Comprehensive Product & Project Risk Register

| ID | Risk Description | Type | Likelihood (1-5) | Impact (1-5) | Orig Score | Orig Level | Mitigation Strategy & Verification Technique | Residual L | Residual I | Residual Score | Residual Level |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :---: |
| **PR-01** | REST API bypasses state machine (`CLOSED -> OPEN` permitted via PATCH) | Product | 5 | 4 | 20 | **High** | DEF-01 documented with 5-Whys RCA and CAPA; automated API test `test_defect_api_bypasses_state_machine` anchors bug. | 2 | 4 | **8** | **Medium** |
| **PR-02** | Customer cannot create ticket via REST API (`POST /api/tickets/` returns 403) | Product | 4 | 3 | 12 | **Medium** | Upstream limitation TB-01 documented; Playwright E2E UC-01 verifies public web form submission; API tests assert 403. | 2 | 3 | **6** | **Low** |
| **PR-03** | Missing `FollowUp` audit trail on API status change via `PATCH` | Product | 5 | 3 | 15 | **High** | DEF-02 documented with 5-Whys RCA; automated regression test anchors `delta == 0` until upstream fix. | 2 | 3 | **6** | **Low** |
| **PR-04** | Priority boundary accepts invalid values ($< 1$ or $> 5$) | Product | 2 | 4 | 8 | **Medium** | 12 white-box BVA unit tests (`test_br01_boundaries.py`) + API BVA tests enforce strict rejection for values $\le 0$ or $\ge 6$. | 1 | 3 | **3** | **Low** |
| **PR-05** | Title length validation bypass (empty string or string $> 200$ chars) | Product | 2 | 3 | 6 | **Low** | BVA unit tests and Playwright E1 test enforce empty string rejection; model `save()` strictly truncates at 200 chars. | 1 | 2 | **2** | **Low** |
| **PR-06** | Customer can access other users' tickets or queues via API or query | Product | 3 | 5 | 15 | **High** | White-box unit tests (`test_br02_initial_state_isolation.py`) and API tests verify `accessible_tickets_q` customer isolation. | 1 | 4 | **4** | **Low** |
| **PR-07** | Mutation testing reveals weak or false-positive assertions in test suite | Product | 4 | 3 | 12 | **Medium** | AST mutation engine (`mutation_engine.py`) with 14 custom operators executed (`--custom-only`): 14 custom mutants (13 KILLED, 1 TIMEOUT on `CUSTOM-PERM-03`) = 92.86% custom kill rate. Standard mutant generation supported by engine but not in current evidence snapshot. | 1 | 3 | **3** | **Low** |
| **PR-08** | SonarQube code quality and test coverage fall below project gate threshold | Product | 3 | 3 | 9 | **Medium** | SonarScanner LTS 9.9.8 integrated; baseline 0.0% elevated to 31.4% overall (+1,782 lines covered, 100% on `user.py`); 0 new bugs. | 1 | 3 | **3** | **Low** |
| **PR-09** | McCabe Cyclomatic Complexity hotspots in authorization branching logic | Product | 4 | 4 | 16 | **High** | CFG constructed for `has_full_access` ($V(G)=7$) and `get_and_set_ticket_status` ($V(G)=5$); 100% branch coverage and MCC/MCDC achieved. | 1 | 3 | **3** | **Low** |
| **PR-10** | Untested runtime decision branches in multi-condition predicates | Product | 4 | 4 | 16 | **High** | Full 16-row MCC truth table and minimal MC/DC test pairs implemented in `test_br03_boolean_permissions.py` (100% target branch coverage). | 1 | 3 | **3** | **Low** |
| **PR-11** | E2E browser timing drift and element selector collisions | Product | 4 | 3 | 12 | **Medium** | Self-contained `pytest-django` `live_server` with Playwright auto-wait, explicit button role selectors, and dual-layer ORM DB assertions. | 1 | 2 | **2** | **Low** |
| **PR-12** | Split-brain SQLite database locking and CI runner background server contention | Product | 4 | 4 | 16 | **High** | API tests use `requests` library against live Django server on `localhost:8000` (with `HELPDESK_STAFF_PASS`/`HELPDESK_CUSTOMER_PASS` env vars); CI synchronizes `demo_data --reset` before server boot. | 1 | 3 | **3** | **Low** |
| **PJ-01** | Team member becomes unavailable during project viva or evaluation week | Project | 2 | 4 | 8 | **Medium** | Cross-training across modules; modular phase reports (`phase2_static_cfg.md`–`phase6_ci_quality_gate.md`), shared RTM, and live demo runbooks. | 1 | 3 | **3** | **Low** |
| **PJ-02** | CI pipeline fails on main branch immediately prior to submission | Project | 3 | 5 | 15 | **High** | Strict GitHub branch protection; zero-bypass 5-job quality gate workflow; local dry-run verification script. | 1 | 4 | **4** | **Low** |

---

## 2. Risk Evaluation & Residual Risk Summary

```mermaid
xychart-beta
    title "Original Risk Score vs Mitigated Residual Risk Score"
    x-axis ["PR-01", "PR-02", "PR-03", "PR-04", "PR-05", "PR-06", "PR-07", "PR-08", "PR-09", "PR-10", "PR-11", "PR-12", "PJ-01", "PJ-02"]
    y-axis "Risk Score (1-25)" 0 --> 25
    bar [20, 12, 15, 8, 6, 15, 12, 9, 16, 16, 12, 16, 8, 15]
    line [8, 6, 6, 3, 2, 4, 3, 3, 3, 3, 2, 3, 3, 4]
```

* **Total Pre-Mitigation Risk Exposure:** $\sum \text{Orig Scores} = 180$ (out of 350 max). Average Score: **12.86** (**Medium**).
* **Total Post-Mitigation Residual Risk:** $\sum \text{Residual Scores} = 53$ (out of 350 max). Average Score: **3.79** (**Low**).
* **Risk Reduction Efficiency:** $\frac{180 - 53}{180} \times 100\% = \mathbf{70.56\%}$ reduction in total risk exposure.
* **Overall Residual Risk Verdict:** **LOW (53 / 350)** $\le 100$ threshold $\to$ **ACCEPTED FOR RELEASE**.
