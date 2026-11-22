# AI-Use Log: Member 1 (SE3002 SQE Final Project)

This running log documents all generative AI assistance used by **Member 1 (Code Quality, White-Box Unit Testing, Mutation Testing, CI Quality Gate)** in compliance with Section 7 (AI Use and Plagiarism) of the SE3002 project brief.

| Phase | Task Description | Files Created / Modified | Tool & Prompt Summary | Verification Command & Result |
| :--- | :--- | :--- | :--- | :--- |
| **Phase 0** | Workspace, specification, and cross-member audit | `context.md`, `docs/rtm.md` (read-only audit) | Antigravity: Comprehensive analysis of project brief, rubric allocations, Member 2/3 commits, and target business rules. | Read PDF and repo docs; verified SonarQube LTS running at `localhost:9000`; inspected remote branch `origin/member3`. Result: Complete numbered execution plan generated and approved. |
| **Phase 1** | Baseline hygiene, environment setup, and SonarQube cleanup | `.gitignore`<br>`sonar-project.properties`<br>`docs/ai_use_log_m1.md`<br>`pytest.ini` | Antigravity: Configured `.gitignore` for venv/scannerwork/PDF, added encoding and Python version properties to `sonar-project.properties`. Merged `origin/member3`. | `git merge origin/member3` (Clean fast-forward); `py -3.12 -m venv venv` created; pip install verified; `sonar-scanner.bat` executed with zero warnings (Task `AaIDxZXRI2Z5gquSY6Ui`). |
| **Phase 2** | Static analysis, CFG construction, and Cyclomatic Complexity reconciliation | `docs/phase2_static_cfg.md`<br>`docs/demo_and_screenshots_checklist_m1.md`<br>`docs/ai_use_log_m1.md` | Antigravity: Built complete CFG (ASCII + Mermaid) for `HelpdeskUser.has_full_access` ($V(G)=7$) and `get_and_set_ticket_status` ($V(G)=5$), calculated complexity across 3 formulas, and reconciled with SonarQube AST rules. | Python AST McCabe script: `has_full_access` $V(G)=7$, `src/helpdesk/user.py` total $V(G)=38$. Reconciled with SonarQube 9.9.8. Created viva live script and screenshots checklist. |

