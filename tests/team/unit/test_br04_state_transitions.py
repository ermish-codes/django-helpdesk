"""
Unit Test Suite for Business Rule 4 (BR-04): State Transition Lifecycle and FollowUp Audit Trail.

Enforces:
- FR-06: State Transition Lifecycle (TICKET_STATUS_CHOICES_FLOW).
  Valid transitions must succeed; disallowed jumps must be identified and rejected.
- FR-07: FollowUp audit record creation and title synchronization via get_and_set_ticket_status.
- 100% branch and statement coverage on get_and_set_ticket_status in src/helpdesk/update_ticket.py.
"""

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from helpdesk import settings as helpdesk_settings
from helpdesk.models import FollowUp, Queue, Ticket
from helpdesk.update_ticket import (
    get_and_set_ticket_status,
    return_ticketccstring_and_show_subscribe,
    update_ticket,
)

User = get_user_model()


@pytest.fixture
def queue(db):
    return Queue.objects.create(
        title="Support Ops",
        slug="support-ops",
        allow_public_submission=True,
    )


@pytest.fixture
def base_ticket(db, queue):
    return Ticket.objects.create(
        title="Lifecycle State Ticket",
        queue=queue,
        priority=3,
        status=Ticket.OPEN_STATUS,
    )


# ===========================================================================
# 1. STATE MACHINE TRANSITION SPECIFICATION (TICKET_STATUS_CHOICES_FLOW)
# ===========================================================================


@pytest.mark.django_db
@pytest.mark.parametrize(
    "initial_status,allowed_target_statuses",
    [
        # OPEN (1) can transition to OPEN, RESOLVED (3), CLOSED (4), DUPLICATE (5)
        (Ticket.OPEN_STATUS, [Ticket.OPEN_STATUS, Ticket.RESOLVED_STATUS, Ticket.CLOSED_STATUS, Ticket.DUPLICATE_STATUS]),
        # REOPENED (2) can transition to REOPENED, RESOLVED, CLOSED, DUPLICATE
        (Ticket.REOPENED_STATUS, [Ticket.REOPENED_STATUS, Ticket.RESOLVED_STATUS, Ticket.CLOSED_STATUS, Ticket.DUPLICATE_STATUS]),
        # RESOLVED (3) can transition to REOPENED, RESOLVED, CLOSED
        (Ticket.RESOLVED_STATUS, [Ticket.REOPENED_STATUS, Ticket.RESOLVED_STATUS, Ticket.CLOSED_STATUS]),
        # CLOSED (4) can ONLY transition to REOPENED or CLOSED
        (Ticket.CLOSED_STATUS, [Ticket.REOPENED_STATUS, Ticket.CLOSED_STATUS]),
        # DUPLICATE (5) can ONLY transition to REOPENED or DUPLICATE
        (Ticket.DUPLICATE_STATUS, [Ticket.REOPENED_STATUS, Ticket.DUPLICATE_STATUS]),
    ],
)
def test_allowed_state_machine_transitions(base_ticket, initial_status, allowed_target_statuses):
    """
    FR-06: Verifies that _get_allowed_status_flow returns strictly authorized target states
    for every possible ticket lifecycle state.
    """
    base_ticket.status = initial_status
    base_ticket.save()

    allowed_flow_choices = [choice[0] for choice in base_ticket.get_allowed_status_flow]
    assert set(allowed_flow_choices) == set(allowed_target_statuses)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "initial_status,disallowed_target_status",
    [
        (Ticket.OPEN_STATUS, Ticket.REOPENED_STATUS),     # Cannot jump directly OPEN -> REOPENED
        (Ticket.CLOSED_STATUS, Ticket.OPEN_STATUS),         # Cannot jump directly CLOSED -> OPEN (must reopen first)
        (Ticket.CLOSED_STATUS, Ticket.RESOLVED_STATUS),     # Cannot jump CLOSED -> RESOLVED
        (Ticket.CLOSED_STATUS, Ticket.DUPLICATE_STATUS),    # Cannot jump CLOSED -> DUPLICATE
        (Ticket.RESOLVED_STATUS, Ticket.OPEN_STATUS),       # Cannot jump RESOLVED -> OPEN
        (Ticket.RESOLVED_STATUS, Ticket.DUPLICATE_STATUS),  # Cannot jump RESOLVED -> DUPLICATE
        (Ticket.DUPLICATE_STATUS, Ticket.OPEN_STATUS),      # Cannot jump DUPLICATE -> OPEN
        (Ticket.DUPLICATE_STATUS, Ticket.RESOLVED_STATUS),  # Cannot jump DUPLICATE -> RESOLVED
        (Ticket.DUPLICATE_STATUS, Ticket.CLOSED_STATUS),    # Cannot jump DUPLICATE -> CLOSED
    ],
)
def test_disallowed_state_machine_transitions(base_ticket, initial_status, disallowed_target_status):
    """
    FR-06 Disallowed Transitions: Confirms that illegal jumps are strictly absent from
    the model's allowed status choices.
    """
    base_ticket.status = initial_status
    base_ticket.save()

    allowed_ids = {choice[0] for choice in base_ticket.get_allowed_status_flow}
    assert disallowed_target_status not in allowed_ids, (
        f"Illegal transition {initial_status} -> {disallowed_target_status} was unexpectedly allowed!"
    )


# ===========================================================================
# 2. FOLLOWUP AUDIT TRAIL & get_and_set_ticket_status BRANCH COVERAGE (FR-07)
# ===========================================================================


@pytest.mark.django_db
def test_get_and_set_ticket_status_when_status_changes_without_prior_title(base_ticket):
    """
    Branch 1: new_status != ticket.status and follow_up.title is empty.
    Sets follow_up.new_status, follow_up.title = status display, and persists ticket.
    """
    follow_up = FollowUp(ticket=base_ticket, date=timezone.now(), title="")
    old_str, old_code = get_and_set_ticket_status(Ticket.RESOLVED_STATUS, base_ticket, follow_up)

    assert old_str == "Open"
    assert old_code == Ticket.OPEN_STATUS
    assert base_ticket.status == Ticket.RESOLVED_STATUS
    assert follow_up.new_status == Ticket.RESOLVED_STATUS
    assert follow_up.title == "Resolved"
    assert follow_up.id is not None  # Persisted to DB


@pytest.mark.django_db
def test_get_and_set_ticket_status_when_status_changes_with_existing_title(base_ticket):
    """
    Branch 2: new_status != ticket.status and follow_up.title already set.
    Appends ' and <display>' to follow_up.title.
    """
    follow_up = FollowUp(
        ticket=base_ticket,
        date=timezone.now(),
        title="Assigned to agent",
    )
    old_str, old_code = get_and_set_ticket_status(Ticket.CLOSED_STATUS, base_ticket, follow_up)

    assert old_str == "Open"
    assert old_code == Ticket.OPEN_STATUS
    assert base_ticket.status == Ticket.CLOSED_STATUS
    assert follow_up.new_status == Ticket.CLOSED_STATUS
    assert follow_up.title == "Assigned to agent and Closed"


@pytest.mark.django_db
def test_get_and_set_ticket_status_same_status_with_comment(base_ticket):
    """
    Branch 3: new_status == ticket.status, follow_up.title empty, comment present.
    FollowUp title defaults to 'Comment'.
    """
    follow_up = FollowUp(
        ticket=base_ticket,
        date=timezone.now(),
        title="",
        comment="This is an internal note without status change.",
    )
    _old_str, old_code = get_and_set_ticket_status(Ticket.OPEN_STATUS, base_ticket, follow_up)

    assert old_code == Ticket.OPEN_STATUS
    assert base_ticket.status == Ticket.OPEN_STATUS
    assert follow_up.title == "Comment"


@pytest.mark.django_db
def test_get_and_set_ticket_status_same_status_without_comment(base_ticket):
    """
    Branch 4: new_status == ticket.status, follow_up.title empty, comment empty.
    FollowUp title defaults to 'Updated'.
    """
    follow_up = FollowUp(
        ticket=base_ticket,
        date=timezone.now(),
        title="",
        comment="",
    )
    _old_str, old_code = get_and_set_ticket_status(Ticket.OPEN_STATUS, base_ticket, follow_up)

    assert old_code == Ticket.OPEN_STATUS
    assert base_ticket.status == Ticket.OPEN_STATUS
    assert follow_up.title == "Updated"


@pytest.mark.django_db
def test_allowed_status_flow_unmapped_status_fallback(base_ticket):
    """
    Covers line 830-831 in src/helpdesk/models.py:
    When ticket.status is not in STATUS_CHOICES_FLOW, defaults to all choices.
    """
    base_ticket.status = 999  # Unmapped status ID
    flow = base_ticket._get_allowed_status_flow()
    assert flow == helpdesk_settings.TICKET_STATUS_CHOICES


# ---------------------------------------------------------------------------
# 4. SUBSCRIBER AND TICKET UPDATE MUTATION KILLERS
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_return_ticketccstring_and_show_subscribe_unassigned(queue):
    """Kills STD-UPDATE_TICKET-008: show_subscribe default True for unaffiliated user."""
    customer = User.objects.create_user(username="unaffil_user", email="unaffil@example.com")
    ticket = Ticket.objects.create(title="Sub Test", queue=queue, status=Ticket.OPEN_STATUS, submitter_email="submitter@example.com")
    cc_str, show_subscribe = return_ticketccstring_and_show_subscribe(customer, ticket)
    assert show_subscribe is True
    assert cc_str == ""


@pytest.mark.django_db
def test_return_ticketccstring_and_show_subscribe_assigned_user(queue):
    """Kills STD-UPDATE_TICKET-015: show_subscribe becomes False when user is assigned."""
    staff = User.objects.create_user(username="assigned_staff", email="as@example.com", is_staff=True)
    ticket = Ticket.objects.create(title="Assigned Sub Test", queue=queue, status=Ticket.OPEN_STATUS, assigned_to=staff)
    _cc_str, show_subscribe = return_ticketccstring_and_show_subscribe(staff, ticket)
    assert show_subscribe is False


@pytest.mark.django_db
def test_update_ticket_function_priority_and_status(queue):
    """Kills STD-UPDATE_TICKET-050 & STD-UPDATE_TICKET-078: update_ticket mutation killers."""
    staff = User.objects.create_superuser(username="admin_updater", email="au@example.com", password="pwd")
    ticket = Ticket.objects.create(title="Update Fn Test", queue=queue, priority=3, status=Ticket.OPEN_STATUS)
    
    update_ticket(
        user=staff,
        ticket=ticket,
        title="Admin Updated",
        comment="Resolving ticket",
        priority=1,
        new_status=Ticket.RESOLVED_STATUS,
    )
    ticket.refresh_from_db()
    assert ticket.priority == 1
    assert ticket.status == Ticket.RESOLVED_STATUS
    assert ticket.resolution == "Resolving ticket"

