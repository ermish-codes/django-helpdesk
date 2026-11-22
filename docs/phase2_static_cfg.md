# Phase 2 Report: Static Code Analysis, Control Flow Graph (CFG) & Cyclomatic Complexity Reconciliation

**Course:** SE3002 Software Quality Engineering — Final Project  
**System Under Test:** `django-helpdesk`  
**Deliverable Area:** Area 1 — Code Quality, Static Analysis, White-Box Testing & CI  
**Responsible Member:** Member 1  
**Branch:** `m1/static-unit-ci`  

---

## 1. Executive Summary & Objectives

In accordance with Section 2 (Plan and Automate Functional Tests) and the Marking Rubric (Static Analysis & Metrics — 5 Marks, CLO3) of the SE3002 project brief:
1. SonarQube 9.9.8 LTS static analysis was performed on `django-helpdesk`, establishing the baseline metrics before test engineering interventions.
2. A critical server-side business-rule function—`HelpdeskUser.has_full_access` in `src/helpdesk/user.py` (governing **FR-05: Staff & Queue Permission Guard** and **BR-03: Multi-Condition Boolean Decision**)—was isolated for rigorous white-box structural analysis.
3. The complete **Control Flow Graph (CFG)** was constructed in both ASCII and Mermaid formats, mapping all nodes, predicates, branch edges, short-circuit paths, and terminal exits.
4. **Cyclomatic Complexity** was calculated by hand across three distinct topological formulations ($V(G) = E - N + 2P$, $V(G) = P_d + 1$, and planar enclosed regions).
5. The manual calculation was formally reconciled with SonarQube's static analysis counting rules and Cognitive Complexity metrics.
6. A secondary state-transition function—`get_and_set_ticket_status` in `src/helpdesk/update_ticket.py` (governing **FR-06 / BR-04: State Machine Lifecycle**)—was also analyzed to demonstrate cross-module applicability.

---

## 2. SonarQube Baseline Metrics Audit

The baseline static scan was conducted locally using SonarScanner 6.2.1 against SonarQube 9.9.8 LTS (`http://localhost:9000/dashboard?id=django-helpdesk`):

| Metric Category | Specific SonarQube Metric | Baseline Value | Project Status / Gate Rating | Engineering Interpretation & Risk Impact |
| :--- | :--- | :---: | :---: | :--- |
| **Quality Gate** | Quality Gate Status | **Passed** | Green | Default SonarQube quality gate thresholds are currently satisfied on new code. |
| **Reliability** | Bugs | **0** | **A** | Zero syntax errors, unreachable code blocks, or standard fatal runtime exceptions detected upstream. |
| **Security** | Vulnerabilities | **0** | **A** | Zero static SQL injections or command injection patterns found in analyzed Python source. |
| **Security** | Security Hotspots | **0** (100% reviewed) | **A** | No insecure cryptographic primitives or weak random generators flagged in the core ticket logic. |
| **Maintainability** | Code Smells | **133** | **A** | 133 maintainability smells (mostly PEP8 line length, unused imports, duplicate dictionary keys, complex methods). |
| **Maintainability** | Technical Debt | **1 day 1 hour** | **A** | Estimated effort required to refactor all 133 code smells across the codebase. |
| **Duplications** | Duplicated Lines Density | **0.0%** (0 blocks) | **A** | No duplicated source blocks exceeding the default 10-statement threshold in `src/helpdesk/`. |
| **Coverage** | Line & Branch Coverage | **0.0%** | **Baseline (Before)** | **3,149 uncovered lines**. No unit test coverage report was provided during the baseline scan. Target: 100% on target business rules. |
| **Size** | Non-Comment Lines of Code (NCLOC) | **3,969** lines | 48 source files | Total analyzed Python footprint across views, forms, models, and utility modules. |
| **Complexity** | Cyclomatic Complexity | **988** | McCabe | Total decision complexity accumulated across all functions in `src/helpdesk/`. |
| **Complexity** | Cognitive Complexity | **972** | Sonar maintainability | Total mental effort score accounting for nesting penalties and flow breaks. |

---

## 3. Candidate Business-Rule Functions Evaluation

To select the most rigorous and non-trivial business-rule function for CFG construction, three candidate functions enforcing core functional requirements were audited:

| Candidate Function | Source File & Lines | Business Rule & Requirement | McCabe $V(G)$ | Cognitive Complexity | Decision & Selection Justification |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **`HelpdeskUser.has_full_access`** | [src/helpdesk/user.py:96-108](file:///e:/sqe/django-helpdesk/src/helpdesk/user.py#L96-L108) | **BR-03 / FR-05:** Multi-Condition Staff & Queue Guard | **7** | **5** | **SELECTED (Primary):** Highly non-trivial multi-branch function with short-circuit Boolean logic (`and`), callable validation, and multiple returns. Directly feeds Phase 3 MCC & MC/DC truth tables. |
| **`get_and_set_ticket_status`** | [src/helpdesk/update_ticket.py:152-180](file:///e:/sqe/django-helpdesk/src/helpdesk/update_ticket.py#L152-L180) | **BR-04 / FR-06, FR-07:** State Machine Lifecycle & FollowUp | **5** | **6** | **SELECTED (Secondary):** Sequential nested branching verifying ticket status delta, title augmentation, and audit record creation. |
| **`HelpdeskUser.can_access_ticket`** | [src/helpdesk/user.py:125-135](file:///e:/sqe/django-helpdesk/src/helpdesk/user.py#L125-L135) | **BR-02 / FR-04:** Ticket Ownership & Isolation | **4** | **3** | Single-expression compound boolean return (`or` / `and`). Suitable for unit tests, but less visual flow divergence than `has_full_access`. |

---

## 4. Control Flow Graph (CFG): `HelpdeskUser.has_full_access`

### 4.1 Source Code with Annotated Line Numbers
```python
96:  def has_full_access(self):
97:      if self.user.is_superuser:
98:          return True
99:      if helpdesk_settings.HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION:
100:         return False
101:     if self.user.is_staff:
102:         return True
103:     allow_non_staff = helpdesk_settings.HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE
104:     if callable(allow_non_staff):
105:         return bool(allow_non_staff(self.user))
106:     return (
107:         bool(allow_non_staff) and self.user.is_authenticated and self.user.is_active
108:     )
```

---

### 4.2 CFG Node Breakdown Table

| Node ID | Source Code / Statement | Node Classification | Outgoing Edges & Target |
| :---: | :--- | :--- | :--- |
| **N1** | `def has_full_access(self):`<br>`if self.user.is_superuser:` | Entry & Predicate Decision 1 | `E1 (True) -> N2`<br>`E2 (False) -> N3` |
| **N2** | `return True` | Terminal Statement | `E3 -> N_Exit` |
| **N3** | `if helpdesk_settings.HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION:` | Predicate Decision 2 | `E4 (True) -> N4`<br>`E5 (False) -> N5` |
| **N4** | `return False` | Terminal Statement | `E6 -> N_Exit` |
| **N5** | `if self.user.is_staff:` | Predicate Decision 3 | `E7 (True) -> N6`<br>`E8 (False) -> N7` |
| **N6** | `return True` | Terminal Statement | `E9 -> N_Exit` |
| **N7** | `allow_non_staff = helpdesk_settings.HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE`<br>`if callable(allow_non_staff):` | Assignment & Predicate Decision 4 | `E10 (True) -> N8`<br>`E11 (False) -> N9` |
| **N8** | `return bool(allow_non_staff(self.user))` | Terminal Statement | `E12 -> N_Exit` |
| **N9** | `bool(allow_non_staff)` | Predicate Decision 5 (Short-Circuit) | `E13 (False) -> N12`<br>`E14 (True) -> N10` |
| **N10** | `self.user.is_authenticated` | Predicate Decision 6 (Short-Circuit) | `E15 (False) -> N12`<br>`E16 (True) -> N11` |
| **N11** | `self.user.is_active` | Evaluation Node | `E17 (Result: True/False) -> N12` |
| **N12** | `return <evaluated_boolean_result>` | Return Statement | `E18 -> N_Exit` |
| **N_Exit**| Function Exit | Terminal Node | *(None)* |

**Total Nodes ($N$):** 13  
**Total Edges ($E$):** 18  

---

### 4.3 CFG Edge Breakdown Table

| Edge ID | Origin Node | Destination Node | Branch Condition / Predicate Outcome |
| :---: | :---: | :---: | :--- |
| **E1** | N1 | N2 | `user.is_superuser == True` |
| **E2** | N1 | N3 | `user.is_superuser == False` |
| **E3** | N2 | N_Exit | Direct return True |
| **E4** | N3 | N4 | `HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION == True` |
| **E5** | N3 | N5 | `HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION == False` |
| **E6** | N4 | N_Exit | Direct return False |
| **E7** | N5 | N6 | `user.is_staff == True` |
| **E8** | N5 | N7 | `user.is_staff == False` |
| **E9** | N6 | N_Exit | Direct return True |
| **E10** | N7 | N8 | `callable(allow_non_staff) == True` |
| **E11** | N7 | N9 | `callable(allow_non_staff) == False` |
| **E12** | N8 | N_Exit | Direct return `bool(allow_non_staff(user))` |
| **E13** | N9 | N12 | Short-circuit: `bool(allow_non_staff) == False` (yields `False`) |
| **E14** | N9 | N10 | `bool(allow_non_staff) == True` (proceed to next operand) |
| **E15** | N10 | N12 | Short-circuit: `is_authenticated == False` (yields `False`) |
| **E16** | N10 | N11 | `is_authenticated == True` (proceed to next operand) |
| **E17** | N11 | N12 | Operand evaluation: returns `is_active` boolean value |
| **E18** | N12 | N_Exit | Final return to caller |

---

### 4.4 ASCII Control Flow Graph
```text
           [ N1: Entry / is_superuser? ]
                 /              \
         (True) /                \ (False)
               v                  v
       [ N2: return True ]   [ N3: PER_QUEUE_STAFF_PERMISSION? ]
               |                  /              \
               |          (True) /                \ (False)
               |                v                  v
               |      [ N4: return False ]    [ N5: is_staff? ]
               |                |                  /          \
               |                |          (True) /            \ (False)
               |                |                v              v
               |                |      [ N6: return True ] [ N7: callable(allow_non_staff)? ]
               |                |                |                  /              \
               |                |                |          (True) /                \ (False)
               |                |                |                v                  v
               |                |                |     [ N8: return fn(u) ] [ N9: bool(allow_non_staff)? ]
               |                |                |                |                  /          \
               |                |                |                |          (True) /            \ (False - SC)
               |                |                |                |                v              \
               |                |                |                |     [ N10: is_authenticated? ] \
               |                |                |                |          /             \        \
               |                |                |                |  (True) /      (False)  \        \
               |                |                |                |        v         (SC)    \        \
               |                |                |                | [ N11: is_active? ]   \        \
               |                |                |                |        |               |        |
               |                |                |                |        v               v        v
               |                |                |                |     [ N12: return compound bool ]
               |                |                |                |                    |
               \----------------+----------------+----------------+--------------------+
                                                 |
                                                 v
                                           [ N_Exit: End ]
```

---

### 4.5 Mermaid Control Flow Graph
```mermaid
flowchart TD
    N1{"N1: if user.is_superuser"}
    N2["N2: return True"]
    N3{"N3: if PER_QUEUE_PERMISSION"}
    N4["N4: return False"]
    N5{"N5: if user.is_staff"}
    N6["N6: return True"]
    N7{"N7: if callable(allow_non_staff)"}
    N8["N8: return bool(allow_non_staff(user))"]
    N9{"N9: bool(allow_non_staff)"}
    N10{"N10: user.is_authenticated"}
    N11["N11: user.is_active"]
    N12["N12: return compound boolean"]
    N_Exit(("N_Exit: Function Exit"))

    N1 -->|True: E1| N2
    N1 -->|False: E2| N3
    N2 -->|E3| N_Exit

    N3 -->|True: E4| N4
    N3 -->|False: E5| N5
    N4 -->|E6| N_Exit

    N5 -->|True: E7| N6
    N5 -->|False: E8| N7
    N6 -->|E9| N_Exit

    N7 -->|True: E10| N8
    N7 -->|False: E11| N9
    N8 -->|E12| N_Exit

    N9 -->|True: E14| N10
    N9 -->|False SC: E13| N12
    N10 -->|True: E16| N11
    N10 -->|False SC: E15| N12
    N11 -->|Evaluate: E17| N12
    N12 -->|E18| N_Exit
```

---

## 5. Hand Calculation of Cyclomatic Complexity

### Formulation 1: Edge-Node Euler Characteristic
$$V(G) = E - N + 2P$$
Where:
- $E = 18$ (directed edges in the CFG)
- $N = 13$ (distinct statement/predicate nodes including Entry and Exit)
- $P = 1$ (single connected component / execution graph)

$$V(G) = 18 - 13 + 2(1) = 5 + 2 = \mathbf{7}$$

### Formulation 2: Predicate Decision Points
$$V(G) = P_d + 1$$
Where $P_d$ is the number of binary decision predicates (including short-circuit Boolean operands in compound statements):
1. $P_1$: `self.user.is_superuser` (line 97)
2. $P_2$: `helpdesk_settings.HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION` (line 99)
3. $P_3$: `self.user.is_staff` (line 101)
4. $P_4$: `callable(allow_non_staff)` (line 104)
5. $P_5$: `bool(allow_non_staff)` (line 107, left operand of `and`)
6. $P_6$: `self.user.is_authenticated` (line 107, middle operand of `and`)

Total decision predicates $P_d = 6$.
$$V(G) = 6 + 1 = \mathbf{7}$$

### Formulation 3: Planar Enclosed Regions
A planar representation of the CFG produces **6 enclosed bounded regions** plus **1 unbounded external region**:
$$V(G) = R_{\text{enclosed}} + R_{\text{external}} = 6 + 1 = \mathbf{7}$$

All three formulations rigorously confirm $V(G) = 7$.

---

## 6. Independent Basis Paths (Test Basis)

A cyclomatic complexity of $V(G) = 7$ guarantees exactly 7 linearly independent execution paths that span the entire decision space:

| Path ID | Traversed Nodes | Input Condition Scenario | Expected Return |
| :---: | :--- | :--- | :---: |
| **Path 1** | N1 $\to$ N2 $\to$ N_Exit | `user.is_superuser = True` | `True` |
| **Path 2** | N1 $\to$ N3 $\to$ N4 $\to$ N_Exit | `is_superuser = False`, `ENABLE_PER_QUEUE_STAFF_PERMISSION = True` | `False` |
| **Path 3** | N1 $\to$ N3 $\to$ N5 $\to$ N6 $\to$ N_Exit | `is_superuser = False`, `PER_QUEUE = False`, `user.is_staff = True` | `True` |
| **Path 4** | N1 $\to$ N3 $\to$ N5 $\to$ N7 $\to$ N8 $\to$ N_Exit | Not staff, `allow_non_staff` is a custom callable returning `True/False` | `fn(user)` |
| **Path 5** | N1 $\to$ N3 $\to$ N5 $\to$ N7 $\to$ N9 $\to$ N12 $\to$ N_Exit | Not staff, `allow_non_staff = False` (short-circuit at N9) | `False` |
| **Path 6** | N1 $\to$ N3 $\to$ N5 $\to$ N7 $\to$ N9 $\to$ N10 $\to$ N12 $\to$ N_Exit | `allow_non_staff = True`, `user.is_authenticated = False` (short-circuit at N10) | `False` |
| **Path 7** | N1 $\to$ N3 $\to$ N5 $\to$ N7 $\to$ N9 $\to$ N10 $\to$ N11 $\to$ N12 $\to$ N_Exit | `allow_non_staff = True`, `user.is_authenticated = True`, `user.is_active = True/False` | `is_active` |

Every statement and branch in `has_full_access` is covered when these 7 basis paths are exercised.

---

## 7. Reconciliation with SonarQube Complexity Rules

### 7.1 Cyclomatic Complexity Reconciliation
SonarQube's Python analyzer (`sonar-python`) computes Cyclomatic Complexity by visiting the Abstract Syntax Tree (AST):
- Every function definition receives a base value of $+1$.
- $+1$ is added for each decision construct: `if`, `elif`, `for`, `while`, `except`, `with`, `assert`.
- $+1$ is added for each conditional operator in boolean expressions: `and`, `or`.

Applying SonarQube's exact AST rule to `has_full_access`:
1. Base function definition (`def has_full_access`): **$+1$**
2. `if self.user.is_superuser:`: **$+1$**
3. `if helpdesk_settings.HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION:`: **$+1$**
4. `if self.user.is_staff:`: **$+1$**
5. `if callable(allow_non_staff):`: **$+1$**
6. Compound condition `bool(allow_non_staff) and ...`: **$+1$** (for first `and`)
7. Compound condition `... and self.user.is_active`: **$+1$** (for second `and`)

$$\text{SonarQube Reported Complexity} = 1 + 1 + 1 + 1 + 1 + 1 + 1 = \mathbf{7}$$

**Reconciliation Conclusion:** The hand-calculated Cyclomatic Complexity $V(G) = 7$ is in **100% mathematical agreement** with SonarQube's static AST computation.

### 7.2 Cognitive Complexity Comparison
SonarQube reports a **Cognitive Complexity of 5** for this function. The difference arises because Cognitive Complexity assesses maintainability rather than topological paths:
- Linear `if` statements at nesting level 0 each incur a penalty of $+1$ without nesting increments ($4 \times 1 = 4$).
- The binary sequence `and ... and ...` is treated as a single cognitive increment ($+1$) rather than separate branch points.
- Early `return` statements in guard clauses reduce cognitive load because the reader does not need to maintain nested contexts.
- Total Cognitive Complexity $= 4 + 1 = \mathbf{5}$.

### 7.3 File-Level Metrics for `src/helpdesk/user.py`
Aggregated across all 12 functions in `src/helpdesk/user.py`:
- `huser_from_request`: $V(G) = 1$
- `__init__`: $V(G) = 1$
- `get_queues`: $V(G) = 3$
- `get_allowed_kb_categories`: $V(G) = 4$
- `get_assigned_kb_items`: $V(G) = 5$
- `accessible_queues`: $V(G) = 1$
- `accessible_tickets_q`: $V(G) = 4$
- `accessible_tickets`: $V(G) = 1$
- **`has_full_access`:** $\mathbf{V(G) = 7}$ *(highest complexity in module)*
- `can_access_queue`: $V(G) = 3$
- `can_access_ticket`: $V(G) = 4$
- `can_access_kbcategory`: $V(G) = 4$

**Total File Cyclomatic Complexity for `src/helpdesk/user.py`:** $\mathbf{38}$  
**Non-Comment Lines of Code (NCLOC):** **103** lines  

---

## 8. Secondary Target Function: `get_and_set_ticket_status`

To satisfy cross-workflow verification (**BR-04: State Machine Lifecycle**), we also analyzed `get_and_set_ticket_status` in [src/helpdesk/update_ticket.py:152-180](file:///e:/sqe/django-helpdesk/src/helpdesk/update_ticket.py#L152-L180):

### 8.1 Source Code Snippet
```python
152: def get_and_set_ticket_status(
153:     new_status: int, ticket: Ticket, follow_up: FollowUp
154: ) -> tuple[str, int]:
161:     old_status_str = ticket.get_status_display()
162:     old_status = ticket.status
163:     if new_status != ticket.status:
164:         ticket.status = new_status
165:         ticket.save()
166:         follow_up.new_status = new_status
167:         if follow_up.title:
168:             follow_up.title += f" and {ticket.get_status_display()}"
169:         else:
170:             follow_up.title = f"{ticket.get_status_display()}"
172:     if not follow_up.title:
173:         if follow_up.comment:
174:             follow_up.title = _("Comment")
175:         else:
176:             follow_up.title = _("Updated")
178:     follow_up.save()
179:     return old_status_str, old_status
```

### 8.2 Mermaid Control Flow Graph
```mermaid
flowchart TD
    S1["S1: Entry / old_status = ticket.status"]
    S2{"S2: if new_status != ticket.status"}
    S3{"S3: if follow_up.title"}
    S4["S4: title += status"]
    S5["S5: title = status"]
    S6{"S6: if not follow_up.title"}
    S7{"S7: if follow_up.comment"}
    S8["S8: title = Comment"]
    S9["S9: title = Updated"]
    S10["S10: follow_up.save() / return"]
    S_Exit(("S_Exit: Exit"))

    S1 --> S2
    S2 -->|True| S3
    S2 -->|False| S6
    S3 -->|True| S4
    S3 -->|False| S5
    S4 --> S6
    S5 --> S6
    S6 -->|True| S7
    S6 -->|False| S10
    S7 -->|True| S8
    S7 -->|False| S9
    S8 --> S10
    S9 --> S10
    S10 --> S_Exit
```

### 8.3 Complexity Calculation
- Nodes $N = 11$, Edges $E = 14$, $P = 1$
  $$V(G) = E - N + 2P = 14 - 11 + 2(1) = 3 + 2 = \mathbf{5}$$
- Predicate decisions $P_d = 4$ (`new_status != status`, `follow_up.title`, `not follow_up.title`, `follow_up.comment`):
  $$V(G) = P_d + 1 = 4 + 1 = \mathbf{5}$$
- SonarQube reported complexity: $\mathbf{5}$ (Exact reconciliation).

---

## 9. Viva Walkthrough & Live Verification Guide

During the oral defense (Viva), to demonstrate this static analysis and complexity calculation live:

1. **Live AST Complexity Verification:**
   Run the following Python one-liner in the repository root to output the exact McCabe complexity for all functions in `user.py`:
   ```powershell
   .\venv\Scripts\python.exe -c "import ast; tree = ast.parse(open('src/helpdesk/user.py', encoding='utf-8').read()); [print(f'{n.name}: V(G)={sum(isinstance(s, (ast.If, ast.While, ast.For, ast.ExceptHandler)) for s in ast.walk(n)) + sum(len(s.values)-1 for s in ast.walk(n) if isinstance(s, ast.BoolOp)) + 1}') for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]"
   ```
2. **Reconciliation Defense Statement:**
   > *"We selected `HelpdeskUser.has_full_access` because it governs the critical multi-condition permission rule FR-05. McCabe's topological formula $V(G) = E - N + 2P$ yields $18 - 13 + 2 = 7$, matching the 6 predicate decision points $+ 1 = 7$. SonarQube's Python sensor increments by 1 for the base function, 4 for the `if` statements, and 2 for the short-circuit `and` operators, yielding an identical score of 7. This guarantees a minimal basis set of 7 independent test paths, which we directly automate in Phase 3."*
