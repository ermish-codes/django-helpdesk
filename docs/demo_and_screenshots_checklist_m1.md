# Member 1: Viva Demo & Evidence Screenshots Checklist

**Course:** SE3002 Software Quality Engineering — Final Project  
**Role:** Member 1 (Static Analysis, White-Box Unit Testing, Mutation Testing, CI Quality Gate)  
**System:** `django-helpdesk`  
**Branch:** `m1/static-unit-ci`  

This running checklist documents the exact evidence screenshots to capture for our final submission PDF report, along with copy-pasteable one-liner verification commands for the oral defense (Viva).

---

## 1. Evidence Screenshots Checklist

| Phase | Evidence ID | Screenshot Name & Description | Target URL / View / Tool | Purpose in Final Report | Status |
| :---: | :---: | :--- | :--- | :--- | :---: |
| **Phase 1** | **SCR-01** | **SonarQube Baseline Overview** | `http://localhost:9000/dashboard?id=django-helpdesk` | Proves clean baseline scan with **0 Bugs, 0 Vulnerabilities, 0 Hotspots, 133 Smells**, and initial **0.0% Coverage (3,149 uncovered lines)**. | Captured (Metrics documented) |
| **Phase 1** | **SCR-02** | **Clean SonarScanner CLI Execution** | PowerShell terminal running `sonar-scanner.bat` | Proves `EXECUTION SUCCESS` with UTF-8 encoding and Python 3.10 support without warnings. | Captured |
| **Phase 2** | **SCR-03** | **SonarQube Measures — Complexity Tab** | `http://localhost:9000/component_measures?id=django-helpdesk&metric=complexity` | Displays project-wide Cyclomatic Complexity (988) and file breakdown for `src/helpdesk/user.py` (38). | To Capture |
| **Phase 2** | **SCR-04** | **CFG & Node/Edge Architecture** | Embedded Mermaid & ASCII diagrams in `docs/phase2_static_cfg.md` | Formal structural verification evidence for $V(G) = 7$ on `HelpdeskUser.has_full_access`. | Done (`phase2_static_cfg.md`) |
| **Phase 3** | **SCR-05** | **Pytest Unit Test Execution (100% Pass)** | Terminal running `pytest tests/team/unit/ -v` | Proves all 77 automated unit tests passing across BR-01 through BR-04. | Captured (77 passed in 17.2s) |
| **Phase 3** | **SCR-06** | **Branch Coverage Report (100% Target Logic)** | Terminal output of `pytest --cov=helpdesk --cov-branch` | Proof of 100% statement and branch coverage on target runtime methods (99.0% on user.py). | Captured |
| **Phase 3** | **SCR-07** | **SonarQube Post-Test Coverage Dashboard (After)** | `http://localhost:9000/dashboard?id=django-helpdesk` | Shows coverage metric updated from 0.0% to 31.4% overall coverage (+1,782 covered lines) via `coverage.xml`. | Captured (SonarQube analysis successful) |
| **Phase 4** | **SCR-08** | **Mutation Testing Score & Triage** | Terminal running `python -m tests.team.mutation.mutation_engine --custom-only` | Proves 14 custom mutants (13 KILLED, 1 TIMEOUT on `CUSTOM-PERM-03`) = 92.86% custom kill rate; CI runs with `--custom-only` flag. Standard mutant generation supported by engine but not in current evidence snapshot. | Captured (`13` killed, `1` timeout, `0` survived) |
| **Phase 5** | **SCR-09** | **Playwright UC-01 & UC-02 Test Report** | Terminal running `pytest tests/team/e2e/ -v` | Shows automated execution of all 10 flows (Main, A1, A2, E1, E2) across UC-01 and UC-02 with 100% pass rate. | Captured (10/10 passed in 27.4s) |
| **Phase 6** | **SCR-10** | **GitHub Actions CI Quality Gate — Green Run** | GitHub Actions Workflow UI | Shows all 5 quality gate jobs passing with zero escape hatches on `m1/static-unit-ci`. | Workflow Configured & Verified Locally |
| **Phase 6** | **SCR-11** | **GitHub Actions Blocked PR Evidence** | GitHub PR page showing blocked merge | Proves pipeline strictly blocks merge when quality/coverage thresholds are breached (`demo/m1-blocked-pr`). | Ready for Live Push |
| **Phase 6** | **SCR-12** | **Documented Fix PR (Red to Green)** | GitHub PR showing failure before fix and pass after | Documented fix PR linked to issue (`demo/m1-fix-pr`, Closes #4) with zero bypasses. | Ready for Live Push |

---

## 2. Live Viva Demo One-Liners (Quick-Reference)

Run these exact one-liners from the repository root directory in PowerShell during the viva presentation:

### Phase 1 & Setup Verification
```powershell
# 1. Verify clean git state on active branch
git status; git log --oneline -n 5

# 2. Verify Python 3.12 venv and Django/Helpdesk import
.\venv\Scripts\python.exe -c "import django, helpdesk; print('Django:', django.__version__, '| Helpdesk:', helpdesk.__file__)"
```

### Phase 2: Static Analysis & CFG Live Demonstration
```powershell
# 1. Output exact McCabe Cyclomatic Complexity for all functions in src/helpdesk/user.py via AST
.\venv\Scripts\python.exe -c "import ast; tree = ast.parse(open('src/helpdesk/user.py', encoding='utf-8').read()); [print(f'{n.name:<28} V(G) = {sum(isinstance(s, (ast.If, ast.While, ast.For, ast.ExceptHandler)) for s in ast.walk(n)) + sum(len(s.values)-1 for s in ast.walk(n) if isinstance(s, ast.BoolOp)) + 1}') for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]"

# 2. Output McCabe complexity specifically for the primary target function has_full_access
.\venv\Scripts\python.exe -c "import ast; tree = ast.parse(open('src/helpdesk/user.py', encoding='utf-8').read()); [print(f'{n.name}: V(G) = {sum(isinstance(s, (ast.If, ast.While, ast.For, ast.ExceptHandler)) for s in ast.walk(n)) + sum(len(s.values)-1 for s in ast.walk(n) if isinstance(s, ast.BoolOp)) + 1}') for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'has_full_access']"

# 3. Output McCabe complexity for secondary state transition function get_and_set_ticket_status
.\venv\Scripts\python.exe -c "import ast; tree = ast.parse(open('src/helpdesk/update_ticket.py', encoding='utf-8').read()); [print(f'{n.name}: V(G) = {sum(isinstance(s, (ast.If, ast.While, ast.For, ast.ExceptHandler)) for s in ast.walk(n)) + sum(len(s.values)-1 for s in ast.walk(n) if isinstance(s, ast.BoolOp)) + 1}') for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'get_and_set_ticket_status']"

# 4. Trigger SonarScanner locally with zero warnings (pass token via CLI or env var)
sonar-scanner "-Dsonar.host.url=http://localhost:9000" "-Dsonar.login=$env:SONAR_TOKEN"
```

### Phase 3: White-Box Unit Testing & Coverage (Preview)
```powershell
# Run unit tests with branch coverage and terminal missing-line breakdown
.\venv\Scripts\pytest.exe tests/team/unit/ --cov=helpdesk.user --cov=helpdesk.forms --cov=helpdesk.update_ticket --cov-branch --cov-report=term-missing --cov-report=xml:coverage.xml
```

### Phase 4: Mutation Testing Live Demonstration
```powershell
# Run the AST mutation engine against targeted business modules
.\venv\Scripts\python.exe -m tests.team.mutation.mutation_engine

# Run custom domain mutation operators directly
.\venv\Scripts\python.exe -c "from tests.team.mutation.custom_mutators import run_custom_mutations; run_custom_mutations()"
```

### Phase 5: Playwright End-to-End Live Demonstration
```powershell
# 1. Run all 10 Playwright tests for UC-01 and UC-02 with verbose output
.\venv\Scripts\pytest.exe tests/team/e2e/test_uc01_ticket_submission.py tests/team/e2e/test_uc02_resolve_close.py -v

# 2. Run UC-01 (Ticket Submission) specifically
.\venv\Scripts\pytest.exe tests/team/e2e/test_uc01_ticket_submission.py -v

# 3. Run UC-02 (Resolve and Close Lifecycle) specifically
.\venv\Scripts\pytest.exe tests/team/e2e/test_uc02_resolve_close.py -v

# 4. Combined full test suite (84 Unit Tests + 10 E2E Tests = 94 Tests)
.\venv\Scripts\pytest.exe tests/team/unit/ tests/team/e2e/ -q
```

### Phase 6: Continuous Integration & Quality Gate Live Demonstration
```powershell
# 1. Validate CI workflow YAML definition syntax
.\venv\Scripts\python.exe -c "import yaml; yaml.safe_load(open('.github/workflows/ci-quality-gate.yml')); print('CI Workflow YAML valid!')"

# 2. Run Job 1 Lint and Hygiene Gate locally
.\venv\Scripts\flake8.exe src/helpdesk/user.py src/helpdesk/update_ticket.py tests/team/ --count --select=E9,F63,F7,F82 --show-source --statistics
.\venv\Scripts\ruff.exe check src/helpdesk/user.py src/helpdesk/update_ticket.py tests/team/ --select=E9,F63,F7,F82

# 3. Run Job 2 Unit Tests & Coverage Gate locally (fails if < 95%)
.\venv\Scripts\pytest.exe tests/team/unit/ --cov=helpdesk.user --cov-branch --cov-fail-under=95 --cov-report=term-missing

# 4. Run Job 3 Mutation Testing Gate locally (fails if any custom mutant survives or score < 75%)
.\venv\Scripts\python.exe tests/team/mutation/mutation_engine.py --custom-only

# 5. Run Job 4 OpenAPI Data Generator locally
.\venv\Scripts\python.exe tests/team/datagen/generate_test_data.py
```
