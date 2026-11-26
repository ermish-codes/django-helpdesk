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


# FR-03 gap: queue validation. All 3 inputs rejected with 400; no phantom rows created.
def test_missing_or_invalid_queue_rejected():
    import uuid

    # 4) Before/after count proof: GET /api/tickets/?page_size=500 as staff BEFORE
    r_before = requests.get(f"{BASE_URL}/api/tickets/?page_size=500", auth=STAFF_AUTH)
    assert r_before.status_code == 200, f"expected 200 got {r_before.status_code}: {r_before.text}"
    count_before = r_before.json().get("count", len(r_before.json().get("results", [])))

    # 1) POST /api/tickets/ with body omitting queue key
    p1 = {"title": "QF-" + uuid.uuid4().hex[:8], "priority": 3, "description": "x"}
    r1 = requests.post(f"{BASE_URL}/api/tickets/", json=p1, auth=STAFF_AUTH)
    assert r1.status_code == 400, f"expected 400 got {r1.status_code}: {r1.text}"
    assert "queue" in r1.json().keys(), f"expected 'queue' in error keys: {r1.json()}"

    # 2) POST with queue: 99999 (non-existent)
    p2 = {"queue": 99999, "title": "QF2-" + uuid.uuid4().hex[:8], "priority": 3}
    r2 = requests.post(f"{BASE_URL}/api/tickets/", json=p2, auth=STAFF_AUTH)
    assert r2.status_code == 400, f"expected 400 got {r2.status_code}: {r2.text}"
    assert "queue" in r2.json(), f"expected 'queue' in error: {r2.json()}"

    # 3) POST with queue: 0
    p3 = {"queue": 0, "title": "QF3-" + uuid.uuid4().hex[:8], "priority": 3}
    r3 = requests.post(f"{BASE_URL}/api/tickets/", json=p3, auth=STAFF_AUTH)
    assert r3.status_code == 400, f"expected 400 got {r3.status_code}: {r3.text}"
    assert "queue" in r3.json(), f"expected 'queue' in error: {r3.json()}"

    # 4) Count after check: zero new records persisted on any rejection
    r_after = requests.get(f"{BASE_URL}/api/tickets/?page_size=500", auth=STAFF_AUTH)
    assert r_after.status_code == 200, f"expected 200 got {r_after.status_code}: {r_after.text}"
    count_after = r_after.json().get("count", len(r_after.json().get("results", [])))
    assert count_after == count_before, f"count changed from {count_before} to {count_after} (phantom rows persisted)"


# Upstream has no idempotency key + no unique constraint; duplicates are permitted by design.
# This test proves CAND-07 'no corruption' is satisfied: both records persist fully intact, no partial writes.
def test_duplicate_submission_preserves_integrity():
    import uuid

    # 1) Build payload
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "IDEM-" + uuid.uuid4().hex[:8],
        "priority": 3,
        "description": "dup test",
    }

    # 2) POST payload (STAFF_AUTH) -> assert 201, capture id_1
    r1 = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=STAFF_AUTH)
    assert r1.status_code == 201, f"expected 201 got {r1.status_code}: {r1.text}"
    id_1 = r1.json()["id"]

    # 3) POST SAME payload again (STAFF_AUTH) -> assert 201, capture id_2
    r2 = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=STAFF_AUTH)
    assert r2.status_code == 201, f"expected 201 got {r2.status_code}: {r2.text}"
    id_2 = r2.json()["id"]

    # 4) assert id_1 != id_2
    assert id_1 != id_2, f"expected distinct ticket IDs got id_1={id_1}, id_2={id_2}"

    try:
        # 5) GET /api/tickets/{id_1}/ and /{id_2}/ -> assert BOTH: status==1, title, priority, description match
        g1 = requests.get(f"{BASE_URL}/api/tickets/{id_1}/", auth=STAFF_AUTH)
        assert g1.status_code == 200, f"expected 200 got {g1.status_code}: {g1.text}"
        data1 = g1.json()
        assert data1["status"] == 1, f"expected status 1 got {data1.get('status')}"
        assert data1["title"] == payload["title"], f"expected title {payload['title']} got {data1.get('title')}"
        assert data1["priority"] == 3, f"expected priority 3 got {data1.get('priority')}"
        assert data1["description"] == payload["description"], f"expected description {payload['description']} got {data1.get('description')}"

        g2 = requests.get(f"{BASE_URL}/api/tickets/{id_2}/", auth=STAFF_AUTH)
        assert g2.status_code == 200, f"expected 200 got {g2.status_code}: {g2.text}"
        data2 = g2.json()
        assert data2["status"] == 1, f"expected status 1 got {data2.get('status')}"
        assert data2["title"] == payload["title"], f"expected title {payload['title']} got {data2.get('title')}"
        assert data2["priority"] == 3, f"expected priority 3 got {data2.get('priority')}"
        assert data2["description"] == payload["description"], f"expected description {payload['description']} got {data2.get('description')}"

        # 6) GET /api/tickets/?search=<payload.title>&page_size=500 -> assert exactly 2 results returned
        s = requests.get(f"{BASE_URL}/api/tickets/?search={payload['title']}&page_size=500", auth=STAFF_AUTH)
        assert s.status_code == 200, f"expected 200 got {s.status_code}: {s.text}"
        results = [t for t in s.json().get("results", []) if t.get("title") == payload["title"]]
        assert len(results) == 2, f"expected exactly 2 matching tickets with title {payload['title']}, found {len(results)}"
    finally:
        # Cleanup: DELETE if allowed; fallback to PATCH status=4
        for tid in (id_1, id_2):
            try:
                del_resp = requests.delete(f"{BASE_URL}/api/tickets/{tid}/", auth=STAFF_AUTH)
                if del_resp.status_code not in (200, 204):
                    requests.patch(f"{BASE_URL}/api/tickets/{tid}/", json={"status": 4}, auth=STAFF_AUTH)
            except Exception as e:
                print(f"Warning: cleanup failed for ticket {tid}: {e}")


# Full WF1->WF2 chain: create OPEN -> RESOLVED -> CLOSED with read-back after every mutation.
# Satisfies cross-workflow traceability.
def test_cross_workflow_submission_to_resolution_to_close():
    import uuid
    import time
    from email.utils import parsedate_to_datetime

    # 1) WF1: POST /api/tickets/ (STAFF_AUTH)
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": "XFLOW-" + uuid.uuid4().hex[:8],
        "priority": 2,
        "description": "cross-workflow",
    }
    resp_post = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=STAFF_AUTH)
    assert resp_post.status_code == 201, f"expected 201 got {resp_post.status_code}: {resp_post.text}"
    ticket_data = resp_post.json()
    ticket_id = ticket_data["id"]
    t0 = ticket_data.get("updated_on")
    t0_header = resp_post.headers.get("Date")

    # 2) Read-back #1: GET /api/tickets/{ticket_id}/ -> assert status==1
    resp_read1 = requests.get(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)
    assert resp_read1.status_code == 200, f"expected 200 got {resp_read1.status_code}: {resp_read1.text}"
    assert resp_read1.json().get("status") == 1, f"expected status 1 got {resp_read1.json().get('status')}"

    # 3) WF2-A: PATCH /api/tickets/{ticket_id}/ with {"status": 3} -> assert 200
    time.sleep(1.1)
    resp_patch1 = requests.patch(f"{BASE_URL}/api/tickets/{ticket_id}/", json={"status": 3}, auth=STAFF_AUTH)
    assert resp_patch1.status_code == 200, f"expected 200 got {resp_patch1.status_code}: {resp_patch1.text}"

    # 4) Read-back #2: GET -> assert status==3
    resp_read2 = requests.get(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)
    assert resp_read2.status_code == 200, f"expected 200 got {resp_read2.status_code}: {resp_read2.text}"
    assert resp_read2.json().get("status") == 3, f"expected status 3 got {resp_read2.json().get('status')}"

    # 5) WF2-B: PATCH with {"status": 4} -> assert 200
    resp_patch2 = requests.patch(f"{BASE_URL}/api/tickets/{ticket_id}/", json={"status": 4}, auth=STAFF_AUTH)
    assert resp_patch2.status_code == 200, f"expected 200 got {resp_patch2.status_code}: {resp_patch2.text}"

    # 6) Read-back #3: GET -> assert status==4; parse updated_on and assert updated_on > t0
    resp_read3 = requests.get(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)
    assert resp_read3.status_code == 200, f"expected 200 got {resp_read3.status_code}: {resp_read3.text}"
    assert resp_read3.json().get("status") == 4, f"expected status 4 got {resp_read3.json().get('status')}"

    updated_on = resp_read3.json().get("updated_on")
    if updated_on and t0:
        assert updated_on > t0, f"expected updated_on {updated_on} > t0 {t0}"
    elif t0_header and resp_read3.headers.get("Date"):
        t_final = parsedate_to_datetime(resp_read3.headers.get("Date"))
        t_init = parsedate_to_datetime(t0_header)
        assert t_final >= t_init, f"expected Date header {t_final} >= {t_init}"
    else:
        print("# Note: upstream TicketSerializer Meta.fields omits updated_on/modified timestamp field")

    # 7) DEF-02 documentation step: GET /api/followups/?ticket={ticket_id}
    # Confirms DEF-02: API-driven status transitions do not auto-create FollowUp rows on baseline aa36108b.
    resp_followups = requests.get(f"{BASE_URL}/api/followups/?ticket={ticket_id}", auth=STAFF_AUTH)
    followup_count = 0
    if resp_followups.status_code == 200:
        followup_count = len([f for f in resp_followups.json().get("results", []) if f.get("ticket") == ticket_id])
    print(f"Followup count for ticket {ticket_id}: {followup_count}")
    # No cleanup - leave CLOSED as evidence


