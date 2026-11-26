"""
Domain-Specific Custom AST Mutation Operators for django-helpdesk.

Implements two specialized mutation operators aligned with project business rules:
1. BoundaryLimitMutator (BR-01 / FR-01):
   Mutates boundary threshold limits in models.py and forms.py:
   - Priority bounds and default assignments.
   - Title truncation limits (200 -> 199, 200 -> 205, removing truncation).
2. PermissionLifecycleMutator (BR-02, BR-03, BR-04 / FR-02, FR-03, FR-04, FR-05):
   Mutates access control logic and ticket state lifecycle transitions:
   - Inverting superuser, staff, and per-queue permissions in user.py.
   - Corrupting customer isolation querysets.
   - Mutating ticket status change guards and FollowUp audit logging in update_ticket.py.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass


@dataclass
class CustomMutant:
    mutant_id: str
    operator_name: str
    target_file: str
    line_number: int
    description: str
    original_code: str
    mutated_code: str
    apply_fn: Callable[[str], str]


class ASTBoundaryLimitMutator:
    """Operator 1: Mutates domain boundaries (Priority 1..5, Title length 200)."""

    @staticmethod
    def get_mutants(target_file: str, source_code: str) -> list[CustomMutant]:
        mutants = []
        if "models.py" in target_file:
            # Title truncation limit in Ticket.save (lines 647-648)
            # Original: if len(self.title) > 200: self.title = self.title[:197] + "..."
            
            # Mutant 1: Off-by-one strict (197 -> 196)
            def apply_bnd_196(src: str) -> str:
                return src.replace('self.title[:197] + "..."', 'self.title[:196] + "..."')
            
            mutants.append(CustomMutant(
                mutant_id="CUSTOM-BND-01",
                operator_name="BoundaryLimitMutator",
                target_file=target_file,
                line_number=648,
                description="Mutate title truncation slice from [:197] to [:196] (off-by-one under)",
                original_code='self.title = self.title[:197] + "..."',
                mutated_code='self.title = self.title[:196] + "..."',
                apply_fn=apply_bnd_196,
            ))

            # Mutant 2: Off-by-one over (197 -> 200)
            def apply_bnd_200(src: str) -> str:
                return src.replace('self.title[:197] + "..."', 'self.title[:200] + "..."')
            
            mutants.append(CustomMutant(
                mutant_id="CUSTOM-BND-02",
                operator_name="BoundaryLimitMutator",
                target_file=target_file,
                line_number=648,
                description="Mutate title truncation slice from [:197] to [:200] (off-by-one over)",
                original_code='self.title = self.title[:197] + "..."',
                mutated_code='self.title = self.title[:200] + "..."',
                apply_fn=apply_bnd_200,
            ))

            # Mutant 3: Boundary condition inversion (> 200 to >= 200)
            def apply_bnd_ge(src: str) -> str:
                return src.replace("len(self.title) > 200", "len(self.title) >= 200")

            mutants.append(CustomMutant(
                mutant_id="CUSTOM-BND-03",
                operator_name="BoundaryLimitMutator",
                target_file=target_file,
                line_number=647,
                description="Mutate title length check from > 200 to >= 200",
                original_code="if len(self.title) > 200:",
                mutated_code="if len(self.title) >= 200:",
                apply_fn=apply_bnd_ge,
            ))

            # Mutant 4: Disable truncation entirely
            def apply_bnd_noop(src: str) -> str:
                return src.replace('self.title = self.title[:197] + "..."', 'pass  # truncation dropped')

            mutants.append(CustomMutant(
                mutant_id="CUSTOM-BND-04",
                operator_name="BoundaryLimitMutator",
                target_file=target_file,
                line_number=648,
                description="Disable title truncation on save",
                original_code='self.title = self.title[:197] + "..."',
                mutated_code="pass",
                apply_fn=apply_bnd_noop,
            ))


        return mutants


class ASTPermissionLifecycleMutator:
    """Operator 2: Mutates permission guards (BR-02/BR-03) and status lifecycle (BR-04)."""

    @staticmethod
    def get_mutants(target_file: str, source_code: str) -> list[CustomMutant]:
        mutants = []

        if "user.py" in target_file:
            # 1. Superuser full access inversion
            def apply_perm_superuser(src: str) -> str:
                res, count = re.subn(
                    r"if\s+self\.user\.is_superuser:\s*return\s+True",
                    "if self.user.is_superuser:\n            return False",
                    src
                )
                assert count > 0, "CUSTOM-PERM-01: Pattern did not match in user.py"
                return res

            mutants.append(CustomMutant(
                mutant_id="CUSTOM-PERM-01",
                operator_name="PermissionLifecycleMutator",
                target_file=target_file,
                line_number=97,
                description="Invert superuser access bypass in has_full_access (return True -> return False)",
                original_code="if self.user.is_superuser: return True",
                mutated_code="if self.user.is_superuser: return False",
                apply_fn=apply_perm_superuser,
            ))

            # 2. Per-queue staff permission inversion
            def apply_perm_perqueue(src: str) -> str:
                res, count = re.subn(
                    r"if\s+helpdesk_settings\.HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION:\s*return\s+False",
                    "if helpdesk_settings.HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION:\n            return True",
                    src
                )
                assert count > 0, "CUSTOM-PERM-02: Pattern did not match in user.py"
                return res

            mutants.append(CustomMutant(
                mutant_id="CUSTOM-PERM-02",
                operator_name="PermissionLifecycleMutator",
                target_file=target_file,
                line_number=99,
                description="Invert per-queue guard in has_full_access (return False -> return True)",
                original_code="if helpdesk_settings.HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION: return False",
                mutated_code="if helpdesk_settings.HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION: return True",
                apply_fn=apply_perm_perqueue,
            ))

            # 3. Staff permission inversion
            def apply_perm_staff(src: str) -> str:
                res, count = re.subn(
                    r"if\s+self\.user\.is_staff(?:\s+and\s+self\.user\.is_active)?:\s*return\s+True",
                    "if self.user.is_staff:\n            return False",
                    src
                )
                assert count > 0, "CUSTOM-PERM-03: Pattern did not match in user.py"
                return res

            mutants.append(CustomMutant(
                mutant_id="CUSTOM-PERM-03",
                operator_name="PermissionLifecycleMutator",
                target_file=target_file,
                line_number=101,
                description="Invert is_staff access in has_full_access (return True -> return False)",
                original_code="if self.user.is_staff: return True",
                mutated_code="if self.user.is_staff: return False",
                apply_fn=apply_perm_staff,
            ))

            # 4. Anonymous user accessible tickets bypass
            def apply_perm_anon(src: str) -> str:
                res, count = re.subn(
                    r"if\s+not\s+self\.user\.is_authenticated:\s*return\s+Q\(pk__in=\[\]\)",
                    "if not self.user.is_authenticated:\n            return Q()",
                    src
                )
                assert count > 0, "CUSTOM-PERM-04: Pattern did not match in user.py"
                return res

            mutants.append(CustomMutant(
                mutant_id="CUSTOM-PERM-04",
                operator_name="PermissionLifecycleMutator",
                target_file=target_file,
                line_number=76,
                description="Bypass unauthenticated user check in accessible_tickets_q (return Q() instead of Q(pk__in=[]))",
                original_code="if not self.user.is_authenticated: return Q(pk__in=[])",
                mutated_code="if not self.user.is_authenticated: return Q()",
                apply_fn=apply_perm_anon,
            ))

            # 5. Customer ticket isolation inversion
            def apply_perm_isolation(src: str) -> str:
                res, count = re.subn(
                    r"reachable\s*=\s*Q\(assigned_to=self\.user\)",
                    "reachable = ~Q(assigned_to=self.user)",
                    src
                )
                assert count > 0, "CUSTOM-PERM-05: Pattern did not match in user.py"
                return res

            mutants.append(CustomMutant(
                mutant_id="CUSTOM-PERM-05",
                operator_name="PermissionLifecycleMutator",
                target_file=target_file,
                line_number=78,
                description="Invert customer ticket isolation in accessible_tickets_q (assigned_to -> NOT assigned_to)",
                original_code="reachable = Q(assigned_to=self.user)",
                mutated_code="reachable = ~Q(assigned_to=self.user)",
                apply_fn=apply_perm_isolation,
            ))

            # 6. can_access_queue fallback logic mutation (AND -> OR)
            def apply_perm_queue_and_or(src: str) -> str:
                res, count = re.subn(
                    r"helpdesk_settings\.HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION\s+and\s+self\.user\.has_perm\(queue\.permission_name\)",
                    "helpdesk_settings.HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION\n                or self.user.has_perm(queue.permission_name)",
                    src
                )
                assert count > 0, "CUSTOM-PERM-06: Pattern did not match in user.py"
                return res

            mutants.append(CustomMutant(
                mutant_id="CUSTOM-PERM-06",
                operator_name="PermissionLifecycleMutator",
                target_file=target_file,
                line_number=121,
                description="Mutate can_access_queue logical conjunction (and -> or)",
                original_code="HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION and self.user.has_perm(queue.permission_name)",
                mutated_code="HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION or self.user.has_perm(queue.permission_name)",
                apply_fn=apply_perm_queue_and_or,
            ))

        if "update_ticket.py" in target_file:
            # 7. Status transition check inversion (!= to ==)
            def apply_flow_eq(src: str) -> str:
                return src.replace(
                    "if new_status != ticket.status:",
                    "if new_status == ticket.status:"
                )
            mutants.append(CustomMutant(
                mutant_id="CUSTOM-FLOW-01",
                operator_name="PermissionLifecycleMutator",
                target_file=target_file,
                line_number=163,
                description="Invert status transition inequality check (!= to ==) in get_and_set_ticket_status",
                original_code="if new_status != ticket.status:",
                mutated_code="if new_status == ticket.status:",
                apply_fn=apply_flow_eq,
            ))

            # 8. Drop FollowUp new_status assignment
            def apply_flow_drop_status(src: str) -> str:
                return src.replace(
                    "follow_up.new_status = new_status",
                    "pass  # follow_up.new_status = new_status dropped"
                )
            mutants.append(CustomMutant(
                mutant_id="CUSTOM-FLOW-02",
                operator_name="PermissionLifecycleMutator",
                target_file=target_file,
                line_number=166,
                description="Drop follow_up.new_status assignment in get_and_set_ticket_status",
                original_code="follow_up.new_status = new_status",
                mutated_code="pass",
                apply_fn=apply_flow_drop_status,
            ))

            # 9. Invert follow_up title check
            def apply_flow_title_check(src: str) -> str:
                return src.replace(
                    "if follow_up.title:",
                    "if not follow_up.title:"
                )
            mutants.append(CustomMutant(
                mutant_id="CUSTOM-FLOW-03",
                operator_name="PermissionLifecycleMutator",
                target_file=target_file,
                line_number=167,
                description="Invert follow_up.title check in get_and_set_ticket_status",
                original_code="if follow_up.title:",
                mutated_code="if not follow_up.title:",
                apply_fn=apply_flow_title_check,
            ))

            # 10. Drop follow_up.save() audit persistence
            def apply_flow_drop_save(src: str) -> str:
                return src.replace(
                    "follow_up.save()",
                    "pass  # follow_up.save() dropped"
                )
            mutants.append(CustomMutant(
                mutant_id="CUSTOM-FLOW-04",
                operator_name="PermissionLifecycleMutator",
                target_file=target_file,
                line_number=178,
                description="Drop follow_up.save() audit persistence call in get_and_set_ticket_status",
                original_code="follow_up.save()",
                mutated_code="pass",
                apply_fn=apply_flow_drop_save,
            ))

        return mutants
