import base64
import json
import os
import pathlib
import pytest
import requests

BASE_URL = "http://localhost:8000"
STAFF_AUTH = (os.environ.get("HELPDESK_STAFF_USER", "admin"), os.environ.get("HELPDESK_STAFF_PASS", ""))
CUSTOMER_AUTH = (os.environ.get("HELPDESK_CUSTOMER_USER", "sam"), os.environ.get("HELPDESK_CUSTOMER_PASS", ""))

if not os.environ.get("HELPDESK_STAFF_PASS"):
    pytest.skip("Set HELPDESK_STAFF_PASS to run API tests", allow_module_level=True)

DATA_PATH = pathlib.Path(__file__).parent.parent / "datagen" / "generated_data.json"
DEFAULT_QUEUE = 1

with open(DATA_PATH, "r", encoding="utf-8") as f:
    GENERATED = json.load(f)


@pytest.fixture
def staff_ticket():
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "Fixture Ticket",
        "description": "Temporary ticket for fixture testing",
        "priority": 3,
    }
    response = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=STAFF_AUTH)
    assert response.status_code == 201, f"expected 201 got {response.status_code}: {response.text}"
    ticket_id = response.json().get("id")
    yield ticket_id
    requests.delete(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)


# POSITIVE / RBAC
def test_staff_can_list_tickets():
    response = requests.get(f"{BASE_URL}/api/tickets/", auth=STAFF_AUTH)
    assert response.status_code == 200, f"expected 200 got {response.status_code}: {response.text}"


def test_customer_cannot_list_tickets():
    response = requests.get(f"{BASE_URL}/api/tickets/", auth=CUSTOMER_AUTH)
    assert response.status_code == 403, f"expected 403 got {response.status_code}: {response.text}"


def test_customer_can_list_own_tickets():
    response = requests.get(f"{BASE_URL}/api/user_tickets/", auth=CUSTOMER_AUTH)
    assert response.status_code == 200, f"expected 200 got {response.status_code}: {response.text}"


# POST CREATION
def test_staff_can_create_ticket():
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "Staff Created Ticket",
        "description": "Testing ticket creation by staff",
        "priority": 3,
    }
    response = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=STAFF_AUTH)
    assert response.status_code == 201, f"expected 201 got {response.status_code}: {response.text}"
    assert "id" in response.json() and response.json()["id"] is not None, f"expected id in response, got: {response.json()}"
    ticket_id = response.json()["id"]
    requests.delete(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)


def test_customer_cannot_create_ticket():
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "Customer Attempted Ticket",
        "description": "Testing customer ticket creation forbidden",
        "priority": 3,
    }
    response = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=CUSTOMER_AUTH)
    assert response.status_code == 403, f"expected 403 got {response.status_code}: {response.text}"


def test_post_forces_open_status():
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "Test Force Open Status",
        "description": "Testing if status=4 is forced to 1",
        "priority": 3,
        "status": 4,
    }
    response = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=STAFF_AUTH)
    assert response.status_code == 201, f"expected 201 got {response.status_code}: {response.text}"
    ticket_id = response.json().get("id")
    try:
        resp_get = requests.get(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)
        assert resp_get.status_code == 200, f"expected 200 got {resp_get.status_code}: {resp_get.text}"
        assert resp_get.json().get("status") == 1, f"expected 1 got {resp_get.json().get('status')}"
    finally:
        requests.delete(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)


def test_post_drops_resolution_and_on_hold():
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "Test Dropped Fields",
        "description": "Testing dropped resolution and on_hold",
        "priority": 3,
        "resolution": "Dropped Resolution",
        "on_hold": True,
    }
    response = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=STAFF_AUTH)
    assert response.status_code == 201, f"expected 201 got {response.status_code}: {response.text}"
    ticket_id = response.json().get("id")
    try:
        resp_get = requests.get(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)
        assert resp_get.status_code == 200, f"expected 200 got {resp_get.status_code}: {resp_get.text}"
        data = resp_get.json()
        assert data.get("resolution") is None, f"expected None got {data.get('resolution')}"
        assert data.get("on_hold") is False, f"expected False got {data.get('on_hold')}"
    finally:
        requests.delete(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)


# PRIORITY BOUNDARY
@pytest.mark.parametrize("priority_val", [v for v in GENERATED["priority"]["bva"] if 1 <= v <= 5])
def test_priority_boundary_valid(priority_val):
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": f"Valid Priority {priority_val}",
        "description": "Boundary test valid priority",
        "priority": priority_val,
    }
    response = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=STAFF_AUTH)
    assert response.status_code == 201, f"expected 201 got {response.status_code}: {response.text}"
    ticket_id = response.json().get("id")
    requests.delete(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)


@pytest.mark.parametrize("priority_val", [v for v in GENERATED["priority"]["bva"] if v < 1 or v > 5])
def test_priority_boundary_invalid(priority_val):
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": f"Invalid Priority {priority_val}",
        "description": "Boundary test invalid priority",
        "priority": priority_val,
    }
    response = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=STAFF_AUTH)
    assert response.status_code == 400, f"expected 400 got {response.status_code}: {response.text}"


# TITLE BOUNDARY
@pytest.mark.parametrize(
    "title_val,expected_status",
    [
        (GENERATED["title"]["bva"][0], 400),  # "" (empty)
        (GENERATED["title"]["bva"][1], 201),  # "A" (1 char)
        (GENERATED["title"]["bva"][4], 201),  # 200 chars
        (GENERATED["title"]["bva"][5], 400),  # 201 chars
    ],
)
def test_title_boundary(title_val, expected_status):
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": title_val,
        "description": "Boundary test title length",
        "priority": 3,
    }
    response = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=STAFF_AUTH)
    assert response.status_code == expected_status, f"expected {expected_status} got {response.status_code}: {response.text}"
    if response.status_code == 201:
        ticket_id = response.json().get("id")
        requests.delete(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)


# STATUS VALIDATION
@pytest.mark.parametrize("status_val", [1, 2, 3, 4, 5])
def test_patch_valid_status_choices(staff_ticket, status_val):
    response = requests.patch(f"{BASE_URL}/api/tickets/{staff_ticket}/", json={"status": status_val}, auth=STAFF_AUTH)
    assert response.status_code == 200, f"expected 200 got {response.status_code}: {response.text}"
    assert response.json().get("status") == status_val


def test_patch_invalid_status_choice(staff_ticket):
    response = requests.patch(f"{BASE_URL}/api/tickets/{staff_ticket}/", json={"status": 99}, auth=STAFF_AUTH)
    assert response.status_code == 400, f"expected 400 got {response.status_code}: {response.text}"


def test_patch_invalid_status_zero(staff_ticket):
    response = requests.patch(f"{BASE_URL}/api/tickets/{staff_ticket}/", json={"status": 0}, auth=STAFF_AUTH)
    assert response.status_code == 400, f"expected 400 got {response.status_code}: {response.text}"


# KNOWN DEFECTS
def test_defect_api_bypasses_state_machine(staff_ticket):
    # Known defect: API allows CLOSED(4) -> OPEN(1)
    # See GitHub Issue #1 and docs/test_basis.md TB-02
    # create ticket, PATCH status=4, then PATCH status=1
    # assert both return 200
    # assert final status == 1 (documents the bug; when fixed, this test must be updated to assert 400)
    resp_close = requests.patch(f"{BASE_URL}/api/tickets/{staff_ticket}/", json={"status": 4}, auth=STAFF_AUTH)
    assert resp_close.status_code == 200, f"expected 200 got {resp_close.status_code}: {resp_close.text}"

    resp_open = requests.patch(f"{BASE_URL}/api/tickets/{staff_ticket}/", json={"status": 1}, auth=STAFF_AUTH)
    assert resp_open.status_code == 200, f"expected 200 got {resp_open.status_code}: {resp_open.text}"

    resp_get = requests.get(f"{BASE_URL}/api/tickets/{staff_ticket}/", auth=STAFF_AUTH)
    assert resp_get.status_code == 200, f"expected 200 got {resp_get.status_code}: {resp_get.text}"
    assert resp_get.json().get("status") == 1, f"expected status 1 got {resp_get.json().get('status')}"


def test_defect_api_status_change_no_followup(staff_ticket):
    # Known defect: API PATCH does not create FollowUp
    # See GitHub Issue #2 and docs/test_basis.md TB-03
    # create ticket, GET followup count via GET /api/tickets/{id}/ (look for followup_set or query FollowUp endpoint)
    # PATCH status=3
    # GET again, assert followup count unchanged (documents the bug)
    resp_initial = requests.get(f"{BASE_URL}/api/tickets/{staff_ticket}/", auth=STAFF_AUTH)
    assert resp_initial.status_code == 200, f"expected 200 got {resp_initial.status_code}: {resp_initial.text}"
    initial_followup_count = len(resp_initial.json().get("followup_set", []))

    resp_patch = requests.patch(f"{BASE_URL}/api/tickets/{staff_ticket}/", json={"status": 3}, auth=STAFF_AUTH)
    assert resp_patch.status_code == 200, f"expected 200 got {resp_patch.status_code}: {resp_patch.text}"

    resp_after = requests.get(f"{BASE_URL}/api/tickets/{staff_ticket}/", auth=STAFF_AUTH)
    assert resp_after.status_code == 200, f"expected 200 got {resp_after.status_code}: {resp_after.text}"
    after_followup_count = len(resp_after.json().get("followup_set", []))

    assert after_followup_count == initial_followup_count, f"expected followup count {initial_followup_count} got {after_followup_count}"

