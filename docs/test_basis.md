# Test Basis: django-helpdesk REST API

Baseline commit: aa36108baf4c1f8fa2678176d72ef4b34b86d08a
Upstream: https://github.com/django-helpdesk/django-helpdesk

## TB-01: Customer Ticket Creation API Unavailability
- Actual Behavior: POST /api/tickets/ enforces IsAdminUser (is_staff=True), returns 403 to non-staff. /api/user_tickets/ is read-only and rejects POST with 405.
- Source: src/helpdesk/views/api.py:96 (permission_classes = [IsAdminUser]); src/helpdesk/views/api.py:58-68 (ReadOnlyModelViewSet)
- Impact: Customer API ticket creation cannot be tested; regression test must assert 403 for non-staff POST.
- Classification: Upstream Limitation

## TB-02: REST API State Machine Flow Bypass
- Actual Behavior: PATCH /api/tickets/{id}/ accepts any status integer 1-5, ignoring TICKET_STATUS_CHOICES_FLOW.
- Source: src/helpdesk/serializers.py:304-307 (TicketSerializer.update)
- Impact: API tests must assert 200 for invalid transitions (documented defect). Web UI tests must assert rejection.
- Classification: Defect

## TB-03: Missing Audit Trail on API Status Updates
- Actual Behavior: PATCH status change does not create a FollowUp record (delta = 0).
- Source: src/helpdesk/serializers.py:304-307 vs src/helpdesk/update_ticket.py:240-315
- Impact: Tests checking followup_set after API status change must expect no new entries.
- Classification: Defect

## TB-04: Silent Discard of Status and Modifiers on Ticket Creation
- Actual Behavior: POST /api/tickets/ forces status=1 (Open) and drops resolution, on_hold, merged_to silently.
- Source: src/helpdesk/forms.py:432 (status=Ticket.OPEN_STATUS)
- Impact: Creation tests must assert status=1 and on_hold=False regardless of payload.
- Classification: Upstream Design Gap
