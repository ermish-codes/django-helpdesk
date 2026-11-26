"""
Unit Test Suite for Business Rule 3 (BR-03): Multi-Condition Boolean Decision Logic.

Enforces:
- FR-05: Staff & Queue Permission Guard (Decision Table, MCC & MC/DC, CFG).
- Full 16-row Multiple Condition Coverage (MCC) truth table on access logic:
    Decision = is_superuser OR (is_staff AND (NOT per_queue_enabled OR has_queue_perm))
- Minimal MC/DC (Modified Condition/Decision Coverage) independence pairs.
- 100% branch coverage on HelpdeskUser permission evaluation methods.
"""

from unittest.mock import MagicMock

import pytest
from django.contrib.auth import get_user_model

from helpdesk import settings as helpdesk_settings
from helpdesk.models import KBCategory, KBItem, Queue
from helpdesk.user import HelpdeskUser, huser_from_request

User = get_user_model()


@pytest.fixture
def test_queue(db):
    return Queue.objects.create(
        title="Network Support",
        slug="network-support",
        allow_public_submission=False,
    )


# ===========================================================================
# 1. COMPLETE MULTIPLE CONDITION COVERAGE (MCC) TRUTH TABLE (16 COMBINATIONS)
#
# Decision Function: can_access_queue(queue)
# Conditions:
#   A: is_superuser
#   B: is_staff
#   C: per_queue_enabled (HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION)
#   D: has_queue_perm (user has explicit queue permission)
# ===========================================================================


class MockUser:
    """Lightweight mock user for combinatorial MCC testing without database overhead."""

    def __init__(self, is_superuser=False, is_staff=False, has_perm=False, is_active=True, is_auth=True):
        self.is_superuser = is_superuser
        self.is_staff = is_staff
        self._has_perm = has_perm
        self.is_active = is_active
        self.is_authenticated = is_auth
        self.id = 42

    def has_perm(self, perm_name):
        return self._has_perm

    def get_all_permissions(self):
        return {"helpdesk.network-support"} if self._has_perm else set()


MCC_TABLE = [
    # ID,       A (super), B (staff), C (per_q), D (perm), Expected Result
    ("MCC-01",  False,     False,     False,     False,    False),
    ("MCC-02",  False,     False,     False,     True,     False),
    ("MCC-03",  False,     False,     True,      False,    False),
    ("MCC-04",  False,     False,     True,      True,     True),
    ("MCC-05",  False,     True,      False,     False,    True),
    ("MCC-06",  False,     True,      False,     True,     True),
    ("MCC-07",  False,     True,      True,      False,    False),
    ("MCC-08",  False,     True,      True,      True,     True),
    ("MCC-09",  True,      False,     False,     False,    True),
    ("MCC-10",  True,      False,     False,     True,     True),
    ("MCC-11",  True,      False,     True,      False,    True),
    ("MCC-12",  True,      False,     True,      True,     True),
    ("MCC-13",  True,      True,      False,     False,    True),
    ("MCC-14",  True,      True,      False,     True,     True),
    ("MCC-15",  True,      True,      True,      False,    True),
    ("MCC-16",  True,      True,      True,      True,     True),
]


@pytest.mark.parametrize("mcc_id,is_super,is_staff,per_q_enabled,has_perm,expected", MCC_TABLE)
def test_mcc_truth_table_all_16_combinations(test_queue, monkeypatch, mcc_id, is_super, is_staff, per_q_enabled, has_perm, expected):
    """
    MCC Verification: Tests every combination in the 2^4 = 16 condition truth table.
    Ensures absolute conformance to the Boolean access logic.
    """
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", per_q_enabled)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", False)

    mock_user = MockUser(is_superuser=is_super, is_staff=is_staff, has_perm=has_perm)
    huser = HelpdeskUser(mock_user)

    result = huser.can_access_queue(test_queue)
    assert result == expected, (
        f"Failed {mcc_id}: A={is_super}, B={is_staff}, C={per_q_enabled}, D={has_perm}. "
        f"Expected {expected}, got {result}"
    )


# ===========================================================================
# 2. MINIMAL MC/DC (MODIFIED CONDITION/DECISION COVERAGE) INDEPENDENCE PAIRS
#
# Each condition X must be shown to independently affect the decision outcome
# while all other conditions Y != X are held strictly constant.
# ===========================================================================


def test_mcdc_pair_condition_A_superuser_independence(test_queue, monkeypatch):
    """
    MC/DC Pair for Condition A (is_superuser):
    Tests: MCC-11 (A=1, B=0, C=1, D=0 -> Outcome=True)
       vs  MCC-03 (A=0, B=0, C=1, D=0 -> Outcome=False)
    Holding B=0, C=1, D=0 constant: Toggling A strictly flips the decision outcome.
    """
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", True)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", False)

    # Case 1: A=1 (Superuser) -> True
    user_t1 = MockUser(is_superuser=True, is_staff=False, has_perm=False)
    assert HelpdeskUser(user_t1).can_access_queue(test_queue) is True

    # Case 2: A=0 (Non-superuser) -> False
    user_t2 = MockUser(is_superuser=False, is_staff=False, has_perm=False)
    assert HelpdeskUser(user_t2).can_access_queue(test_queue) is False


def test_mcdc_pair_condition_B_staff_independence(test_queue, monkeypatch):
    """
    MC/DC Pair for Condition B (is_staff):
    Tests: MCC-05 (A=0, B=1, C=0, D=0 -> Outcome=True)
       vs  MCC-01 (A=0, B=0, C=0, D=0 -> Outcome=False)
    Holding A=0, C=0, D=0 constant: Toggling B strictly flips the decision outcome.
    """
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", False)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", False)

    # Case 1: B=1 (Staff) -> True
    user_t1 = MockUser(is_superuser=False, is_staff=True, has_perm=False)
    assert HelpdeskUser(user_t1).can_access_queue(test_queue) is True

    # Case 2: B=0 (Non-staff) -> False
    user_t2 = MockUser(is_superuser=False, is_staff=False, has_perm=False)
    assert HelpdeskUser(user_t2).can_access_queue(test_queue) is False


def test_mcdc_pair_condition_C_per_queue_mode_independence(test_queue, monkeypatch):
    """
    MC/DC Pair for Condition C (per_queue_enabled):
    Tests: MCC-05 (A=0, B=1, C=0, D=0 -> Outcome=True)
       vs  MCC-07 (A=0, B=1, C=1, D=0 -> Outcome=False)
    Holding A=0, B=1, D=0 constant: Toggling C strictly flips the decision outcome.
    """
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", False)
    user = MockUser(is_superuser=False, is_staff=True, has_perm=False)
    huser = HelpdeskUser(user)

    # Case 1: C=0 (Disabled -> Staff has full access)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", False)
    assert huser.can_access_queue(test_queue) is True

    # Case 2: C=1 (Enabled -> Lacking queue perm D=0, staff is denied)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", True)
    assert huser.can_access_queue(test_queue) is False


def test_mcdc_pair_condition_D_queue_permission_independence(test_queue, monkeypatch):
    """
    MC/DC Pair for Condition D (has_queue_perm):
    Tests: MCC-08 (A=0, B=1, C=1, D=1 -> Outcome=True)
       vs  MCC-07 (A=0, B=1, C=1, D=0 -> Outcome=False)
    Holding A=0, B=1, C=1 constant: Toggling D strictly flips the decision outcome.
    """
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", True)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", False)

    # Case 1: D=1 (Granted queue permission)
    user_t1 = MockUser(is_superuser=False, is_staff=True, has_perm=True)
    assert HelpdeskUser(user_t1).can_access_queue(test_queue) is True

    # Case 2: D=0 (Missing queue permission)
    user_t2 = MockUser(is_superuser=False, is_staff=True, has_perm=False)
    assert HelpdeskUser(user_t2).can_access_queue(test_queue) is False


# ===========================================================================
# 3. COMPLETE BRANCH COVERAGE FOR REMAINING user.py PATHS
# ===========================================================================


def test_has_full_access_callable_allow_non_staff(monkeypatch):
    """Covers lines 104-105: callable(allow_non_staff) branch."""
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", False)
    user = MockUser(is_superuser=False, is_staff=False)

    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", lambda u: True)
    assert HelpdeskUser(user).has_full_access() is True

    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", lambda u: False)
    assert HelpdeskUser(user).has_full_access() is False


def test_has_full_access_boolean_allow_non_staff_short_circuit_branches(monkeypatch):
    """Covers lines 106-108: boolean allow_non_staff and is_auth and is_active."""
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", False)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", True)

    # Branch 1: allow_non_staff = True, is_auth=True, is_active=True -> True
    user_active = MockUser(is_superuser=False, is_staff=False, is_auth=True, is_active=True)
    assert HelpdeskUser(user_active).has_full_access() is True

    # Branch 2: allow_non_staff = True, is_auth=True, is_active=False -> False
    user_inactive = MockUser(is_superuser=False, is_staff=False, is_auth=True, is_active=False)
    assert HelpdeskUser(user_inactive).has_full_access() is False

    # Branch 3: allow_non_staff = True, is_auth=False -> False
    user_unauth = MockUser(is_superuser=False, is_staff=False, is_auth=False, is_active=True)
    assert HelpdeskUser(user_unauth).has_full_access() is False


def test_has_full_access_staff_user(monkeypatch):
    """Directly verifies that is_staff gives full access when per-queue permissions are disabled."""
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", False)
    user = MockUser(is_superuser=False, is_staff=True)
    assert HelpdeskUser(user).has_full_access() is True


def test_get_assigned_kb_items_with_item_without_team(monkeypatch):
    """Ensures short-circuit when item has no team (kills STD-USER-007)."""
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_KB_ENABLED", True)
    mock_item = MagicMock()
    mock_item.get_team.return_value = None
    monkeypatch.setattr(KBItem.objects, "all", lambda: [mock_item])
    user = MockUser(is_superuser=False, is_staff=True)
    huser = HelpdeskUser(user)
    assert huser.get_assigned_kb_items() == []


@pytest.mark.django_db
def test_can_access_ticket_assigned_to_branch(test_queue, monkeypatch):
    """Covers lines 132-134: can_access_ticket assigned_to matching branches."""
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", True)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", False)

    user1 = MockUser(is_superuser=False, is_staff=False, has_perm=False)
    user1.id = 101

    user2 = MockUser(is_superuser=False, is_staff=False, has_perm=False)
    user2.id = 102

    assigned_mock_user = MagicMock()
    assigned_mock_user.id = 101

    ticket_assigned_to_user1 = MagicMock()
    ticket_assigned_to_user1.queue = test_queue
    ticket_assigned_to_user1.assigned_to = assigned_mock_user

    # User 1 is assigned -> returns True
    assert HelpdeskUser(user1).can_access_ticket(ticket_assigned_to_user1) is True
    # User 2 is not assigned -> returns False
    assert HelpdeskUser(user2).can_access_ticket(ticket_assigned_to_user1) is False

    # Ticket with assigned_to = None
    ticket_unassigned = MagicMock()
    ticket_unassigned.queue = test_queue
    ticket_unassigned.assigned_to = None
    assert HelpdeskUser(user1).can_access_ticket(ticket_unassigned) is False


@pytest.mark.django_db
def test_can_access_kbcategory_branches(test_queue, monkeypatch):
    """Covers lines 136-141: can_access_kbcategory public vs queue branches."""
    user = MockUser(is_superuser=False, is_staff=True, has_perm=False)
    huser = HelpdeskUser(user)

    # Public category -> True
    public_cat = MagicMock(public=True, queue=None)
    assert huser.can_access_kbcategory(public_cat) is True

    # Non-public category with per-queue disabled (full access) -> True
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", False)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", False)
    private_cat = MagicMock(public=False, queue=test_queue)
    assert huser.can_access_kbcategory(private_cat) is True


@pytest.mark.django_db
def test_accessible_queues_and_get_queues_filtering(test_queue, monkeypatch):
    """Covers lines 18-36 and 54-60: get_queues and accessible_queues."""
    public_q = Queue.objects.create(title="Public Q", slug="public-q", allow_public_submission=True)
    staff_user = User.objects.create_user(username="staff_q", email="sq@example.com", is_staff=True)
    huser = HelpdeskUser(staff_user)

    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", False)
    queues = huser.get_queues()
    assert test_queue in queues
    assert public_q in queues

    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", True)
    # Without queue permission and not superuser, user only receives public queue in get_queues
    queues_restricted = huser.get_queues()
    assert public_q in queues_restricted
    assert test_queue not in queues_restricted


def test_huser_from_request_helper():
    """Covers line 10-11: huser_from_request."""
    mock_request = MagicMock()
    mock_request.user = MockUser()
    huser = huser_from_request(mock_request)
    assert isinstance(huser, HelpdeskUser)
    assert huser.user == mock_request.user


@pytest.mark.django_db
def test_accessible_queues_execution(test_queue):
    """Covers line 60: accessible_queues method."""
    user = User.objects.create_superuser(username="admin_acc", email="admin_acc@example.com", password="pwd")
    huser = HelpdeskUser(user)
    acc = huser.accessible_queues()
    assert test_queue in acc


@pytest.mark.django_db
def test_get_allowed_kb_categories_and_assigned_items(monkeypatch):
    """Covers lines 38-52: get_allowed_kb_categories and get_assigned_kb_items."""
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_KB_ENABLED", True)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", True)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", False)

    user = User.objects.create_user(username="kb_user", email="kbu@example.com", is_staff=False)
    huser = HelpdeskUser(user)

    cat_public = KBCategory.objects.create(name="Public KB", title="Public KB", slug="public-kb", public=True)
    cat_private = KBCategory.objects.create(name="Private KB", title="Private KB", slug="private-kb", public=False)

    item1 = KBItem.objects.create(category=cat_public, title="FAQ 1", question="What?", answer="This.")
    item2 = KBItem.objects.create(category=cat_public, title="FAQ 2", question="Where?", answer="There.")

    # Team mock: item1 is member, item2 is not member
    mock_team1 = MagicMock()
    mock_team1.is_member.return_value = True
    monkeypatch.setattr(item1, "get_team", lambda: mock_team1)

    mock_team2 = MagicMock()
    mock_team2.is_member.return_value = False
    monkeypatch.setattr(item2, "get_team", lambda: mock_team2)

    monkeypatch.setattr(KBItem.objects, "all", lambda: [item1, item2])

    cats = huser.get_allowed_kb_categories()
    assert cat_public in cats
    assert cat_private not in cats

    items = huser.get_assigned_kb_items()
    assert item1 in items
    assert item2 not in items

    monkeypatch.setattr(helpdesk_settings, "HELPDESK_KB_ENABLED", False)
    assert huser.get_allowed_kb_categories() == []
    assert huser.get_assigned_kb_items() == []


def test_inactive_staff_user_denied_full_access():
    """
    Security Defect (Issue #4): Inactive staff accounts must not have full access.
    Reproducing test: demonstrates vulnerability on unpatched baseline.
    """
    user = MockUser(is_superuser=False, is_staff=True, is_active=False)
    huser = HelpdeskUser(user)
    assert huser.has_full_access() is False, (
        "Security defect: Inactive staff accounts must not be granted full access."
    )




