import { test, expect, request as apiRequest } from '@playwright/test';

const BASE_URL = 'http://localhost:8000';
const STAFF_PASS = process.env.HELPDESK_STAFF_PASS || 'Pa33w0rd';
const CUSTOMER_PASS = process.env.HELPDESK_CUSTOMER_PASS || 'Pa33w0rd';

const STAFF_AUTH = Buffer.from(`alice:${STAFF_PASS}`).toString('base64');
const CUSTOMER_AUTH = Buffer.from(`sam:${CUSTOMER_PASS}`).toString('base64');

test.use({ storageState: 'playwright/.auth/customer.json' });

test.describe('UC-03: Customer Ticket Isolation & History (FR-04)', () => {

  test.beforeEach(async ({ page }) => {
    // Route vendor static libraries to CDN so DataTables renders client-side on my-tickets
    await page.route('**/static/helpdesk/vendor/jquery/jquery.min.js', async route => {
      const res = await fetch('https://cdn.jsdelivr.net/npm/jquery@3.7.1/dist/jquery.min.js');
      route.fulfill({ status: 200, contentType: 'application/javascript', body: await res.text() });
    });

    await page.route('**/static/helpdesk/vendor/datatables/js/dataTables.min.js', async route => {
      const res = await fetch('https://cdn.datatables.net/1.13.7/js/jquery.dataTables.min.js');
      route.fulfill({ status: 200, contentType: 'application/javascript', body: await res.text() });
    });

    await page.route('**/static/helpdesk/vendor/datatables/js/dataTables.bootstrap5.min.js', async route => {
      const res = await fetch('https://cdn.datatables.net/1.13.7/js/dataTables.bootstrap5.min.js');
      route.fulfill({ status: 200, contentType: 'application/javascript', body: await res.text() });
    });

    await page.route('**/static/helpdesk/vendor/datatables/js/dataTables.buttons.min.js', async route => {
      route.fulfill({ status: 200, contentType: 'application/javascript', body: '// buttons stub' });
    });

    await page.route('**/static/helpdesk/vendor/datatables/js/buttons.colVis.min.js', async route => {
      route.fulfill({ status: 200, contentType: 'application/javascript', body: '// colVis stub' });
    });
  });

  test('UC-03 Main: customer lists only their own tickets', async ({ page }) => {
    const custApi = await apiRequest.newContext({
      storageState: { cookies: [], origins: [] },
      extraHTTPHeaders: { Authorization: `Basic ${CUSTOMER_AUTH}` },
    });

    // Postcondition baseline: count sam's tickets via authenticated customer API
    const beforeRes = await custApi.get(`${BASE_URL}/api/user_tickets/`);
    expect(beforeRes.status()).toBe(200);
    const beforeCount = (await beforeRes.json()).count;

    // Navigate to customer ticket list view
    await page.goto('/tickets/my-tickets/');
    await page.waitForLoadState('networkidle');
    await page.waitForSelector('#ticketsTable tbody tr');

    const tableContent = await page.locator('#ticketsTable').innerText();

    // Assert customer's own open ticket is displayed
    expect(tableContent).toContain('Reports export cuts off long names');

    // Assert other customer's ticket (#4 - lucas.moreau) is NOT exposed
    expect(tableContent).not.toContain('Agent cannot see tickets of the Website queue');

    // Postcondition check: DB count remains unchanged
    const afterRes = await custApi.get(`${BASE_URL}/api/user_tickets/`);
    expect(afterRes.status()).toBe(200);
    expect((await afterRes.json()).count).toBe(beforeCount);
    await custApi.dispose();
  });

  test('UC-03 Alt1: customer views CLOSED tickets with resolution details', async ({ page }) => {
    await page.goto('/tickets/my-tickets/');
    await page.waitForLoadState('networkidle');
    await page.waitForSelector('#ticketsTable tbody tr');

    // Uncheck "Hide Closed Tickets" checkbox to reveal resolved/closed tickets
    await page.locator('#hideClosed').uncheck();
    await page.waitForTimeout(500);

    // Assert closed ticket #134 appears in the table
    await expect(page.locator('#ticketsTable')).toContainText('How do I share a report with my team?');

    // Open closed ticket #134 detail view via direct public view URL
    await page.goto('/view/?ticket=134&email=sam.rivera@example.com');
    await page.waitForLoadState('networkidle');

    const content = await page.content();
    // Verify closed status and resolution section are rendered
    expect(content.toLowerCase()).toContain('closed');
    expect(content).toContain('Resolution');
  });

  test('UC-03 Alt2: customer adds follow-up to own OPEN ticket', async ({ page }) => {
    const commentTag = `UC03-ALT2-${Math.random().toString(36).substring(2, 10)}`;

    // Navigate to sam's OPEN ticket (#136) detail page
    await page.goto('/view/?ticket=136&email=sam.rivera@example.com');
    await page.waitForLoadState('networkidle');

    // Fill public follow-up comment
    await page.locator('textarea[name="comment"]').fill(`Follow-up test reply: ${commentTag}`);
    await page.locator('button[type="submit"]:has-text("Update This Ticket")').click();
    await page.waitForLoadState('networkidle');

    // Assert the new comment is displayed in the followup history
    await expect(page.locator('body')).toContainText(commentTag);

    // Postcondition: verify persisted followup via API read-back using staff credentials
    const staffApi = await apiRequest.newContext({
      storageState: { cookies: [], origins: [] },
      extraHTTPHeaders: { Authorization: `Basic ${STAFF_AUTH}` },
    });

    // Query last page of followups (FollowUpViewSet is paginated at 25/page)
    const listRes = await staffApi.get(`${BASE_URL}/api/followups/`);
    expect(listRes.status()).toBe(200);
    const count = (await listRes.json()).count;
    const lastPage = Math.ceil(count / 25);

    const apiRes = await staffApi.get(`${BASE_URL}/api/followups/?page=${lastPage}`);
    expect(apiRes.status()).toBe(200);
    const followupsData = await apiRes.json();
    const list = Array.isArray(followupsData) ? followupsData : followupsData.results || [];
    const matching = list.find((f: any) => f.comment && f.comment.includes(commentTag));
    expect(matching).toBeTruthy();

    // Cleanup: attempt DELETE on followup endpoint to restore DB state
    if (matching && matching.id) {
      try {
        const delRes = await staffApi.delete(`${BASE_URL}/api/followups/${matching.id}/`);
        expect(delRes.status()).toBe(204);
      } catch (err) {
        console.log('[UC-03 Alt2] Followup delete skipped (safe unique tag in place)');
      }
    }
    await staffApi.dispose();
  });

  test("UC-03 Exc1: customer denied access to another user's ticket URL", async ({ page }) => {
    // Target: Ticket #4 belongs to lucas.moreau ("Agent cannot see tickets of the Website queue")
    const otherTicketId = 4;
    const otherTitle = 'Agent cannot see tickets of the Website queue';

    // 1. Attempt staff-only route /tickets/4/ as customer sam
    const staffUrlRes = await page.goto(`/tickets/${otherTicketId}/`);
    await page.waitForLoadState('networkidle');

    const currentUrl = page.url();
    const status = staffUrlRes?.status();
    const content = await page.content();

    const isBlocked =
      status === 403 ||
      status === 404 ||
      currentUrl.includes('/login/') ||
      currentUrl === `${BASE_URL}/` ||
      content.includes('Access Denied') ||
      content.includes('Permission Denied');

    expect(isBlocked).toBeTruthy();
    expect(content).not.toContain(otherTitle);

    // 2. Attempt public view with mismatched email
    await page.goto(`/view/?ticket=${otherTicketId}&email=sam.rivera@example.com`);
    await page.waitForLoadState('networkidle');
    const publicContent = await page.content();
    expect(publicContent).not.toContain(otherTitle);

    // Postcondition: verify ticket #4 in DB is unaltered
    const staffApi = await apiRequest.newContext({
      storageState: { cookies: [], origins: [] },
      extraHTTPHeaders: { Authorization: `Basic ${STAFF_AUTH}` },
    });
    const checkRes = await staffApi.get(`${BASE_URL}/api/tickets/${otherTicketId}/`);
    expect(checkRes.status()).toBe(200);
    const ticketData = await checkRes.json();
    expect(ticketData.title).toBe(otherTitle);
    await staffApi.dispose();
  });

  test('UC-03 Exc2: unauthenticated user redirected to login on ticket detail', async ({ page, context }) => {
    // Clear cookies to simulate completely unauthenticated visitor
    await context.clearCookies();
    await context.clearPermissions();

    await page.goto('/tickets/1/');
    await page.waitForLoadState('networkidle');

    expect(page.url()).toContain('/login/');
    const content = await page.content();
    expect(content).not.toContain('Some django-helpdesk Problem');
  });

});
