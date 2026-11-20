# Weekly Progress Report — Week 1 (Member 2: API & Data Generation)

## GQM Metrics
GQM (Goal-Question-Metric) framework applied to API testing quality:

| Metric | Formula | Current Value | Target | Status |
|---|---|---|---|---|
| Defect Density | Defects found / Test cases executed | 2 / 27 = 0.074 | < 0.15 | On target |
| Requirements Coverage | FRs with at least one automated test / Total FRs | 7 / 8 = 87.5% | 100% | FR-05 partial (queue guard missing upstream) |
| Reopen Rate | Reopened defects / Total defects | 0 / 2 = 0% | < 10% | On target |
| Test Pass Rate | Passed tests / Total tests | 27 / 27 = 100% | 100% | On target |

## Progress Against Plan
| Planned Task (Week 1–2) | Status | Notes |
|---|---|---|
| Baseline freeze + test basis | Done | Commit aa36108b, docs/test_basis.md |
| OpenAPI spec | Done | tests/team/openapi.yaml |
| EP/BVA data generator | Done | tests/team/datagen/ |
| API integration tests | Done | 26 tests passing |
| Failure & recovery test | Done | 1 test passing |
| Test plan + risk register + RTM | Done | docs/ |
| Use case specs (UC-01, UC-02) | Done | tests/team/e2e/use_cases.md |
| Defect log + triage | Done | docs/defect_log.md, Issues #1 #2 |
| Playwright automation | Blocked | Waiting for Member 3 base setup |

## Control Actions
- **Action 1:** Credentials moved from hardcoded values to environment variables (`HELPDESK_STAFF_PASS`) to avoid credential leakage in the public repo.
- **Action 2:** Known defects (DEF-01, DEF-02) are documented as expected-fail tests rather than skipped, so the suite passes while recording reality.
- **Action 3:** FR-05 marked as Partial in RTM because upstream API does not enforce per-queue permissions (confirmed by source review).

## Next Week Plan (Week 3)
- Playwright automation for UC-01 and UC-02 (once Member 3 setup is ready).
- Wire API tests into GitHub Actions CI (handoff to Member 1).
- Begin mutation testing coordination with Member 1.

## Risks Update
- PR-01 and PR-03 remain High (confirmed defects, upstream unfixed).
- PJ-02 (CI fails before submission) mitigated by local test verification before every push.
