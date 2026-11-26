"""
Playwright End-to-End Test Suite for UC-02: Resolve and Close an Open Ticket.

Traces to:
- Use Case: UC-02 (tests/team/e2e/use_cases.md)
- Functional Requirements: FR-03 & FR-06 (State Transition Lifecycle), FR-07 (FollowUp Audit Record)
- Actors: Staff (alice)

Test Coverage:
- Main Flow: Staff resolves an OPEN ticket (OPEN -> RESOLVED), then closes it (RESOLVED -> CLOSED)
  -> DB Ticket.status==CLOSED, 2 linked FollowUp audit records persisted.
- Alternative Flow A1: Staff marks OPEN ticket as DUPLICATE (OPEN -> DUPLICATE)
  -> DB Ticket.status==DUPLICATE, linked FollowUp audit record persisted.
- Alternative Flow A2: Staff posts FollowUp comment while retaining OPEN status
  -> FollowUp saved, Ticket.status remains OPEN.
- Exception Flow E1: Disallowed status transition (OPEN -> REOPENED)
  -> Transition rejected, Ticket.status remains unchanged.
- Exception Flow E2: Navigating to non-existent Ticket ID -> HTTP 404 Not Found response.
"""

import os

import pytest
from django.contrib.auth import get_user_model

from helpdesk.models import FollowUp, Queue, Ticket

os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
User = get_user_model()
DEFAULT_PASSWORD = os.environ.get("HELPDESK_STAFF_PASS", "Pa33w0rd")


@pytest.fixture
def staff_setup(db):
    """Sets up authenticated staff user (alice) with queue and initial open tickets."""
    alice = User.objects.create_superuser(
        username="alice",
        email="alice@example.com",
        password=DEFAULT_PASSWORD,
    )
    support_queue = Queue.objects.create(
        title="Infrastructure Ops",
        slug="infra-ops",
        allow_public_submission=True,
    )
    return {
        "staff": alice,
        "queue": support_queue,
    }


def login_staff(page, live_server, username="alice", password=None):
    """Helper to authenticate staff user via helpdesk login form."""
    pwd = password or DEFAULT_PASSWORD
    page.goto(f"{live_server.url}/login/?next=/")
    page.fill('input[name="username"]', username)
    page.fill('input[name="password"]', pwd)
    page.click('button[type="submit"]')
    page.wait_for_url(lambda url: "/login/" not in url, timeout=10000)


# ===========================================================================
# 1. MAIN FLOW: Two-Step Resolution and Closure (OPEN -> RESOLVED -> CLOSED)
# ===========================================================================


@pytest.mark.django_db(transaction=True)
def test_uc02_main_flow_resolve_and_close_ticket(live_server, page, staff_setup):
    """
    UC-02 Main Flow:
    1. Staff resolves an OPEN ticket with resolution notes -> status becomes RESOLVED (3).
    2. Staff closes the resolved ticket -> status becomes CLOSED (4).
    Verifies database state transitions and persistent FollowUp audit records.
    """
    ticket = Ticket.objects.create(
        title="Router Packet Loss in DC-West",
        queue=staff_setup["queue"],
        priority=2,
        status=Ticket.OPEN_STATUS,
    )
    login_staff(page, live_server, username="alice")

    # Step 1: Resolve the Ticket (OPEN -> RESOLVED)
    page.goto(f"{live_server.url}/tickets/{ticket.id}/")
    page.fill('#commentBox', "Root cause isolated to SFP+ optical transceiver. Replaced and verified clean traffic.")
    page.check('input[name="new_status"][value="3"]')
    page.click('#ticket-respond-form button[type="submit"]')
    page.wait_for_load_state("networkidle")

    # DB Verification Step 1 (FR-06, FR-07)
    ticket.refresh_from_db()
    assert ticket.status == Ticket.RESOLVED_STATUS, f"Expected RESOLVED (3), got {ticket.status}"
    resolve_followup = FollowUp.objects.filter(ticket=ticket, new_status=Ticket.RESOLVED_STATUS).first()
    assert resolve_followup is not None
    assert "SFP+ optical transceiver" in resolve_followup.comment

    # Step 2: Close the Resolved Ticket (RESOLVED -> CLOSED)
    page.goto(f"{live_server.url}/tickets/{ticket.id}/")
    page.fill('#commentBox', "Customer confirmed latency within SLA. Closing ticket permanently.")
    page.check('input[name="new_status"][value="4"]')
    page.click('#ticket-respond-form button[type="submit"]')
    page.wait_for_load_state("networkidle")

    # DB Verification Step 2 (FR-06, FR-07)
    ticket.refresh_from_db()
    assert ticket.status == Ticket.CLOSED_STATUS, f"Expected CLOSED (4), got {ticket.status}"
    close_followup = FollowUp.objects.filter(ticket=ticket, new_status=Ticket.CLOSED_STATUS).first()
    assert close_followup is not None
    assert "Closing ticket permanently" in close_followup.comment
    assert FollowUp.objects.filter(ticket=ticket).count() >= 2


# ===========================================================================
# 2. ALTERNATIVE FLOW A1: Mark as Duplicate (OPEN -> DUPLICATE)
# ===========================================================================


@pytest.mark.django_db(transaction=True)
def test_uc02_alt_flow_mark_as_duplicate(live_server, page, staff_setup):
    """
    UC-02 Alt Flow A1:
    Staff identifies a ticket as duplicate and marks it directly as DUPLICATE (5).
    Verifies Ticket.status == 5 and FollowUp audit entry is recorded.
    """
    ticket = Ticket.objects.create(
        title="Duplicate DHCP Server Issue",
        queue=staff_setup["queue"],
        priority=3,
        status=Ticket.OPEN_STATUS,
    )
    login_staff(page, live_server, username="alice")

    page.goto(f"{live_server.url}/tickets/{ticket.id}/")
    page.fill('#commentBox', "Duplicate of master tracking incident #1042.")
    page.check('input[name="new_status"][value="5"]')
    page.click('#ticket-respond-form button[type="submit"]')
    page.wait_for_load_state("networkidle")

    ticket.refresh_from_db()
    assert ticket.status == Ticket.DUPLICATE_STATUS, f"Expected DUPLICATE (5), got {ticket.status}"
    dup_followup = FollowUp.objects.filter(ticket=ticket, new_status=Ticket.DUPLICATE_STATUS).first()
    assert dup_followup is not None
    assert "Duplicate of master tracking incident" in dup_followup.comment


# ===========================================================================
# 3. ALTERNATIVE FLOW A2: Comment Without Status Change (Status Remains OPEN)
# ===========================================================================


@pytest.mark.django_db(transaction=True)
def test_uc02_alt_flow_comment_without_status_change(live_server, page, staff_setup):
    """
    UC-02 Alt Flow A2:
    Staff adds an interim comment while leaving the ticket in OPEN status.
    Verifies FollowUp is created and Ticket.status remains strictly OPEN (1).
    """
    ticket = Ticket.objects.create(
        title="Intermittent BGP Flapping Investigation",
        queue=staff_setup["queue"],
        priority=2,
        status=Ticket.OPEN_STATUS,
    )
    login_staff(page, live_server, username="alice")

    page.goto(f"{live_server.url}/tickets/{ticket.id}/")
    page.fill('#commentBox', "Contacted ISP NOC for peering session logs. Awaiting diagnostics.")
    page.check('input[name="new_status"][value="1"]')  # Keep OPEN
    page.click('#ticket-respond-form button[type="submit"]')
    page.wait_for_load_state("networkidle")

    ticket.refresh_from_db()
    assert ticket.status == Ticket.OPEN_STATUS
    comment_followup = FollowUp.objects.filter(ticket=ticket).latest("id")
    assert "Contacted ISP NOC" in comment_followup.comment


# ===========================================================================
# 4. EXCEPTION FLOW E1: Disallowed State Transition (OPEN -> REOPENED)
# ===========================================================================


@pytest.mark.django_db(transaction=True)
def test_uc02_exception_flow_disallowed_state_transition(live_server, page, staff_setup):
    """
    UC-02 Exception Flow E1:
    Actor verifies disallowed transitions (e.g., OPEN -> REOPENED) are strictly excluded
    from the UI workflow by TICKET_STATUS_CHOICES_FLOW.
    Verifies only valid lifecycle choices are presented and ticket remains OPEN.
    """
    ticket = Ticket.objects.create(
        title="Illegal Transition Test Ticket",
        queue=staff_setup["queue"],
        priority=3,
        status=Ticket.OPEN_STATUS,
    )
    login_staff(page, live_server, username="alice")
    page.goto(f"{live_server.url}/tickets/{ticket.id}/")

    # In UI, verify 'REOPENED' (value 2) is strictly NOT rendered for an OPEN ticket
    reopened_radio = page.locator('input[name="new_status"][value="2"]')
    assert reopened_radio.count() == 0, "Workflow Breach: REOPENED (2) must not be selectable from OPEN (1)"

    # Verify that only the allowed status flow choices are rendered (OPEN=1, RESOLVED=3, CLOSED=4, DUPLICATE=5)
    rendered_status_inputs = page.locator('#ticket-respond-form input[name="new_status"]')
    rendered_values = [rendered_status_inputs.nth(i).get_attribute("value") for i in range(rendered_status_inputs.count())]
    assert "2" not in rendered_values
    assert set(rendered_values).issubset({"1", "3", "4", "5"})

    # Ticket status remains strictly unchanged in the database
    ticket.refresh_from_db()
    assert ticket.status == Ticket.OPEN_STATUS



# ===========================================================================
# 5. EXCEPTION FLOW E2: Non-Existent Ticket ID -> HTTP 404
# ===========================================================================


@pytest.mark.django_db(transaction=True)
def test_uc02_exception_flow_non_existent_ticket_id(live_server, page, staff_setup):
    """
    UC-02 Exception Flow E2:
    Staff navigates to an invalid/non-existent Ticket ID (/tickets/999999/).
    Verifies system responds with HTTP 404 Not Found error.
    """
    login_staff(page, live_server, username="alice")
    response = page.goto(f"{live_server.url}/tickets/999999/")
    assert response.status == 404, f"Expected 404 Not Found, got HTTP {response.status}"
