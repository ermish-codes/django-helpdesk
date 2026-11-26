"""
Unit Test Suite for Business Rule 2 (BR-02): Initial State Enforcement and Customer Isolation.

Enforces:
- FR-02: Initial state lock: new tickets are created strictly as OPEN (1),
  and modifier fields (resolution, on_hold, merged_to) are dropped or blocked on creation.
- FR-04: Customer ticket isolation: non-staff customers are restricted to own tickets;
  unauthenticated requests yield empty querysets; staff access is governed by permissions.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db.models import Q

from helpdesk import settings as helpdesk_settings
from helpdesk.forms import PublicTicketForm, TicketForm
from helpdesk.models import Queue, Ticket
from helpdesk.user import HelpdeskUser

User = get_user_model()


@pytest.fixture
def queue(db):
    return Queue.objects.create(
        title="General Support",
        slug="general-support",
        allow_public_submission=True,
    )


@pytest.fixture
def private_queue(db):
    return Queue.objects.create(
        title="Internal Queue",
        slug="internal-queue",
        allow_public_submission=False,
    )


@pytest.fixture
def customer_user(db):
    return User.objects.create_user(
        username="customer_sam",
        email="sam@example.com",
        password="password123",
        is_staff=False,
        is_superuser=False,
    )


@pytest.fixture
def other_customer(db):
    return User.objects.create_user(
        username="customer_bob",
        email="bob@example.com",
        password="password123",
        is_staff=False,
        is_superuser=False,
    )


@pytest.fixture
def staff_user(db):
    return User.objects.create_user(
        username="staff_alice",
        email="alice@example.com",
        password="password123",
        is_staff=True,
        is_superuser=False,
    )


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser(
        username="admin_root",
        email="admin@example.com",
        password="password123",
    )


# ---------------------------------------------------------------------------
# 1. INITIAL STATE ENFORCEMENT & PROTECTED FIELD LOCK (FR-02)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_public_form_creation_forces_open_status(queue):
    """
    FR-02: PublicTicketForm enforces initial status as OPEN (1)
    (src/helpdesk/forms.py:433).
    """
    form_data = {
        "queue": queue.id,
        "title": "Bug Report: Initial Status Test",
        "body": "Verifying ticket status on creation.",
        "priority": 3,
        "submitter_email": "customer@example.com",
        "status": Ticket.RESOLVED_STATUS,  # Attempting to bypass initial status
    }
    form = PublicTicketForm(data=form_data)
    form.fields["queue"].choices = [(queue.id, queue.title)]
    assert form.is_valid(), f"Form errors: {form.errors}"

    ticket = form.save(user=None)
    assert ticket.status == Ticket.OPEN_STATUS, f"Expected status {Ticket.OPEN_STATUS}, got {ticket.status}"
    assert ticket.resolution is None or ticket.resolution == ""
    assert ticket.on_hold is False


@pytest.mark.django_db
def test_staff_ticket_form_creation_drops_resolution_and_on_hold(queue, staff_user):
    """
    FR-02: Creating a ticket via staff TicketForm cannot initialize with
    resolution or on_hold pre-set.
    """
    form_data = {
        "queue": queue.id,
        "title": "Staff Submission Initial State",
        "body": "Checking staff form creation defaults.",
        "priority": 2,
        "resolution": "Should be ignored or absent",
        "on_hold": True,
    }
    form = TicketForm(data=form_data)
    form.fields["queue"].choices = [(queue.id, queue.title)]
    assert form.is_valid(), f"Form errors: {form.errors}"

    ticket = form.save(user=staff_user)
    assert ticket.status == Ticket.OPEN_STATUS
    assert ticket.on_hold is False
    assert ticket.resolution is None or ticket.resolution == ""


# ---------------------------------------------------------------------------
# 2. CUSTOMER TICKET ISOLATION (FR-04, src/helpdesk/user.py)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_anonymous_user_accessible_tickets_q_is_empty():
    """Unauthenticated users receive Q(pk__in=[]) matching zero tickets."""
    anon = AnonymousUser()
    huser = HelpdeskUser(anon)
    q_filter = huser.accessible_tickets_q()
    assert q_filter == Q(pk__in=[])
    assert Ticket.objects.filter(q_filter).count() == 0


@pytest.mark.django_db
def test_superuser_accessible_tickets_q_is_unrestricted(superuser):
    """Superuser receives unrestricted Q() filter covering all tickets."""
    huser = HelpdeskUser(superuser)
    assert huser.accessible_tickets_q() == Q()


@pytest.mark.django_db
def test_customer_isolation_cannot_access_unassigned_private_tickets(
    private_queue, customer_user, other_customer
):
    """
    FR-04: Non-staff customer can only see tickets assigned to them in private queues,
    and cannot view tickets belonging to or assigned to other customers.
    """
    ticket_bob = Ticket.objects.create(
        title="Bob Private Ticket",
        queue=private_queue,
        assigned_to=other_customer,
        status=Ticket.OPEN_STATUS,
    )
    ticket_sam = Ticket.objects.create(
        title="Sam Private Ticket",
        queue=private_queue,
        assigned_to=customer_user,
        status=Ticket.OPEN_STATUS,
    )

    huser_sam = HelpdeskUser(customer_user)
    accessible = huser_sam.accessible_tickets()

    # Sam can see own ticket, but Bob's ticket is strictly excluded
    assert ticket_sam in accessible
    assert ticket_bob not in accessible

    # Direct can_access_ticket check
    assert huser_sam.can_access_ticket(ticket_sam) is True
    assert huser_sam.can_access_ticket(ticket_bob) is False


@pytest.mark.django_db
def test_customer_cannot_access_ticket_assigned_to_none_in_restricted_queue(
    private_queue, customer_user
):
    """An unassigned ticket in a restricted queue is inaccessible to customers."""
    unassigned_ticket = Ticket.objects.create(
        title="Unassigned Restricted",
        queue=private_queue,
        assigned_to=None,
        status=Ticket.OPEN_STATUS,
    )
    huser = HelpdeskUser(customer_user)
    assert huser.can_access_ticket(unassigned_ticket) is False
    assert unassigned_ticket not in huser.accessible_tickets()


@pytest.mark.django_db
def test_accessible_tickets_q_with_per_queue_permission_enabled(private_queue, monkeypatch):
    """Covers line 83: reachable |= Q(queue__permission_name__in=...)"""
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ENABLE_PER_QUEUE_STAFF_PERMISSION", True)
    monkeypatch.setattr(helpdesk_settings, "HELPDESK_ALLOW_NON_STAFF_TICKET_UPDATE", False)
    user = User.objects.create_user(username="perm_user", email="pu@example.com")
    huser = HelpdeskUser(user)
    q_filter = huser.accessible_tickets_q()
    assert "queue__permission_name__in" in str(q_filter)

