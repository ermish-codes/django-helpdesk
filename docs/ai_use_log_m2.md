# AI Use Log — Member 2 (API Testing + Test Management + UC-03/UC-04)

This running log documents all generative AI assistance used by **Member 2 (OpenAPI Contract, Test Data Generation, REST API & Recovery Integration Testing, UC-03/UC-04 Playwright Automation, and Test Management)** in compliance with Section 7 (AI Use and Plagiarism) of the SE3002 project brief.

| # | Date | Tool | Purpose | Prompts Used | Output Generated | Human Check / Change |
|---|---|---|---|---|---|---|
| 1 | Session 1 | Antigravity + ChatGPT | OpenAPI spec authoring | "Document django-helpdesk ticket endpoints per OpenAPI 3.0..." | `tests/team/openapi.yaml` skeleton | Verified endpoints against Django URLs/serializers; fixed 4 mismatches (description optional, PUT/DELETE, `/api/users/`, search param) |
| 2 | Session 1 | Antigravity | Test data generator | "Read OpenAPI spec, emit EP + 3-point BVA to JSON..." | `tests/team/datagen/generate_test_data.py` | Verified priority 1–5 and title 1–200 BVA + EP classes; confirmed generator output consumed by API tests |
| 3 | Session 2 | Antigravity | API test suite | "Write pytest+requests tests for FR-01..FR-08..." | `tests/team/api/test_ticket_api.py` (29 tests) | Manually verified each test's assertions and rule coverage; added missing tests (idempotency, queue rejection, cross-workflow) |
| 4 | Session 2 | Antigravity | Failure & recovery test | "Simulate mid-write DB failure and verify atomicity..." | `tests/team/api/test_failure_recovery.py` | Verified SQLite exclusive lock mechanism (`BEGIN EXCLUSIVE` + mock `OperationalError`) and no-corruption assertion |
| 5 | Session 3 | Antigravity | Defect RCA | "Write 5-Whys + fishbone + CAPA for DEF-01, DEF-02..." | `docs/defect_log.md` RCA sections | Read source (`api.py`, `serializers.py`, `update_ticket.py`, `models.py`) to confirm root causes; corrected prompts to reference exact code paths |
| 6 | Session 3 | Antigravity | Test Completion Report | "Generate comprehensive TCR per ISO 29119-3..." | `docs/test_completion_report.md` | Verified all sections, updated release decision HOLD→RELEASE WITH MONITORING based on verified integration evidence |
| 7 | Session 4 | Antigravity | UC-03/UC-04 Playwright tests | "Write UC-03 (customer isolation) and UC-04 (staff triage) Playwright tests..." | `tests/team/e2e/tests/uc03_customer_isolation.spec.ts`, `uc04_staff_dashboard_rbac.spec.ts` | Verified flow coverage against `use_cases.md`; fixed staff admin assertion (`alice` `is_staff=True`) |
| 8 | Session 4 | Antigravity | OpenAPI spec fixes | "Fix 4 mismatches: description required, PUT/DELETE, search param, /api/users/" | `tests/team/openapi.yaml` | Confirmed datagen output remained consistent after spec update |
| 9 | Session 5 | Antigravity | Estimation actuals | "Populate actual hours and compute variance analysis" | `docs/estimation.md` | Verified PERT variance computation (WP-01–WP-10, approximately 63.5h total vs 64.67h expected) |

## Prompts Kept In

Raw prompt transcripts archived in local session log (not committed to repo for brevity). Full disclosure in this table is per SE3002 AI-use policy.

## AI Tools Used

- **Antigravity** (Gemini-based agentic coding tool) — primary tool for code generation, doc drafting, and repo inspection
- **ChatGPT / DeepSeek** — guidance on SQE theory and test strategy discussion
- **No undisclosed AI use** — every generated artifact was reviewed, modified, and verified by Member 2 before commit

## What Was NOT AI-Generated

- All test assertions were manually reviewed and adjusted
- All commit messages were authored by the member
- All viva claims were verified against live code before submission
- RCA root causes were traced through actual source code
