"""
REST API Integration Test Suite for django-helpdesk Ticket Management.

Refactored to use Django REST Framework's APIClient in-memory test runner (Option A).
Eliminates background runserver dependencies, split-brain database issues, and SQLite locks.
"""

import json
import pathlib
import time
import uuid
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from helpdesk.models import Queue, Ticket, FollowUp

User = get_user_model()
DATA_PATH = pathlib.Path(__file__).parent.parent / "datagen" / "generated_data.json"
DEFAULT_QUEUE = 1

with open(DATA_PATH, "r", encoding="utf-8") as f:
    GENERATED = json.load(f)


@pytest.fixture(autouse=True)
def setup_api_env(db):
    """Sets up the test database environment with staff, customer, and default queue."""
    admin, _ = User.objects.get_or_create(
        username="admin",
        defaults={"email": "admin@example.com", "is_staff": True, "is_superuser": True},
    )
    admin.set_password("Pa33w0rd")
    admin.is_staff = True
    admin.is_superuser = True
    admin.save()

    sam, _ = User.objects.get_or_create(
        username="sam",
        defaults={"email": "sam@example.com", "is_staff": False},
    )
    sam.set_password("Pa33w0rd")
    sam.is_staff = False
    sam.save()

    queue, _ = Queue.objects.get_or_create(
        id=DEFAULT_QUEUE,
        defaults={"title": "Default Queue", "slug": "default-queue", "allow_public_submission": True},
    )
    return {"admin": admin, "sam": sam, "queue": queue}


@pytest.fixture
def staff_client(setup_api_env):
    """DRF APIClient authenticated as staff user (admin)."""
    client = APIClient()
    client.force_authenticate(user=setup_api_env["admin"])
    return client


@pytest.fixture
def customer_client(setup_api_env):
    """DRF APIClient authenticated as non-staff customer user (sam)."""
    client = APIClient()
    client.force_authenticate(user=setup_api_env["sam"])
    return client


@pytest.fixture
def anon_client():
    """Unauthenticated DRF APIClient."""
    return APIClient()


@pytest.fixture
def staff_ticket(staff_client):
    """Creates a temporary ticket via API and returns its ID."""
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "Fixture Ticket",
        "description": "Temporary ticket for fixture testing",
        "priority": 3,
    }
    response = staff_client.post("/api/tickets/", payload, format="json")
    assert response.status_code == 201, f"expected 201 got {response.status_code}: {response.data}"
    ticket_id = response.json().get("id")
    yield ticket_id
    try:
        staff_client.delete(f"/api/tickets/{ticket_id}/")
    except Exception:
        pass


# ===========================================================================
# 1. POSITIVE / RBAC TESTS
# ===========================================================================


@pytest.mark.django_db
def test_staff_can_list_tickets(staff_client):
    response = staff_client.get("/api/tickets/")
    assert response.status_code == 200, f"expected 200 got {response.status_code}: {response.data}"


@pytest.mark.django_db
def test_customer_cannot_list_tickets(customer_client):
    response = customer_client.get("/api/tickets/")
    assert response.status_code == 403, f"expected 403 got {response.status_code}: {response.data}"


@pytest.mark.django_db
def test_customer_can_list_own_tickets(customer_client):
    response = customer_client.get("/api/user_tickets/")
    assert response.status_code == 200, f"expected 200 got {response.status_code}: {response.data}"


# ===========================================================================
# 2. POST CREATION TESTS
# ===========================================================================


@pytest.mark.django_db
def test_staff_can_create_ticket(staff_client):
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "Staff Created Ticket",
        "description": "Testing ticket creation by staff",
        "priority": 3,
    }
    response = staff_client.post("/api/tickets/", payload, format="json")
    assert response.status_code == 201, f"expected 201 got {response.status_code}: {response.data}"
    assert "id" in response.json() and response.json()["id"] is not None, f"expected id in response, got: {response.json()}"
    ticket_id = response.json()["id"]
    staff_client.delete(f"/api/tickets/{ticket_id}/")


@pytest.mark.django_db
def test_customer_cannot_create_ticket(customer_client):
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "Customer Attempted Ticket",
        "description": "Testing customer ticket creation forbidden",
        "priority": 3,
    }
    response = customer_client.post("/api/tickets/", payload, format="json")
    assert response.status_code == 403, f"expected 403 got {response.status_code}: {response.data}"


@pytest.mark.django_db
def test_post_forces_open_status(staff_client):
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "Test Force Open Status",
        "description": "Testing if status=4 is forced to 1",
        "priority": 3,
        "status": 4,
    }
    response = staff_client.post("/api/tickets/", payload, format="json")
    assert response.status_code == 201, f"expected 201 got {response.status_code}: {response.data}"
    ticket_id = response.json().get("id")
    try:
        resp_get = staff_client.get(f"/api/tickets/{ticket_id}/")
        assert resp_get.status_code == 200, f"expected 200 got {resp_get.status_code}: {resp_get.data}"
        assert resp_get.json().get("status") == 1, f"expected 1 got {resp_get.json().get('status')}"
    finally:
        staff_client.delete(f"/api/tickets/{ticket_id}/")


@pytest.mark.django_db
def test_post_drops_resolution_and_on_hold(staff_client):
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "Test Dropped Fields",
        "description": "Testing dropped resolution and on_hold",
        "priority": 3,
        "resolution": "Dropped Resolution",
        "on_hold": True,
    }
    response = staff_client.post("/api/tickets/", payload, format="json")
    assert response.status_code == 201, f"expected 201 got {response.status_code}: {response.data}"
    ticket_id = response.json().get("id")
    try:
        resp_get = staff_client.get(f"/api/tickets/{ticket_id}/")
        assert resp_get.status_code == 200, f"expected 200 got {resp_get.status_code}: {resp_get.data}"
        data = resp_get.json()
        assert data.get("resolution") is None, f"expected None got {data.get('resolution')}"
        assert data.get("on_hold") is False, f"expected False got {data.get('on_hold')}"
    finally:
        staff_client.delete(f"/api/tickets/{ticket_id}/")


# ===========================================================================
# 3. PRIORITY BOUNDARY TESTS (BVA)
# ===========================================================================


@pytest.mark.django_db
@pytest.mark.parametrize("priority_val", [v for v in GENERATED["priority"]["bva"] if 1 <= v <= 5])
def test_priority_boundary_valid(staff_client, priority_val):
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": f"Valid Priority {priority_val}",
        "description": "Boundary test valid priority",
        "priority": priority_val,
    }
    response = staff_client.post("/api/tickets/", payload, format="json")
    assert response.status_code == 201, f"expected 201 got {response.status_code}: {response.data}"
    ticket_id = response.json().get("id")
    staff_client.delete(f"/api/tickets/{ticket_id}/")


@pytest.mark.django_db
@pytest.mark.parametrize("priority_val", [v for v in GENERATED["priority"]["bva"] if v < 1 or v > 5])
def test_priority_boundary_invalid(staff_client, priority_val):
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": f"Invalid Priority {priority_val}",
        "description": "Boundary test invalid priority",
        "priority": priority_val,
    }
    response = staff_client.post("/api/tickets/", payload, format="json")
    assert response.status_code == 400, f"expected 400 got {response.status_code}: {response.data}"


# ===========================================================================
# 4. TITLE BOUNDARY TESTS (BVA)
# ===========================================================================


@pytest.mark.django_db
@pytest.mark.parametrize(
    "title_val,expected_status",
    [
        (GENERATED["title"]["bva"][0], 400),  # "" (empty)
        (GENERATED["title"]["bva"][1], 201),  # "A" (1 char)
        (GENERATED["title"]["bva"][4], 201),  # 200 chars
        (GENERATED["title"]["bva"][5], 400),  # 201 chars
    ],
)
def test_title_boundary(staff_client, title_val, expected_status):
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": title_val,
        "description": "Boundary test title length",
        "priority": 3,
    }
    response = staff_client.post("/api/tickets/", payload, format="json")
    assert response.status_code == expected_status, f"expected {expected_status} got {response.status_code}: {response.data}"
    if response.status_code == 201:
        ticket_id = response.json().get("id")
        staff_client.delete(f"/api/tickets/{ticket_id}/")


# ===========================================================================
# 5. STATUS VALIDATION TESTS
# ===========================================================================


@pytest.mark.django_db
@pytest.mark.parametrize("status_val", [1, 2, 3, 4, 5])
def test_patch_valid_status_choices(staff_client, staff_ticket, status_val):
    response = staff_client.patch(f"/api/tickets/{staff_ticket}/", {"status": status_val}, format="json")
    assert response.status_code == 200, f"expected 200 got {response.status_code}: {response.data}"
    assert response.json().get("status") == status_val


@pytest.mark.django_db
def test_patch_invalid_status_choice(staff_client, staff_ticket):
    response = staff_client.patch(f"/api/tickets/{staff_ticket}/", {"status": 99}, format="json")
    assert response.status_code == 400, f"expected 400 got {response.status_code}: {response.data}"


@pytest.mark.django_db
def test_patch_invalid_status_zero(staff_client, staff_ticket):
    response = staff_client.patch(f"/api/tickets/{staff_ticket}/", {"status": 0}, format="json")
    assert response.status_code == 400, f"expected 400 got {response.status_code}: {response.data}"


# ===========================================================================
# 6. KNOWN DEFECT CHARACTERIZATION TESTS (DEF-01, DEF-02)
# ===========================================================================


@pytest.mark.django_db
def test_defect_api_bypasses_state_machine(staff_client, staff_ticket):
    """
    Known defect: API allows CLOSED(4) -> OPEN(1)
    See GitHub Issue #1 and docs/test_basis.md TB-02.
    Asserts current baseline buggy behavior (patch returns 200).
    """
    resp_close = staff_client.patch(f"/api/tickets/{staff_ticket}/", {"status": 4}, format="json")
    assert resp_close.status_code == 200, f"expected 200 got {resp_close.status_code}: {resp_close.data}"

    resp_open = staff_client.patch(f"/api/tickets/{staff_ticket}/", {"status": 1}, format="json")
    assert resp_open.status_code == 200, f"expected 200 got {resp_open.status_code}: {resp_open.data}"

    resp_get = staff_client.get(f"/api/tickets/{staff_ticket}/")
    assert resp_get.status_code == 200, f"expected 200 got {resp_get.status_code}: {resp_get.data}"
    assert resp_get.json().get("status") == 1, f"expected status 1 got {resp_get.json().get('status')}"


@pytest.mark.django_db
def test_defect_api_status_change_no_followup(staff_client, staff_ticket):
    """
    Known defect: API PATCH does not create FollowUp
    See GitHub Issue #2 and docs/test_basis.md TB-03.
    Asserts current baseline buggy behavior (followup count unchanged).
    """
    resp_initial = staff_client.get(f"/api/tickets/{staff_ticket}/")
    assert resp_initial.status_code == 200, f"expected 200 got {resp_initial.status_code}: {resp_initial.data}"
    initial_followup_count = len(resp_initial.json().get("followup_set", []))

    resp_patch = staff_client.patch(f"/api/tickets/{staff_ticket}/", {"status": 3}, format="json")
    assert resp_patch.status_code == 200, f"expected 200 got {resp_patch.status_code}: {resp_patch.data}"

    resp_after = staff_client.get(f"/api/tickets/{staff_ticket}/")
    assert resp_after.status_code == 200, f"expected 200 got {resp_after.status_code}: {resp_after.data}"
    after_followup_count = len(resp_after.json().get("followup_set", []))

    assert after_followup_count == initial_followup_count, (
        f"expected followup count {initial_followup_count} got {after_followup_count}"
    )


# ===========================================================================
# 7. QUEUE REJECTION & INTEGRITY TESTS
# ===========================================================================


@pytest.mark.django_db
def test_missing_or_invalid_queue_rejected(staff_client):
    """FR-03 gap: queue validation. Missing/0/99999 rejected with 400; zero phantom rows."""
    r_before = staff_client.get("/api/tickets/?page_size=500")
    assert r_before.status_code == 200, f"expected 200 got {r_before.status_code}: {r_before.data}"
    count_before = r_before.json().get("count", len(r_before.json().get("results", [])))

    # 1) POST omitting queue
    p1 = {"title": "QF-" + uuid.uuid4().hex[:8], "priority": 3, "description": "x"}
    r1 = staff_client.post("/api/tickets/", p1, format="json")
    assert r1.status_code == 400, f"expected 400 got {r1.status_code}: {r1.data}"
    assert "queue" in r1.json(), f"expected 'queue' in error keys: {r1.json()}"

    # 2) POST with queue: 99999 (non-existent)
    p2 = {"queue": 99999, "title": "QF2-" + uuid.uuid4().hex[:8], "priority": 3}
    r2 = staff_client.post("/api/tickets/", p2, format="json")
    assert r2.status_code == 400, f"expected 400 got {r2.status_code}: {r2.data}"
    assert "queue" in r2.json(), f"expected 'queue' in error: {r2.json()}"

    # 3) POST with queue: 0
    p3 = {"queue": 0, "title": "QF3-" + uuid.uuid4().hex[:8], "priority": 3}
    r3 = staff_client.post("/api/tickets/", p3, format="json")
    assert r3.status_code == 400, f"expected 400 got {r3.status_code}: {r3.data}"
    assert "queue" in r3.json(), f"expected 'queue' in error: {r3.json()}"

    # 4) Count after check: zero new records persisted
    r_after = staff_client.get("/api/tickets/?page_size=500")
    assert r_after.status_code == 200, f"expected 200 got {r_after.status_code}: {r_after.data}"
    count_after = r_after.json().get("count", len(r_after.json().get("results", [])))
    assert count_after == count_before, f"count changed from {count_before} to {count_after}"


@pytest.mark.django_db
def test_duplicate_submission_preserves_integrity(staff_client):
    """Proves CAND-07 'no corruption' is satisfied: both duplicate records persist intact."""
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "IDEM-" + uuid.uuid4().hex[:8],
        "priority": 3,
        "description": "dup test",
    }
    r1 = staff_client.post("/api/tickets/", payload, format="json")
    assert r1.status_code == 201, f"expected 201 got {r1.status_code}: {r1.data}"
    id_1 = r1.json()["id"]

    r2 = staff_client.post("/api/tickets/", payload, format="json")
    assert r2.status_code == 201, f"expected 201 got {r2.status_code}: {r2.data}"
    id_2 = r2.json()["id"]

    assert id_1 != id_2, f"expected distinct ticket IDs got id_1={id_1}, id_2={id_2}"

    try:
        g1 = staff_client.get(f"/api/tickets/{id_1}/")
        assert g1.status_code == 200, f"expected 200 got {g1.status_code}: {g1.data}"
        data1 = g1.json()
        assert data1["status"] == 1
        assert data1["title"] == payload["title"]
        assert data1["priority"] == 3
        assert data1["description"] == payload["description"]

        g2 = staff_client.get(f"/api/tickets/{id_2}/")
        assert g2.status_code == 200, f"expected 200 got {g2.status_code}: {g2.data}"
        data2 = g2.json()
        assert data2["status"] == 1
        assert data2["title"] == payload["title"]
        assert data2["priority"] == 3
        assert data2["description"] == payload["description"]

        s = staff_client.get(f"/api/tickets/?search={payload['title']}&page_size=500")
        assert s.status_code == 200, f"expected 200 got {s.status_code}: {s.data}"
        results = [t for t in s.json().get("results", []) if t.get("title") == payload["title"]]
        assert len(results) == 2, f"expected exactly 2 matching tickets, found {len(results)}"
    finally:
        for tid in (id_1, id_2):
            try:
                staff_client.delete(f"/api/tickets/{tid}/")
            except Exception:
                pass


# ===========================================================================
# 8. CROSS-WORKFLOW TESTS
# ===========================================================================


@pytest.mark.django_db
def test_cross_workflow_submission_to_resolution_to_close(staff_client):
    """Full WF1->WF2 chain: create OPEN -> RESOLVED -> CLOSED with read-back after every mutation."""
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "XFLOW-" + uuid.uuid4().hex[:8],
        "priority": 2,
        "description": "cross-workflow",
    }
    resp_post = staff_client.post("/api/tickets/", payload, format="json")
    assert resp_post.status_code == 201, f"expected 201 got {resp_post.status_code}: {resp_post.data}"
    ticket_data = resp_post.json()
    ticket_id = ticket_data["id"]

    # 1) Read-back #1: GET -> status == 1
    resp_read1 = staff_client.get(f"/api/tickets/{ticket_id}/")
    assert resp_read1.status_code == 200, f"expected 200 got {resp_read1.status_code}: {resp_read1.data}"
    assert resp_read1.json().get("status") == 1

    # 2) WF2-A: PATCH with status=3 -> assert 200
    resp_patch1 = staff_client.patch(f"/api/tickets/{ticket_id}/", {"status": 3}, format="json")
    assert resp_patch1.status_code == 200, f"expected 200 got {resp_patch1.status_code}: {resp_patch1.data}"

    # 3) Read-back #2: GET -> status == 3
    resp_read2 = staff_client.get(f"/api/tickets/{ticket_id}/")
    assert resp_read2.status_code == 200, f"expected 200 got {resp_read2.status_code}: {resp_read2.data}"
    assert resp_read2.json().get("status") == 3

    # 4) WF2-B: PATCH with status=4 -> assert 200
    resp_patch2 = staff_client.patch(f"/api/tickets/{ticket_id}/", {"status": 4}, format="json")
    assert resp_patch2.status_code == 200, f"expected 200 got {resp_patch2.status_code}: {resp_patch2.data}"

    # 5) Read-back #3: GET -> status == 4
    resp_read3 = staff_client.get(f"/api/tickets/{ticket_id}/")
    assert resp_read3.status_code == 200, f"expected 200 got {resp_read3.status_code}: {resp_read3.data}"
    assert resp_read3.json().get("status") == 4

    # 6) DEF-02 documentation step: GET /api/followups/?ticket={ticket_id}
    resp_followups = staff_client.get(f"/api/followups/?ticket={ticket_id}")
    followup_count = 0
    if resp_followups.status_code == 200:
        followup_count = len([f for f in resp_followups.json().get("results", []) if f.get("ticket") == ticket_id])
    print(f"Followup count for ticket {ticket_id}: {followup_count}")
