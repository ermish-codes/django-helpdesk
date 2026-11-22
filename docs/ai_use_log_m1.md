# AI-Use Log: Member 1 (SE3002 SQE Final Project)

This running log documents all generative AI assistance used by **Member 1 (Code Quality, White-Box Unit Testing, Mutation Testing, CI Quality Gate)** in compliance with Section 7 (AI Use and Plagiarism) of the SE3002 project brief.

| Phase | Task Description | Files Created / Modified | Tool & Prompt Summary | Verification Command & Result |
| :--- | :--- | :--- | :--- | :--- |
| **Phase 0** | Workspace, specification, and cross-member audit | `context.md`, `docs/rtm.md` (read-only audit) | Antigravity: Comprehensive analysis of project brief, rubric allocations, Member 2/3 commits, and target business rules. | Read PDF and repo docs; verified SonarQube LTS running at `localhost:9000`; inspected remote branch `origin/member3`. Result: Complete numbered execution plan generated and approved. |
| **Phase 1** | Baseline hygiene, environment setup, and SonarQube cleanup | `.gitignore`<br>`sonar-project.properties`<br>`docs/ai_use_log_m1.md` | Antigravity: Configured `.gitignore` for venv/scannerwork/PDF, added encoding and Python version properties to `sonar-project.properties`. Merged `origin/member3`. | `git merge origin/member3` (Clean fast-forward); `py -3.12 -m venv venv` created; pip install underway; `sonar-scanner.bat` executed with zero warnings. |
