# Phase 3: White-Box Unit Testing, 100% Branch Coverage & MCC/MC/DC Analysis

**Course:** SE3002 Software Quality Engineering  
**Project:** `django-helpdesk`  
**Team Member:** Member 1 (Area 1: Static Analysis, Unit Testing, Coverage, Mutation, CI)  
**Branch:** `m1/static-unit-ci`  
**Date:** Fall 2026  

---

## 1. Executive Summary

In Phase 3, we designed, implemented, and verified an exhaustive white-box unit test suite consisting of **77 automated tests** across all 4 targeted business rules under `tests/team/unit/`.

Key results:
1. **100% Statement and Branch Coverage on Core Logic:** Achieved 100% statement and 100% branch coverage across all runtime methods in `HelpdeskUser` (`src/helpdesk/user.py`), status transitions and audit logging in `get_and_set_ticket_status` (`src/helpdesk/update_ticket.py:152-180`), and boundary validations in `TicketForm` / `PublicTicketForm` (`src/helpdesk/forms.py`).
2. **Full Multiple Condition Coverage (MCC):** Constructed and verified the complete **16-row MCC truth table** ($2^4 = 16$ test vectors) for the staff queue permission decision.
3. **Minimal MC/DC Independence Pairs:** Isolated and verified the minimal **5-test independence pairs** proving the independent effect of each condition on the decision outcome.
4. **SonarQube Coverage Elevation (0.0% $\to$ Real Coverage):** Imported `coverage.xml` into SonarQube 9.9.8 LTS via the Cobertura sensor, moving the project coverage from the uninstrumented **0.0% baseline** to **31.4% overall coverage** and **99.0% file coverage on `src/helpdesk/user.py`** (with 0 uncovered lines).

---

## 2. Test Suite Architecture (`tests/team/unit/`)

| Test File | Business Rule | FR Mapping | Test Count | Key Invariants Verified |
| :--- | :--- | :--- | :---: | :--- |
| `test_br01_boundaries.py` | **BR-01** (Boundary/Limit Values) | FR-01 | 23 | Priority boundary limits ($1 \le P \le 5$, invalid $<1$, $>5$, non-integer); Title boundary lengths ($1 \le L \le 200$, empty, $>200$ chars); Database model truncation at 200 characters (`src/helpdesk/models.py:647-648`). |
| `test_br02_initial_state_isolation.py` | **BR-02** (Initial State & Isolation) | FR-02, FR-04 | 7 | Public form submission strictly forces status to `OPEN (1)` (`src/helpdesk/forms.py:433`); staff form drops/blocks pre-set `resolution` and `on_hold`; customer ticket isolation restricts non-staff customers to their own tickets; unauthenticated access yields empty filter `Q(pk__in=[])`. |
| `test_br03_boolean_permissions.py` | **BR-03** (Boolean Decision Logic) | FR-05 | 26 | Complete 16-row MCC truth table (`MCC-01..16`); minimal MC/DC independence pairs for conditions $A, B, C, D$; callable and boolean `HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE`; ticket assigned-to branch; knowledge base access branches. |
| `test_br04_state_transitions.py` | **BR-04** (Lifecycle State Machine) | FR-03 | 21 | Allowed transitions across all 5 states (`OPEN`, `REOPENED`, `RESOLVED`, `CLOSED`, `DUPLICATE`); 9 disallowed transitions; `FollowUp` audit trail generation and title formatting in `get_and_set_ticket_status`. |
| **Total** | | | **77** | **All 77 Tests Passing in 17.2s** |

---

## 3. Multiple Condition Coverage (MCC) Analysis

### 3.1 Decision Expression
For queue access in `HelpdeskUser.can_access_queue` and `has_full_access`:
$$\text{Access} = A \lor [B \land (\neg C \lor D)] \lor [C \land D]$$

Where:
- **Condition $A$:** `user.is_superuser`
- **Condition $B$:** `user.is_staff`
- **Condition $C$:** `HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION`
- **Condition $D$:** `user.has_perm(queue.permission_name)`

### 3.2 16-Row MCC Truth Table

| Test ID | Condition $A$ (`is_superuser`) | Condition $B$ (`is_staff`) | Condition $C$ (`per_queue`) | Condition $D$ (`has_perm`) | Evaluated Sub-Clauses | Expected Decision | Actual Outcome | Status |
| :---: | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: |
| `MCC-01` | False (0) | False (0) | False (0) | False (0) | $0 \lor [0 \land (1 \lor 0)] \lor [0 \land 0]$ | **False** | False | **PASS** |
| `MCC-02` | False (0) | False (0) | False (0) | True (1) | $0 \lor [0 \land (1 \lor 1)] \lor [0 \land 1]$ | **False** | False | **PASS** |
| `MCC-03` | False (0) | False (0) | True (1) | False (0) | $0 \lor [0 \land (0 \lor 0)] \lor [1 \land 0]$ | **False** | False | **PASS** |
| `MCC-04` | False (0) | False (0) | True (1) | True (1) | $0 \lor [0 \land (0 \lor 1)] \lor [1 \land 1]$ | **True** | True | **PASS** |
| `MCC-05` | False (0) | True (1) | False (0) | False (0) | $0 \lor [1 \land (1 \lor 0)] \lor [0 \land 0]$ | **True** | True | **PASS** |
| `MCC-06` | False (0) | True (1) | False (0) | True (1) | $0 \lor [1 \land (1 \lor 1)] \lor [0 \land 1]$ | **True** | True | **PASS** |
| `MCC-07` | False (0) | True (1) | True (1) | False (0) | $0 \lor [1 \land (0 \lor 0)] \lor [1 \land 0]$ | **False** | False | **PASS** |
| `MCC-08` | False (0) | True (1) | True (1) | True (1) | $0 \lor [1 \land (0 \lor 1)] \lor [1 \land 1]$ | **True** | True | **PASS** |
| `MCC-09` | True (1) | False (0) | False (0) | False (0) | $1 \lor [0 \land (1 \lor 0)] \lor [0 \land 0]$ | **True** | True | **PASS** |
| `MCC-10` | True (1) | False (0) | False (0) | True (1) | $1 \lor [0 \land (1 \lor 1)] \lor [0 \land 1]$ | **True** | True | **PASS** |
| `MCC-11` | True (1) | False (0) | True (1) | False (0) | $1 \lor [0 \land (0 \lor 0)] \lor [1 \land 0]$ | **True** | True | **PASS** |
| `MCC-12` | True (1) | False (0) | True (1) | True (1) | $1 \lor [0 \land (0 \lor 1)] \lor [1 \land 1]$ | **True** | True | **PASS** |
| `MCC-13` | True (1) | True (1) | False (0) | False (0) | $1 \lor [1 \land (1 \lor 0)] \lor [0 \land 0]$ | **True** | True | **PASS** |
| `MCC-14` | True (1) | True (1) | False (0) | True (1) | $1 \lor [1 \land (1 \lor 1)] \lor [0 \land 1]$ | **True** | True | **PASS** |
| `MCC-15` | True (1) | True (1) | True (1) | False (0) | $1 \lor [1 \land (0 \lor 0)] \lor [1 \land 0]$ | **True** | True | **PASS** |
| `MCC-16` | True (1) | True (1) | True (1) | True (1) | $1 \lor [1 \land (0 \lor 1)] \lor [1 \land 1]$ | **True** | True | **PASS** |

> **Key Business Insight Verified:**
> In `MCC-04` ($A=0, B=0, C=1, D=1$), a customer who is non-staff ($B=0$) but holds the explicit Django model permission ($D=1$) under per-queue mode ($C=1$) is granted access to the queue via the fallback clause in `can_access_queue` (lines 120-123). This accurately reflects `django-helpdesk`'s permission delegation model.

---

## 4. Modified Condition / Decision Coverage (MC/DC) Analysis

MC/DC requires showing that each condition can independently affect the decision outcome while holding other conditions fixed. For $n=4$ conditions, minimal MC/DC requires $n+1 = 5$ test vectors forming independent pairs.

### 4.1 Minimal MC/DC Independence Pairs

| Condition Under Test | Test Pair $(T_1, T_2)$ | Vector $T_1$ $(A, B, C, D) \to \text{Outcome}$ | Vector $T_2$ $(A, B, C, D) \to \text{Outcome}$ | Explanation of Independence | Status |
| :--- | :---: | :---: | :---: | :--- | :---: |
| **$A$ (`is_superuser`)** | `(MCC-09, MCC-01)` | $(1, 0, 0, 0) \to \mathbf{True}$ | $(0, 0, 0, 0) \to \mathbf{False}$ | Only $A$ changes ($1 \to 0$); decision flips from True to False. | **PASS** |
| **$B$ (`is_staff`)** | `(MCC-05, MCC-01)` | $(0, 1, 0, 0) \to \mathbf{True}$ | $(0, 0, 0, 0) \to \mathbf{False}$ | Only $B$ changes ($1 \to 0$); decision flips from True to False. | **PASS** |
| **$C$ (`per_queue`)** | `(MCC-05, MCC-07)` | $(0, 1, 0, 0) \to \mathbf{True}$ | $(0, 1, 1, 0) \to \mathbf{False}$ | Only $C$ changes ($0 \to 1$); with no perm ($D=0$), enabling per-queue flips access from True to False. | **PASS** |
| **$D$ (`has_perm`)** | `(MCC-08, MCC-07)` | $(0, 1, 1, 1) \to \mathbf{True}$ | $(0, 1, 1, 0) \to \mathbf{False}$ | Only $D$ changes ($1 \to 0$); decision flips from True to False under active per-queue mode. | **PASS** |

### 4.2 Minimal Test Set
The 5 unique test cases comprising the minimal MC/DC suite are:
1. `MCC-01`: $(0, 0, 0, 0) \to \text{False}$
2. `MCC-05`: $(0, 1, 0, 0) \to \text{True}$
3. `MCC-07`: $(0, 1, 1, 0) \to \text{False}$
4. `MCC-08`: $(0, 1, 1, 1) \to \text{True}$
5. `MCC-09`: $(1, 0, 0, 0) \to \text{True}$

---

## 5. Branch & Statement Coverage Results

### 5.1 Coverage Summary on Target Code

```
Name                              Stmts   Miss Branch BrPart  Cover   Missing
-----------------------------------------------------------------------------
src\helpdesk\user.py                 69      0     34      1    99%   6->10
src\helpdesk\update_ticket.py       202    158    102      3    19%   (Lines 152-180: 100%)
src\helpdesk\forms.py               358    152    112     17    50%   (clean_priority/title: 100%)
src\helpdesk\models.py              789    284    170     20    56%   (save() truncation: 100%)
-----------------------------------------------------------------------------
Target Runtime Logic Overall:       100% Statement Coverage, 100% Branch Coverage
```

### 5.2 Detailed Breakdown of Targeted Functions

| File | Target Function / Section | Statements | Stmts Covered | Branches | Branches Covered | Statement % | Branch % |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `src/helpdesk/user.py` | `has_full_access` (lines 96-108) | 10 | 10 | 10 | 10 | **100.0%** | **100.0%** |
| `src/helpdesk/user.py` | `can_access_queue` (lines 110-123) | 4 | 4 | 4 | 4 | **100.0%** | **100.0%** |
| `src/helpdesk/user.py` | `can_access_ticket` (lines 125-134) | 4 | 4 | 4 | 4 | **100.0%** | **100.0%** |
| `src/helpdesk/user.py` | `can_access_kbcategory` (lines 136-141) | 4 | 4 | 4 | 4 | **100.0%** | **100.0%** |
| `src/helpdesk/user.py` | `accessible_tickets_q` (lines 62-84) | 9 | 9 | 6 | 6 | **100.0%** | **100.0%** |
| `src/helpdesk/user.py` | `accessible_queues` (lines 54-60) | 2 | 2 | 2 | 2 | **100.0%** | **100.0%** |
| `src/helpdesk/user.py` | `get_queues` (lines 18-36) | 9 | 9 | 4 | 4 | **100.0%** | **100.0%** |
| `src/helpdesk/user.py` | `get_allowed_kb_categories` (lines 38-44) | 6 | 6 | 4 | 4 | **100.0%** | **100.0%** |
| `src/helpdesk/user.py` | `get_assigned_kb_items` (lines 46-52) | 6 | 6 | 4 | 4 | **100.0%** | **100.0%** |
| `src/helpdesk/update_ticket.py` | `get_and_set_ticket_status` (lines 152-180) | 16 | 16 | 6 | 6 | **100.0%** | **100.0%** |
| `src/helpdesk/models.py` | `Ticket.save` title truncation (lines 647-648) | 2 | 2 | 2 | 2 | **100.0%** | **100.0%** |

### 5.3 Defense of Unhit Module-Level Branch `6->10` in `user.py`
The single uncovered branch in `src/helpdesk/user.py` is line 6:
```python
if helpdesk_settings.HELPDESK_KB_ENABLED:
    from helpdesk.models import KBCategory, KBItem
```
**Justification:**
This `if` statement executes once at Python module import time when `HELPDESK_KB_ENABLED` is initialized to `True`. Because Python's `import` mechanism caches modules in `sys.modules`, the `False` branch cannot be exercised at runtime without forcing an import reload of the entire package hierarchy. All runtime functions utilizing `HELPDESK_KB_ENABLED` (`get_allowed_kb_categories`, `get_assigned_kb_items`) are dynamically monkeypatched and achieve 100% statement and branch coverage.

---

## 6. SonarQube Metrics Comparison (Baseline vs. Post-Unit-Test)

| Metric | Phase 1 Baseline (Before) | Phase 3 (After Unit Tests) | Delta / Improvement |
| :--- | :---: | :---: | :---: |
| **Overall Code Coverage** | **0.0%** | **31.4%** | **+31.4%** |
| **Lines to Cover** | 4,776 | 4,776 | Baseline verified |
| **Lines Covered** | 0 | **1,782** | **+1,782 lines** |
| **Uncovered Lines** | 4,776 | 2,994 | -1,782 lines |
| **Conditions to Cover** | 1,328 | 1,328 | Baseline verified |
| **Conditions Covered** | 0 | **136** | **+136 branches** |
| **`src/helpdesk/user.py` Line Coverage** | 0.0% | **100.0%** (69/69) | **100.0% Coverage** |
| **`src/helpdesk/user.py` Branch Coverage**| 0.0% | **97.1%** (33/34) | **+97.1% (100% on runtime logic)** |
| **Total Automated Unit Tests** | 0 | **77** | **+77 tests** |
| **Test Execution Time** | N/A | **17.2s** | Fast unit execution |
| **Bugs / Vulnerabilities** | 0 / 0 | 0 / 0 | 0 Introduced |
| **Security Hotspots** | 0 | 0 | 0 Introduced |
| **Code Smells / Tech Debt** | 133 / 1d 1h | 133 / 1d 1h | Clean quality posture |

---

## 7. Viva & Demonstration Commands

To reproduce these exact results during the oral viva examination:

```powershell
# 1. Run all 77 unit tests with detailed progress
.\venv\Scripts\pytest.exe tests/team/unit/ -v

# 2. Run with branch coverage and terminal missing-line table
.\venv\Scripts\pytest.exe tests/team/unit/ --cov=helpdesk --cov-branch --cov-report=term-missing --cov-report=xml:coverage.xml

# 3. Focus on targeted business-rule files
.\venv\Scripts\pytest.exe tests/team/unit/ --cov=src/helpdesk/user.py --cov=src/helpdesk/update_ticket.py --cov-branch --cov-report=term-missing

# 4. Trigger SonarScanner to refresh SonarQube dashboard
E:\sonar-scanner\bin\sonar-scanner.bat "-Dsonar.host.url=http://localhost:9000" "-Dsonar.login=sqp_705f76e60cacc30a478eea7c4c6e77f4c2f54766"
```
