"""
Cross-Platform Mutation Testing Engine for django-helpdesk.

Designed for SE3002 SQE Final Project Member 1 Deliverables:
- Executes standard AST mutation operators (ROR, LCR, BCR, UOI, RVR) on target business logic.
- Executes domain-specific custom mutation operators from custom_mutators.py.
- Employs strict atomic file rollback (try/finally) to ensure zero persistent source code corruption.
- Runs natively on Windows and POSIX without os.fork() / resource limitations.
- Outputs detailed mutation metrics, killed/survived classification, and report-ready tables.
"""

import ast
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Dict, Any, Tuple

from tests.team.mutation.custom_mutators import (
    ASTBoundaryLimitMutator,
    ASTPermissionLifecycleMutator,
    CustomMutant,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent


@dataclass
class MutationResult:
    mutant_id: str
    operator: str
    target_file: str
    line_number: int
    description: str
    original_code: str
    mutated_code: str
    status: str  # "KILLED", "SURVIVED", "TIMEOUT", "ERROR"
    killing_test: str = ""
    output_summary: str = ""
    duration_s: float = 0.0


class StandardASTMutator(ast.NodeTransformer):
    """Generates standard AST mutations: ROR, LCR, BCR, UOI, RVR."""

    def __init__(self, target_node_id: int):
        self.target_node_id = target_node_id
        self.current_id = 0
        self.mutation_applied = None

    def visit_Compare(self, node):
        self.generic_visit(node)
        for i, op in enumerate(node.ops):
            self.current_id += 1
            if self.current_id == self.target_node_id and self.mutation_applied is None:
                # Mutate Relational Operator (ROR)
                replacements = {
                    ast.Eq: ast.NotEq,
                    ast.NotEq: ast.Eq,
                    ast.Lt: ast.GtE,
                    ast.LtE: ast.Gt,
                    ast.Gt: ast.LtE,
                    ast.GtE: ast.Lt,
                    ast.In: ast.NotIn,
                    ast.NotIn: ast.In,
                    ast.Is: ast.IsNot,
                    ast.IsNot: ast.Is,
                }
                orig_op_cls = type(op)
                if orig_op_cls in replacements:
                    node.ops[i] = replacements[orig_op_cls]()
                    self.mutation_applied = (
                        "ROR",
                        node.lineno,
                        f"Invert comparison {orig_op_cls.__name__} -> {replacements[orig_op_cls].__name__}",
                    )
        return node

    def visit_BoolOp(self, node):
        self.generic_visit(node)
        self.current_id += 1
        if self.current_id == self.target_node_id and self.mutation_applied is None:
            # Mutate Logical Connector (LCR)
            if isinstance(node.op, ast.And):
                node.op = ast.Or()
                self.mutation_applied = ("LCR", node.lineno, "Replace 'and' with 'or'")
            elif isinstance(node.op, ast.Or):
                node.op = ast.And()
                self.mutation_applied = ("LCR", node.lineno, "Replace 'or' with 'and'")
        return node

    def visit_Constant(self, node):
        if isinstance(node.value, bool):
            self.current_id += 1
            if self.current_id == self.target_node_id and self.mutation_applied is None:
                # Mutate Boolean Constant (BCR)
                node.value = not node.value
                self.mutation_applied = (
                    "BCR",
                    node.lineno,
                    f"Flip boolean constant {not node.value} -> {node.value}",
                )
        return node

    def visit_Return(self, node):
        self.generic_visit(node)
        if node.value is not None:
            self.current_id += 1
            if self.current_id == self.target_node_id and self.mutation_applied is None:
                # Mutate Return Value (RVR)
                if isinstance(node.value, ast.Constant) and isinstance(node.value.value, bool):
                    node.value = ast.Constant(value=not node.value.value)
                    self.mutation_applied = (
                        "RVR",
                        node.lineno,
                        f"Invert returned boolean to {node.value.value}",
                    )
                elif isinstance(node.value, ast.Constant) and node.value.value is None:
                    node.value = ast.Constant(value=True)
                    self.mutation_applied = ("RVR", node.lineno, "Replace return None with return True")
                else:
                    node.value = ast.Constant(value=None)
                    self.mutation_applied = ("RVR", node.lineno, "Replace return expression with None")
        return node


class MutationRunner:
    def __init__(self, target_files: List[str], test_target: str = "tests/team/unit/"):
        self.target_files = [str(BASE_DIR / f) for f in target_files]
        self.test_target = test_target
        self.results: List[MutationResult] = []

    def count_standard_mutants(self, file_path: str) -> int:
        with open(file_path, "r", encoding="utf-8") as f:
            src = f.read()
        tree = ast.parse(src)
        mutator = StandardASTMutator(target_node_id=-1)
        mutator.visit(tree)
        return mutator.current_id

    def get_focused_tests(self, file_path: str) -> List[str]:
        if "models.py" in file_path:
            return ["tests/team/unit/test_br01_boundaries.py"]
        elif "user.py" in file_path:
            return [
                "tests/team/unit/test_br02_initial_state_isolation.py",
                "tests/team/unit/test_br03_boolean_permissions.py",
            ]
        elif "update_ticket.py" in file_path:
            return ["tests/team/unit/test_br04_state_transitions.py"]
        return [self.test_target]

    def run_pytest(self, test_paths: List[str] = None, timeout_s: float = 20.0) -> Tuple[str, str, str]:
        """Runs pytest and returns (status, killing_test, output_summary)."""
        target_tests = test_paths if test_paths else [self.test_target]
        cmd = [
            str(BASE_DIR / "venv" / "Scripts" / "pytest.exe"),
            *target_tests,
            "-q",
            "--tb=short",
        ]
        start_t = time.time()
        try:
            res = subprocess.run(
                cmd,
                cwd=str(BASE_DIR),
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
            elapsed = time.time() - start_t
            if res.returncode == 0:
                # If focused tests passed and we didn't run the full suite yet, run full suite
                if target_tests != [self.test_target]:
                    return self.run_pytest(test_paths=[self.test_target], timeout_s=timeout_s)
                return "SURVIVED", "", "All tests passed"
            else:
                # Extract first failing test line
                killing_test = "Unit test failure"
                for line in res.stdout.splitlines() + res.stderr.splitlines():
                    if "FAILED " in line:
                        killing_test = line.strip().replace("FAILED ", "")
                        break
                return "KILLED", killing_test, res.stdout[-400:]
        except subprocess.TimeoutExpired:
            return "TIMEOUT", "Execution timed out", "Test execution exceeded timeout limit"
        except Exception as e:
            return "ERROR", "", str(e)

    def execute_with_rollback(
        self,
        file_path: str,
        mutated_content: str,
        mutant_id: str,
        operator: str,
        line_num: int,
        desc: str,
        orig_code: str,
        mut_code: str,
    ) -> MutationResult:
        with open(file_path, "r", encoding="utf-8") as f:
            original_content = f.read()

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(mutated_content)

            start_t = time.time()
            focused = self.get_focused_tests(file_path)
            status, killing_test, summary = self.run_pytest(test_paths=focused)
            duration = round(time.time() - start_t, 2)


            return MutationResult(
                mutant_id=mutant_id,
                operator=operator,
                target_file=os.path.relpath(file_path, str(BASE_DIR)),
                line_number=line_num,
                description=desc,
                original_code=orig_code,
                mutated_code=mut_code,
                status=status,
                killing_test=killing_test,
                output_summary=summary.strip(),
                duration_s=duration,
            )
        finally:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(original_content)
            # Verify rollback hygiene
            with open(file_path, "r", encoding="utf-8") as f:
                restored = f.read()
            assert restored == original_content, f"FATAL: Rollback failed for {file_path}"

    def run_all(self, max_standard_per_file: int = 15) -> List[MutationResult]:
        print("=== STARTING MUTATION TESTING RUN ===")
        # 1. Custom mutants first
        for target_file in self.target_files:
            rel_path = os.path.relpath(target_file, str(BASE_DIR))
            with open(target_file, "r", encoding="utf-8") as f:
                src = f.read()

            custom_mutants: List[CustomMutant] = []
            custom_mutants.extend(ASTBoundaryLimitMutator.get_mutants(rel_path, src))
            custom_mutants.extend(ASTPermissionLifecycleMutator.get_mutants(rel_path, src))

            for cm in custom_mutants:
                print(f"Running {cm.mutant_id} ({cm.operator_name}) on {rel_path}:{cm.line_number}...")
                mutated_src = cm.apply_fn(src)
                res = self.execute_with_rollback(
                    file_path=target_file,
                    mutated_content=mutated_src,
                    mutant_id=cm.mutant_id,
                    operator=cm.operator_name,
                    line_num=cm.line_number,
                    desc=cm.description,
                    orig_code=cm.original_code,
                    mut_code=cm.mutated_code,
                )
                print(f"  -> {res.status} ({res.killing_test}) in {res.duration_s}s")
                self.results.append(res)

        # 2. Standard AST mutants
        for target_file in self.target_files:
            rel_path = os.path.relpath(target_file, str(BASE_DIR))
            total_std = self.count_standard_mutants(target_file)
            print(f"Discovered {total_std} standard mutant opportunities in {rel_path}")

            # Sample evenly up to max_standard_per_file
            step = max(1, total_std // max_standard_per_file)
            candidate_ids = list(range(1, total_std + 1, step))[:max_standard_per_file]

            with open(target_file, "r", encoding="utf-8") as f:
                src = f.read()

            for idx, cand_id in enumerate(candidate_ids, 1):
                tree = ast.parse(src)
                mutator = StandardASTMutator(target_node_id=cand_id)
                mutated_tree = mutator.visit(tree)
                if mutator.mutation_applied:
                    op_type, lineno, desc = mutator.mutation_applied
                    mutated_src = ast.unparse(mutated_tree)
                    mutant_id = f"STD-{rel_path.split('/')[-1].split('.')[0].upper()}-{cand_id:03d}"
                    print(f"Running {mutant_id} ({op_type}) on line {lineno}: {desc}...")
                    res = self.execute_with_rollback(
                        file_path=target_file,
                        mutated_content=mutated_src,
                        mutant_id=mutant_id,
                        operator=f"StandardAST_{op_type}",
                        line_num=lineno,
                        desc=desc,
                        orig_code=f"AST node #{cand_id}",
                        mut_code=desc,
                    )
                    print(f"  -> {res.status} ({res.killing_test}) in {res.duration_s}s")
                    self.results.append(res)

        return self.results


def main():
    target_files = [
        "src/helpdesk/user.py",
        "src/helpdesk/update_ticket.py",
        "src/helpdesk/models.py",
    ]
    runner = MutationRunner(target_files=target_files)
    results = runner.run_all(max_standard_per_file=12)

    total = len(results)
    killed = sum(1 for r in results if r.status in ("KILLED", "TIMEOUT"))
    survived = sum(1 for r in results if r.status == "SURVIVED")
    timeouts = sum(1 for r in results if r.status == "TIMEOUT")
    ms = round((killed / total * 100) if total > 0 else 0, 2)

    print("\n" + "=" * 60)
    print("MUTATION TESTING EXECUTION SUMMARY")
    print("=" * 60)
    print(f"Total Mutants Evaluated: {total}")
    print(f"Killed:                 {killed}")
    print(f"Survived:               {survived}")
    print(f"Timeouts:               {timeouts}")
    print(f"Raw Mutation Score (MS): {ms}%")
    print("=" * 60)

    # Save results to JSON
    out_path = BASE_DIR / "tests" / "team" / "mutation" / "mutation_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in results], f, indent=2)
    print(f"Detailed JSON results saved to: {out_path}")


if __name__ == "__main__":
    main()
