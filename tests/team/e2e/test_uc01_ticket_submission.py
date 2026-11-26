"""
Playwright End-to-End Test Suite for UC-01: Submit Ticket with Priority & Initial State Enforcement.

Traces to:
- Use Case: UC-01 (tests/team/e2e/use_cases.md)
- Functional Requirements: FR-01 (Priority/Title boundaries), FR-02 (Initial State Lock), FR-03 (State Machine)
- Actors: Customer (sam), Staff (alice)

Test Coverage:
- Main Flow: Normal Ticket Submission (Queue, Title, Body, Priority 3) -> Redirect + DB status=OPEN (1)
- Alternative Flow A1: Minimum Boundary Priority (Priority 1: Critical) -> DB priority=1, status=OPEN
- Alternative Flow A2: Maximum Boundary Priority (Priority 5: Very Low) -> DB priority=5, status=OPEN
- Exception Flow E1: Empty Title -> Inline error / submission halted, DB ticket count unchanged
- Exception Flow E2: Missing Queue Selection -> Submission halted, DB ticket count unchanged
"""

import os

import pytest
from django.contrib.auth import get_user_model

from helpdesk.models import Queue, Ticket

os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
User = get_user_model()
DEFAULT_PASSWORD = os.environ.get("HELPDESK_STAFF_PASS", "Pa33w0rd")


@pytest.fixture
def test_setup(db):
    """Sets up authenticated customer and staff users with accessible queues."""
    customer = User.objects.create_user(
        username="sam",
        email="sam@example.com",
        password=DEFAULT_PASSWORD,
    )
    staff = User.objects.create_user(
        username="alice",
        email="alice@example.com",
        password=DEFAULT_PASSWORD,
        is_staff=True,
    )
    support_queue = Queue.objects.create(
        title="Network Support",
        slug="network-support",
        allow_public_submission=True,
    )
    return {
        "customer": customer,
        "staff": staff,
        "queue": support_queue,
    }


def login_user(page, live_server, username="sam", password=None):
    """Helper to authenticate a user via the helpdesk login form."""
    pwd = password or DEFAULT_PASSWORD
    page.goto(f"{live_server.url}/login/?next=/tickets/submit/")
    page.fill('input[name="username"]', username)
    page.fill('input[name="password"]', pwd)
    page.get_by_role("button", name="Log in").click()
    page.wait_for_url(lambda url: "/login/" not in url, timeout=10000)


# ===========================================================================
# 1. MAIN FLOW: Normal Ticket Submission (Priority 3 -> OPEN)
# ===========================================================================


@pytest.mark.django_db(transaction=True)
def test_uc01_main_flow_valid_submission(live_server, page, test_setup):
    """
    UC-01 Main Flow:
    Actor logs in, navigates to /tickets/submit/, fills valid inputs with Priority 3,
    and verifies UI confirmation and DB Ticket persistence with status = OPEN (1).
    """
    login_user(page, live_server, username="sam")
    page.goto(f"{live_server.url}/tickets/submit/")

    # Fill submission form
    page.select_option('select[name="queue"]', str(test_setup["queue"].id))
    page.fill('input[name="title"]', "Network Connectivity Outage in Building B")
    page.fill('textarea[name="body"]', "Workstations on subnet 10.0.4.0/24 cannot reach the gateway.")
    page.select_option('select[name="priority"]', "3")
    if page.locator('input[name="submitter_email"]').count() > 0:
        page.fill('input[name="submitter_email"]', "sam@example.com")

    initial_count = Ticket.objects.count()
    page.get_by_role("button", name="Create Ticket").click()

    # Wait for post-submission navigation away from /submit/
    page.wait_for_url(lambda url: "/tickets/submit/" not in url, timeout=10000)

    # Database Assertions (FR-01, FR-02)
    assert Ticket.objects.count() == initial_count + 1
    ticket = Ticket.objects.latest("id")
    assert ticket.title == "Network Connectivity Outage in Building B"
    assert ticket.priority == 3
    assert ticket.status == Ticket.OPEN_STATUS, f"FR-02 Failure: Expected status OPEN (1), got {ticket.status}"
    assert ticket.queue == test_setup["queue"]
    assert ticket.submitter_email == "sam@example.com" or ticket.assigned_to is None


# ===========================================================================
# 2. ALTERNATIVE FLOW A1: Minimum Boundary Priority (Priority 1 - Critical)
# ===========================================================================


@pytest.mark.django_db(transaction=True)
def test_uc01_alt_flow_minimum_boundary_priority_1(live_server, page, test_setup):
    """
    UC-01 Alt Flow A1:
    Actor submits a ticket selecting minimum boundary Priority 1 (Critical).
    Verifies DB ticket is persisted with priority = 1 and status = OPEN (1).
    """
    login_user(page, live_server, username="sam")
    page.goto(f"{live_server.url}/tickets/submit/")

    page.select_option('select[name="queue"]', str(test_setup["queue"].id))
    page.fill('input[name="title"]', "Core Firewall Kernel Panic (Critical)")
    page.fill('textarea[name="body"]', "Production traffic dropped. High urgency.")
    page.select_option('select[name="priority"]', "1")
    if page.locator('input[name="submitter_email"]').count() > 0:
        page.fill('input[name="submitter_email"]', "sam@example.com")

    initial_count = Ticket.objects.count()
    page.get_by_role("button", name="Create Ticket").click()
    page.wait_for_url(lambda url: "/tickets/submit/" not in url, timeout=10000)

    assert Ticket.objects.count() == initial_count + 1
    ticket = Ticket.objects.latest("id")
    assert ticket.priority == 1
    assert ticket.status == Ticket.OPEN_STATUS


# ===========================================================================
# 3. ALTERNATIVE FLOW A2: Maximum Boundary Priority (Priority 5 - Very Low)
# ===========================================================================


@pytest.mark.django_db(transaction=True)
def test_uc01_alt_flow_maximum_boundary_priority_5(live_server, page, test_setup):
    """
    UC-01 Alt Flow A2:
    Actor submits a ticket selecting maximum boundary Priority 5 (Very Low).
    Verifies DB ticket is persisted with priority = 5 and status = OPEN (1).
    """
    login_user(page, live_server, username="sam")
    page.goto(f"{live_server.url}/tickets/submit/")

    page.select_option('select[name="queue"]', str(test_setup["queue"].id))
    page.fill('input[name="title"]', "Minor Typo on Internal Documentation Portal")
    page.fill('textarea[name="body"]', "Spelling error in FAQ header.")
    page.select_option('select[name="priority"]', "5")
    if page.locator('input[name="submitter_email"]').count() > 0:
        page.fill('input[name="submitter_email"]', "sam@example.com")

    initial_count = Ticket.objects.count()
    page.get_by_role("button", name="Create Ticket").click()

    page.wait_for_url(lambda url: "/tickets/submit/" not in url, timeout=10000)

    assert Ticket.objects.count() == initial_count + 1
    ticket = Ticket.objects.latest("id")
    assert ticket.priority == 5
    assert ticket.status == Ticket.OPEN_STATUS


# ===========================================================================
# 4. EXCEPTION FLOW E1: Empty Title Rejection
# ===========================================================================


@pytest.mark.django_db(transaction=True)
def test_uc01_exception_flow_empty_title(live_server, page, test_setup):
    """
    UC-01 Exception Flow E1:
    Actor leaves Title field blank.
    Verifies submission is halted, UI displays validation error or remains on submit page,
    and DB ticket count remains strictly unchanged.
    """
    login_user(page, live_server, username="sam")
    page.goto(f"{live_server.url}/tickets/submit/")

    page.select_option('select[name="queue"]', str(test_setup["queue"].id))
    page.fill('input[name="title"]', "")  # Empty title
    page.fill('textarea[name="body"]', "Body description without title.")
    page.select_option('select[name="priority"]', "3")
    if page.locator('input[name="submitter_email"]').count() > 0:
        page.fill('input[name="submitter_email"]', "sam@example.com")

    initial_count = Ticket.objects.count()

    # Disable HTML5 client-side validation on ticket form to test server-side boundary enforcement
    ticket_form = page.locator('form').filter(has=page.locator('input[name="title"]'))
    ticket_form.evaluate('el => el.setAttribute("novalidate", "novalidate")')
    page.get_by_role("button", name="Create Ticket").click()

    # Page should remain on /tickets/submit/ with validation message
    page.wait_for_timeout(1000)
    assert "/tickets/submit/" in page.url

    # Zero database changes
    assert Ticket.objects.count() == initial_count


# ===========================================================================
# 5. EXCEPTION FLOW E2: Missing Queue Rejection
# ===========================================================================


@pytest.mark.django_db(transaction=True)
def test_uc01_exception_flow_missing_queue(live_server, page, test_setup):
    """
    UC-01 Exception Flow E2:
    Actor attempts submission without selecting an active queue.
    Verifies rejection and zero DB persistence.
    """
    login_user(page, live_server, username="sam")
    page.goto(f"{live_server.url}/tickets/submit/")

    page.fill('input[name="title"]', "Queue-less Ticket Attempt")
    page.fill('textarea[name="body"]', "Should not be persisted.")
    if page.locator('input[name="submitter_email"]').count() > 0:
        page.fill('input[name="submitter_email"]', "sam@example.com")

    initial_count = Ticket.objects.count()

    ticket_form = page.locator('form').filter(has=page.locator('input[name="title"]'))
    # Force queue option to empty via DOM manipulation
    page.evaluate('document.querySelector(\'select[name="queue"]\').value = ""')
    ticket_form.evaluate('el => el.setAttribute("novalidate", "novalidate")')
    page.get_by_role("button", name="Create Ticket").click()

    page.wait_for_timeout(1000)
    assert "/tickets/submit/" in page.url
    assert Ticket.objects.count() == initial_count
