# Phase 4: Mutation Testing, Custom Operators & Engine Audit Alignment

**Course:** SE3002 Software Quality Engineering  
**Project:** `django-helpdesk`  
**Team Member:** Member 1 (Area 1: Static Analysis, Unit Testing, Coverage, Mutation, CI)  
**Branch:** `main`  
**Date:** Fall 2026  

---

## 1. Executive Summary

In Phase 4, we designed and executed mutation analysis against `django-helpdesk`'s core business-logic modules ([`src/helpdesk/user.py`](../src/helpdesk/user.py), [`src/helpdesk/update_ticket.py`](../src/helpdesk/update_ticket.py), and [`src/helpdesk/models.py`](../src/helpdesk/models.py)) using our cross-platform AST mutation engine ([`tests/team/mutation/mutation_engine.py`](../tests/team/mutation/mutation_engine.py)).

### Key Results & Honest Evidence Scope
1. **Windows Platform Safeguard & Tooling Selection:**
   - Standard `mutmut` fails at import time natively on Windows with `ModuleNotFoundError: No module named 'resource'` due to POSIX dependency requirements.
   - Instead of patching `mutmut`, we implemented a cross-platform Python `ast` + regex mutation runner (`tests/team/mutation/mutation_engine.py`) with strict `try/finally` atomic file rollback so mutated source files are always restored.
2. **Evidence Snapshot Scope (`tests/team/mutation/mutation_results.json`):**
   - While `mutation_engine.py` implements both **Standard AST operators** (`StandardASTMutator`: ROR, LCR, BCR, UOI, RVR via `run_all()`) and **Custom Domain operators** (`ASTBoundaryLimitMutator` and `ASTPermissionLifecycleMutator` via `--custom-only`), the persisted CI and repository evidence snapshot in [`tests/team/mutation/mutation_results.json`](../tests/team/mutation/mutation_results.json) is **custom-only (14 mutants)**.
   - No persisted JSON artifact is claimed beyond these 14 recorded custom mutants.
3. **Actual Custom Mutation Metrics (from `mutation_results.json`):**
   - **Total Custom Mutants Evaluated:** **14**
   - **Killed (`KILLED`):** **13**
   - **Timed Out (`TIMEOUT`):** **1** (`CUSTOM-PERM-03` exceeded the 20s per-mutant subprocess limit at `20.15s`; documented separately as `TIMEOUT` and **not counted as `KILLED`**)
   - **Survived (`SURVIVED`):** **0**
   - **Strict Kill Rate / Adjusted Score:** **13 / 14 = 92.86%** (`13 KILLED + 1 TIMEOUT`; `0 SURVIVED`), exceeding the CI threshold of `--fail-under-adj 75.0`.

---

## 2. Mutation Testing Metrics Summary

$$\text{Raw Mutation Score} = \frac{\text{KILLED Mutants}}{\text{Total Mutants}} \times 100\%$$

$$\text{Adjusted Mutation Score } (MS) = \frac{\text{KILLED Mutants}}{\text{Total Mutants} - \text{Equivalent Mutants}} \times 100\%$$

> [!NOTE]
> `TIMEOUT` mutants are **never** added to `KILLED`. When computing both Raw and Adjusted Mutation Scores in `mutation_engine.py`, `TIMEOUT` remains in the denominator and is reported on its own counter (`13 KILLED + 1 TIMEOUT`).

| Metric Category | Recorded Snapshot (`mutation_results.json`) | Notes |
| :--- | :---: | :--- |
| **Execution Mode** | `--custom-only` | Engine also supports `run_all()` standard AST mutators |
| **Total Mutants Evaluated** | **14** | 4 Boundary + 6 Permission + 4 Lifecycle |
| **Killed Mutants (`KILLED`)** | **13** | Verified failing unit test detected the fault |
| **Timeout Mutants (`TIMEOUT`)** | **1** | `CUSTOM-PERM-03` (`20.15s` timeout; not counted in kill rate) |
| **Surviving Mutants (`SURVIVED`)** | **0** | Zero custom-operator survivors |
| **Equivalent Mutants ($M_{eq}$)** | **0** | No blanket equivalence exemptions applied |
| **Killable / Effective Total** | **14** | $\text{Total} - M_{eq} = 14 - 0 = 14$ |
| **Raw & Adjusted Mutation Score** | **92.86% (13/14)** | Reported as `13/14 + 1 timeout` |

---

## 3. Custom Mutation Operator Design (`tests/team/mutation/custom_mutators.py`)

### 3.1 Operator 1: `ASTBoundaryLimitMutator` (BR-01 / FR-01)
Targets domain threshold boundaries in [`src/helpdesk/models.py`](../src/helpdesk/models.py#L647-L648):

- `CUSTOM-BND-01`: Off-by-one strict truncation slice (`self.title[:197] + "..."` $\to$ `self.title[:196] + "..."`)
- `CUSTOM-BND-02`: Off-by-one loose truncation slice (`self.title[:197] + "..."` $\to$ `self.title[:200] + "..."`)
- `CUSTOM-BND-03`: Boundary comparison inversion (`len(self.title) > 200` $\to$ `len(self.title) >= 200`)
- `CUSTOM-BND-04`: Truncation omission (`self.title = ...` $\to$ `pass`)

**Recorded Results (`mutation_results.json`):**
- `CUSTOM-BND-01`: **KILLED** by `tests/team/unit/test_br01_boundaries.py::test_model_save_truncates_title_exceeding_200_chars` (`10.8s`)
- `CUSTOM-BND-02`: **KILLED** by `tests/team/unit/test_br01_boundaries.py::test_model_save_truncates_title_exceeding_200_chars` (`11.67s`)
- `CUSTOM-BND-03`: **KILLED** by `tests/team/unit/test_br01_boundaries.py::test_model_save_preserves_title_under_200_chars` (`9.98s`)
- `CUSTOM-BND-04`: **KILLED** by `tests/team/unit/test_br01_boundaries.py::test_model_save_truncates_title_exceeding_200_chars` (`9.86s`)

### 3.2 Operator 2: `ASTPermissionLifecycleMutator` (BR-02, BR-03, BR-04)
Targets access control guards in [`src/helpdesk/user.py`](../src/helpdesk/user.py) and status/audit transitions in [`src/helpdesk/update_ticket.py`](../src/helpdesk/update_ticket.py):

- `CUSTOM-PERM-01`: Invert superuser bypass in `has_full_access` (`return True` $\to$ `return False`)
- `CUSTOM-PERM-02`: Invert per-queue staff guard in `has_full_access` (`return False` $\to$ `return True`)
- `CUSTOM-PERM-03`: Invert `is_staff` access in `has_full_access` (`return True` $\to$ `return False`)
- `CUSTOM-PERM-04`: Bypass unauthenticated user check in `accessible_tickets_q` (`return Q(pk__in=[])` $\to$ `return Q()`)
- `CUSTOM-PERM-05`: Invert customer ticket isolation (`Q(assigned_to=self.user)` $\to$ `~Q(assigned_to=self.user)`)
- `CUSTOM-PERM-06`: Mutate `can_access_queue` logical conjunction (`and` $\to$ `or`)
- `CUSTOM-FLOW-01`: Invert status transition inequality check (`!=` $\to$ `==`) in `get_and_set_ticket_status`
- `CUSTOM-FLOW-02`: Drop `follow_up.new_status = new_status` assignment (`pass`)
- `CUSTOM-FLOW-03`: Invert `if follow_up.title:` check (`if not follow_up.title:`)
- `CUSTOM-FLOW-04`: Drop `follow_up.save()` audit persistence call (`pass`)

**Recorded Results (`mutation_results.json`):**
- `CUSTOM-PERM-01`: **KILLED** by `tests/team/unit/test_br02_initial_state_isolation.py::test_superuser_accessible_tickets_q_is_unrestricted` (`15.6s`)
- `CUSTOM-PERM-02`: **KILLED** by `tests/team/unit/test_br02_initial_state_isolation.py::test_accessible_tickets_q_with_per_queue_permission_enabled` (`18.42s`)
- `CUSTOM-PERM-03`: **TIMEOUT** (`Execution timed out` in `20.15s`; documented as timeout, excluded from kill count)
- `CUSTOM-PERM-04`: **KILLED** by `tests/team/unit/test_br02_initial_state_isolation.py::test_anonymous_user_accessible_tickets_q_is_empty` (`15.43s`)
- `CUSTOM-PERM-05`: **KILLED** by `tests/team/unit/test_br02_initial_state_isolation.py::test_customer_isolation_cannot_access_unassigned_private_tickets` (`10.81s`)
- `CUSTOM-PERM-06`: **KILLED** by `tests/team/unit/test_br03_boolean_permissions.py::test_mcc_truth_table_all_16_combinations[MCC-02-False-False-False-True-False]` (`13.2s`)
- `CUSTOM-FLOW-01`: **KILLED** by `tests/team/unit/test_br04_state_transitions.py::test_get_and_set_ticket_status_when_status_changes_without_prior_title` (`11.9s`)
- `CUSTOM-FLOW-02`: **KILLED** by `tests/team/unit/test_br04_state_transitions.py::test_get_and_set_ticket_status_when_status_changes_without_prior_title` (`10.14s`)
- `CUSTOM-FLOW-03`: **KILLED** by `tests/team/unit/test_br04_state_transitions.py::test_get_and_set_ticket_status_when_status_changes_without_prior_title` (`9.88s`)
- `CUSTOM-FLOW-04`: **KILLED** by `tests/team/unit/test_br04_state_transitions.py::test_get_and_set_ticket_status_when_status_changes_without_prior_title` (`9.7s`)

### Justification of `13/14 + 1 timeout` (`92.86%`)
In `mutation_results.json`, `CUSTOM-PERM-03` caused the subprocess test run to exceed the `20.0s` timeout (`20.15s`) before completing all tests, so its outcome is honestly classified as `TIMEOUT` rather than `KILLED`. Even without counting `CUSTOM-PERM-03` in the numerator, the strict kill rate is `13 / 14 = 92.86%` with `0 SURVIVED`, safely clearing the `75.0%` CI gate.

---

## 4. Mutation Engine Correctness Fixes Applied

Following the final audit of [`tests/team/mutation/mutation_engine.py`](../tests/team/mutation/mutation_engine.py), three defects were remediated:

1. **Cross-platform path handling (Line 296):** Replaced POSIX-only `rel_path.split('/')[-1].split('.')[0].upper()` with `Path(rel_path).stem.upper()` so standard mutant IDs resolve consistently on both Windows (`\`) and Linux (`/`).
2. **Removed over-broad `models.py` equivalence heuristic (Lines 336–340):** Removed the blanket `if res.target_file.endswith("models.py") and res.line_number not in range(640, 665): return True` rule in `is_equivalent_mutant()`. Equivalence must be explicitly proven per mutant in `EQUIVALENT_MUTANTS`, not assumed by line range.
3. **Separate `TIMEOUT` from `KILLED` (Lines 375–401):** Changed `killed = sum(1 for r in results if r.status in ("KILLED", "TIMEOUT"))` to `killed = sum(1 for r in results if r.status == "KILLED")` and tracked `timeouts` separately so timeouts never artificially inflate Raw or Adjusted Mutation Scores.

---

## 5. Standard AST Mutator Capability

`StandardASTMutator` in [`tests/team/mutation/mutation_engine.py`](../tests/team/mutation/mutation_engine.py) remains available to generate standard AST mutants (ROR, LCR, BCR, UOI, RVR) when executed without `--custom-only`:

```powershell
# Run custom domain mutation gate (CI mode)
.\venv\Scripts\python.exe -m tests.team.mutation.mutation_engine --custom-only --fail-under-adj 75.0

# Run full engine including standard AST mutators
.\venv\Scripts\python.exe -m tests.team.mutation.mutation_engine --max-standard 15
```

Because CI runs `--custom-only` to enforce deterministic `< 3 min` gate execution, standard AST mutants are not part of the committed `mutation_results.json` snapshot.

---

## 6. Viva Demonstration Commands

```powershell
# 1. Run unit tests
.\venv\Scripts\pytest.exe tests/team/unit/ -v

# 2. Run the custom mutation quality gate
.\venv\Scripts\python.exe -m tests.team.mutation.mutation_engine --custom-only --fail-under-adj 75.0

# 3. Inspect recorded JSON results
Get-Content tests/team/mutation/mutation_results.json | ConvertFrom-Json | Select-Object mutant_id, target_file, operator, status, duration_s, killing_test | Format-Table -AutoSize
```
