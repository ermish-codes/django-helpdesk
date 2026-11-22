"""
Unit Test Suite for Business Rule 1 (BR-01): Priority Range and Title Boundary Limits.

Enforces:
- FR-01: Priority values must be strictly validated between 1 and 5.
- FR-03: Ticket title must be between 1 and 200 characters.
- Model-level save() truncation behavior on title lengths > 200.
"""

import pytest
from django import forms
from django.contrib.auth import get_user_model
from helpdesk.forms import PublicTicketForm, TicketForm
from helpdesk.models import Queue, Ticket

User = get_user_model()


@pytest.fixture
def queue(db):
    return Queue.objects.create(
        title="Support Queue",
        slug="support-queue",
        allow_public_submission=True,
    )


# ---------------------------------------------------------------------------
# 1. PRIORITY BOUNDARY TESTS (3-Point BVA around min=1 and max=5)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.parametrize(
    "priority_val",
    [
        1,  # Exact min boundary
        2,  # Just above min boundary
        3,  # Interior nominal value
        4,  # Just below max boundary
        5,  # Exact max boundary
    ],
)
def test_priority_boundary_valid_inputs(queue, priority_val):
    """BVA Valid: Priority in 1..5 is accepted by PublicTicketForm."""
    form_data = {
        "queue": queue.id,
        "title": "Valid Priority Ticket",
        "body": "Detailed issue description for testing priority boundary.",
        "priority": priority_val,
        "submitter_email": "customer@example.com",
    }
    form = PublicTicketForm(data=form_data)
    form.fields["queue"].choices = [(queue.id, queue.title)]
    assert form.is_valid(), f"Expected valid for priority {priority_val}, errors: {form.errors}"
    assert form.cleaned_data["priority"] == str(priority_val)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "invalid_priority",
    [
        0,   # Just below min boundary (BVA)
        -1,  # Substantially below min (EP)
        6,   # Just above max boundary (BVA)
        99,  # Substantially above max (EP)
        "critical",  # Non-integer type (EP)
        "",  # Missing/empty value
    ],
)
def test_priority_boundary_invalid_inputs(queue, invalid_priority):
    """BVA/EP Invalid: Priority outside 1..5 or non-integer is rejected with validation error."""
    form_data = {
        "queue": queue.id,
        "title": "Invalid Priority Ticket",
        "body": "Detailed issue description.",
        "priority": invalid_priority,
        "submitter_email": "customer@example.com",
    }
    form = PublicTicketForm(data=form_data)
    form.fields["queue"].choices = [(queue.id, queue.title)]
    assert not form.is_valid()
    assert "priority" in form.errors, f"Expected priority error for {invalid_priority}, got {form.errors}"


# ---------------------------------------------------------------------------
# 2. TITLE BOUNDARY TESTS (3-Point BVA around min=1 and max=200)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.parametrize(
    "title_length",
    [
        1,    # Exact min length boundary ("A")
        2,    # Just above min length ("AA")
        100,  # Nominal interior length
        199,  # Just below max length
        200,  # Exact max length boundary
    ],
)
def test_title_boundary_valid_lengths(queue, title_length):
    """BVA Valid: Title between 1 and 200 chars is accepted by PublicTicketForm."""
    title_str = "X" * title_length
    form_data = {
        "queue": queue.id,
        "title": title_str,
        "body": "Detailed body description.",
        "priority": 3,
        "submitter_email": "customer@example.com",
    }
    form = PublicTicketForm(data=form_data)
    form.fields["queue"].choices = [(queue.id, queue.title)]
    assert form.is_valid(), f"Expected valid for title length {title_length}, errors: {form.errors}"
    assert form.cleaned_data["title"] == title_str


@pytest.mark.django_db
@pytest.mark.parametrize(
    "invalid_title,expected_error_field",
    [
        ("", "title"),          # Just below min length (0 chars, required field)
        ("   ", "title"),       # Whitespace-only string
        ("X" * 201, "title"),   # Just above max length (201 chars, BVA)
        ("X" * 300, "title"),   # Substantially above max length (EP)
    ],
)
def test_title_boundary_invalid_lengths(queue, invalid_title, expected_error_field):
    """BVA/EP Invalid: Empty string or length > 200 chars is rejected by form."""
    form_data = {
        "queue": queue.id,
        "title": invalid_title,
        "body": "Detailed body description.",
        "priority": 3,
        "submitter_email": "customer@example.com",
    }
    form = PublicTicketForm(data=form_data)
    form.fields["queue"].choices = [(queue.id, queue.title)]
    assert not form.is_valid()
    assert expected_error_field in form.errors


# ---------------------------------------------------------------------------
# 3. MODEL-LEVEL SAVE TRUNCATION & VALIDATION (src/helpdesk/models.py:647-648)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_model_save_truncates_title_exceeding_200_chars(queue):
    """
    Direct Model Rule: Ticket.save() explicitly truncates titles > 200 chars
    to 197 chars + '...' (src/helpdesk/models.py:647-648).
    """
    long_title = "A" * 250
    ticket = Ticket(
        queue=queue,
        title=long_title,
        priority=3,
        status=Ticket.OPEN_STATUS,
    )
    ticket.save()

    assert len(ticket.title) == 200
    assert ticket.title == ("A" * 197) + "..."
    assert ticket.title.endswith("...")


@pytest.mark.django_db
def test_model_save_preserves_title_under_200_chars(queue):
    """Titles <= 200 chars are saved verbatim without truncation."""
    exact_200_title = "B" * 200
    ticket = Ticket(
        queue=queue,
        title=exact_200_title,
        priority=3,
        status=Ticket.OPEN_STATUS,
    )
    ticket.save()

    assert len(ticket.title) == 200
    assert ticket.title == exact_200_title
    assert not ticket.title.endswith("...")


# ---------------------------------------------------------------------------
# 4. MANDATORY QUEUE BOUNDARY TEST
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_missing_queue_is_rejected():
    """Form requires a non-empty, valid queue selection."""
    form_data = {
        "queue": "",
        "title": "Valid Title",
        "body": "Valid Body",
        "priority": 3,
        "submitter_email": "customer@example.com",
    }
    form = PublicTicketForm(data=form_data)
    form.fields["queue"].choices = []
    assert not form.is_valid()
    assert "queue" in form.errors


@pytest.mark.django_db
def test_user_settings_str_representation():
    """Kills STD-MODELS-001: Verifies UserSettings.__str__ format."""
    from django.contrib.auth import get_user_model
    from helpdesk.models import UserSettings
    user = get_user_model().objects.create_user(username="settings_user", email="su@example.com")
    settings = UserSettings.objects.get(user=user)
    assert str(settings) == f"Preferences for {user}"




@pytest.mark.django_db
def test_ticket_get_absolute_url(queue):
    """Kills STD-MODELS-141: Verifies Ticket.get_absolute_url resolution."""
    ticket = Ticket.objects.create(title="URL Test", queue=queue, status=Ticket.OPEN_STATUS)
    url = ticket.get_absolute_url()
    assert url is not None
    assert str(ticket.id) in url


def test_get_markdown_empty_input():
    """Kills STD-MODELS-001: get_markdown must return empty string for empty input."""
    from helpdesk.models import get_markdown
    assert get_markdown("") == ""
    assert get_markdown(None) == ""


def test_ticket_queue_and_id_from_query_helper():
    """Kills STD-MODELS-141: Ticket.queue_and_id_from_query correctly splits slug and id."""
    slug, t_id = Ticket.queue_and_id_from_query("support-ops-105")
    assert slug == "support-ops"
    assert t_id == "105"



