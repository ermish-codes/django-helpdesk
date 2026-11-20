"""
Test Failure and Recovery Scenario for Ticket Status Update via REST API.

This test automates a controlled dependency failure mid-write and verifies that:
1. In-flight failure does not leave partial or corrupted state (atomicity).
2. The endpoint returns a 500/503 server error upon dependency failure.
3. Once the dependency failure is resolved, a retry write succeeds cleanly.
4. No duplicate records or orphaned state are created by the failed write attempt.
"""

import os
import pathlib
import sqlite3
import sys
from unittest.mock import patch
import uuid
import pytest
import requests

# Ensure project root is in sys.path and Django settings are loaded
REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "demodesk.config.settings")
import django

try:
    django.setup()
except Exception:
    pass

from django.db.utils import OperationalError
from helpdesk.models import Ticket

BASE_URL = "http://localhost:8000"
STAFF_AUTH = (os.environ.get("HELPDESK_STAFF_USER", "admin"), os.environ.get("HELPDESK_STAFF_PASS", ""))
CUSTOMER_AUTH = (os.environ.get("HELPDESK_CUSTOMER_USER", "sam"), os.environ.get("HELPDESK_CUSTOMER_PASS", ""))

if not os.environ.get("HELPDESK_STAFF_PASS"):
    pytest.skip("Set HELPDESK_STAFF_PASS to run API tests", allow_module_level=True)

DB_PATH = REPO_ROOT / "demodesk" / "db.sqlite3"
DEFAULT_QUEUE = 1


@pytest.fixture
def managed_ticket():
    """
    Setup fixture: Creates a fresh ticket before the test, yields ticket metadata
    (id, unique title), and guarantees cleanup (DELETE) after the test completes.
    """
    unique_title = f"Failure Recovery Ticket {uuid.uuid4().hex[:8]}"
    payload = {
        "queue": DEFAULT_QUEUE,
        "title": unique_title,
        "description": "Testing controlled failure and recovery during status update",
        "priority": 3,
    }
    response = requests.post(f"{BASE_URL}/api/tickets/", json=payload, auth=STAFF_AUTH)
    assert response.status_code == 201, f"Setup failed to create ticket: expected 201 got {response.status_code}: {response.text}"
    ticket_data = response.json()
    ticket_id = ticket_data["id"]

    yield {"id": ticket_id, "title": unique_title}

    # Step 8: Cleanup - Delete the test ticket
    try:
        requests.delete(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)
    except Exception:
        pass


def test_ticket_status_update_failure_and_recovery(managed_ticket):
    """
    Controlled failure-and-recovery workflow for PATCH /api/tickets/{id}/:
    1. Setup: Ticket created via fixture (ID & title recorded).
    2. Baseline: Verify status is 1 (Open).
    3. Failure Simulation: Patch Ticket.save with OperationalError and acquire exclusive DB lock.
    4. Failed Write: PATCH with status=3 -> Expect 500/503; verify status remains 1.
    5. Restore: Exit patch and release lock.
    6. Retry: PATCH with status=3 -> Expect 200; verify status is now 3.
    7. Duplicate Verification: Ensure exactly 1 ticket with this title exists.
    8. Cleanup: Guaranteed by fixture teardown.
    """
    ticket_id = managed_ticket["id"]
    ticket_title = managed_ticket["title"]

    # Step 2: Baseline verification - status must initially be 1 (Open)
    resp_baseline = requests.get(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)
    assert resp_baseline.status_code == 200, f"Baseline GET failed: expected 200 got {resp_baseline.status_code}: {resp_baseline.text}"
    assert resp_baseline.json().get("status") == 1, (
        f"Baseline check failed: expected status 1 (Open), got {resp_baseline.json().get('status')}"
    )

    # Step 3: Simulate dependency failure mid-write
    # Use unittest.mock.patch to mock helpdesk.models.Ticket.save raising OperationalError,
    # and hold an exclusive database transaction lock so the live server process on port 8000
    # encounters an OperationalError ("database is locked") during its write transaction.
    with patch.object(Ticket, "save", side_effect=OperationalError("simulated DB failure")):
        lock_conn = sqlite3.connect(str(DB_PATH), timeout=0.1)
        lock_conn.execute("BEGIN EXCLUSIVE")
        try:
            # Step 4: Attempt the write while the database dependency is failing
            resp_failed_patch = requests.patch(
                f"{BASE_URL}/api/tickets/{ticket_id}/",
                json={"status": 3},
                auth=STAFF_AUTH,
            )
            assert resp_failed_patch.status_code in (500, 503), (
                f"Expected server error (500 or 503) due to simulated DB failure, got {resp_failed_patch.status_code}: {resp_failed_patch.text}"
            )
        finally:
            # Step 5: Restore - release the database lock and exit patch context
            lock_conn.rollback()
            lock_conn.close()

    # Step 4 (cont.): Verify no partial state was committed - status must remain 1
    resp_verify_unmodified = requests.get(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)
    assert resp_verify_unmodified.status_code == 200, (
        f"Post-failure GET failed: expected 200 got {resp_verify_unmodified.status_code}: {resp_verify_unmodified.text}"
    )
    assert resp_verify_unmodified.json().get("status") == 1, (
        f"Atomicity check failed: ticket status was modified despite error, got {resp_verify_unmodified.json().get('status')}"
    )

    # Step 6: Retry the write operation now that dependency is restored
    resp_retry = requests.patch(
        f"{BASE_URL}/api/tickets/{ticket_id}/",
        json={"status": 3},
        auth=STAFF_AUTH,
    )
    assert resp_retry.status_code == 200, (
        f"Retry write failed: expected 200 got {resp_retry.status_code}: {resp_retry.text}"
    )

    # Verify that the write has now persisted (status == 3 Resolved)
    resp_verify_persisted = requests.get(f"{BASE_URL}/api/tickets/{ticket_id}/", auth=STAFF_AUTH)
    assert resp_verify_persisted.status_code == 200, (
        f"Post-retry GET failed: expected 200 got {resp_verify_persisted.status_code}: {resp_verify_persisted.text}"
    )
    assert resp_verify_persisted.json().get("status") == 3, (
        f"Persistence verification failed: expected status 3 (Resolved), got {resp_verify_persisted.json().get('status')}"
    )

    # Step 7: Verify no duplicates were created by the failed write attempt
    url = f"{BASE_URL}/api/tickets/?search={ticket_title}&page_size=500"
    matching_tickets = []
    while url:
        resp_search = requests.get(url, auth=STAFF_AUTH)
        assert resp_search.status_code == 200, (
            f"Search GET failed: expected 200 got {resp_search.status_code}: {resp_search.text}"
        )
        data = resp_search.json()
        matching_tickets.extend([
            t for t in data.get("results", [])
            if t.get("title") == ticket_title
        ])
        url = data.get("next")

    assert len(matching_tickets) == 1, (
        f"Duplicate check failed: expected exactly 1 ticket with title '{ticket_title}', found {len(matching_tickets)}"
    )
