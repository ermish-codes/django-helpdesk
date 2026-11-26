
import { test, expect, request as apiRequest } from '@playwright/test';

const BASE_URL = 'http://localhost:8000';
const STAFF_PASS = process.env.HELPDESK_STAFF_PASS || 'Pa33w0rd';
const STAFF_AUTH = Buffer.from(`alice:${STAFF_PASS}`).toString('base64');

test.use({ storageState: 'playwright/.auth/staff.json' });

test.describe('UC-04: Staff Dashboard Triage & Queue-Scoped Access (FR-05, FR-08)', () => {

  test.afterEach(async () => {
    // Ensure ticket #2 assignment is restored to null even if test fails
    try {
      const staffApi = await apiRequest.newContext({
        storageState: { cookies: [], origins: [] },
        extraHTTPHeaders: {
          Authorization: `Basic ${STAFF_AUTH}`,
          'Content-Type': 'application/json',
        },
      });
      await staffApi.patch(`${BASE_URL}/api/tickets/2/`, {
        data: { assigned_to: null },
      });
      await staffApi.dispose();
    } catch (e) {
      // Ignore cleanup error
    }
  });

  test('UC-04 Main: alice views dashboard and assigns ticket to self', async ({ page }) => {
    const staffApi = await apiRequest.newContext({
      storageState: { cookies: [], origins: [] },
      extraHTTPHeaders: {
        Authorization: `Basic ${STAFF_AUTH}`,
        'Content-Type': 'application/json',
      },
    });

    // Ensure ticket #2 starts unassigned
    await staffApi.patch(`${BASE_URL}/api/tickets/2/`, {
      data: { assigned_to: null },
    });

    // Navigate to staff ticket list / dashboard
    await page.goto('/tickets/');
    await page.waitForLoadState('networkidle');
    expect(page.url()).toContain('/tickets/');

    // Navigate to unassigned ticket #2 detail view
    await page.goto('/tickets/2/');
    await page.waitForLoadState('networkidle');

    // Confirm "Take" link (?take) exists on the ticket detail page
    const takeButton = page.locator('a[href*="take"]');
    await expect(takeButton).toHaveCount(1);

    // Follow "Take" action link to assign ticket to self (alice)
    await page.goto('/tickets/2/?take');
    await page.waitForLoadState('networkidle');

    // Verify UI reflects Alice as assignee
    const content = await page.content();
    expect(content.toLowerCase()).toContain('alice');

    // Postcondition check: API read-back confirms assigned_to is alice (ID 2)
    const apiRes = await staffApi.get(`${BASE_URL}/api/tickets/2/`);
    expect(apiRes.status()).toBe(200);
    const ticketData = await apiRes.json();
    expect(ticketData.assigned_to).toBe(2);

    // Explicit cleanup: restore assigned_to to null
    const cleanRes = await staffApi.patch(`${BASE_URL}/api/tickets/2/`, {
      data: { assigned_to: null },
    });
    expect(cleanRes.status()).toBe(200);
    await staffApi.dispose();
  });

  test('UC-04 Alt1: alice reassigns ticket to another staff', async ({ page }) => {
    const staffApi = await apiRequest.newContext({
      storageState: { cookies: [], origins: [] },
      extraHTTPHeaders: {
        Authorization: `Basic ${STAFF_AUTH}`,
        'Content-Type': 'application/json',
      },
    });

    // Setup: assign ticket #2 to alice (user ID 2)
    await staffApi.patch(`${BASE_URL}/api/tickets/2/`, {
      data: { assigned_to: 2 },
    });

    // Navigate to ticket detail as alice
    await page.goto('/tickets/2/');
    await page.waitForLoadState('networkidle');

    // Select Bruno (user ID 3) from the owner dropdown in the ticket table card and save
    const ownerSelect = page.locator('div.col form select[name="owner"]').first();
    await ownerSelect.selectOption('3');

    const saveButton = page.locator('div.col form button[title*="Save ticket assignment"]').first();
    await Promise.all([
      page.waitForURL('**/tickets/2/**'),
      saveButton.dispatchEvent('click'),
    ]);
    await page.waitForLoadState('networkidle');

    // Assert UI shows bruno as assignee
    await expect(page.locator('body')).toContainText(/bruno/i);

    // Postcondition: API read-back confirms assigned_to is bruno (ID 3)
    const apiRes = await staffApi.get(`${BASE_URL}/api/tickets/2/`);
    expect(apiRes.status()).toBe(200);
    const ticketData = await apiRes.json();
    expect(ticketData.assigned_to).toBe(3);

    // Cleanup: restore assigned_to to null
    await staffApi.patch(`${BASE_URL}/api/tickets/2/`, {
      data: { assigned_to: null },
    });
    await staffApi.dispose();
  });

  test("UC-04 Exc1: bruno denied access to alice's queue-scoped ticket (if queue permissions enabled)", async ({ browser }) => {
    // # Documents FR-05 PARTIAL: django-helpdesk demo settings leave per-queue
    // # permissions disabled. When enabled, this test would flip to a denial assertion.
    // # See docs/rtm.md FR-05 and docs/test_basis.md TB-04.

    const brunoContext = await browser.newContext({
      storageState: 'playwright/.auth/bruno.json',
    });
    const brunoPage = await brunoContext.newPage();

    // Bruno attempts to access ticket #1 (Queue 1 "Django Helpdesk")
    const res = await brunoPage.goto(`${BASE_URL}/tickets/1/`);
    await brunoPage.waitForLoadState('networkidle');

    // Under default demo settings (per-queue permissions disabled), Bruno CAN open the ticket
    expect(res?.status()).toBe(200);
    const content = await brunoPage.content();
    expect(content).toContain('Some django-helpdesk Problem');

    await brunoContext.close();

    // Postcondition: ticket #1 in Queue 1 remains unaltered
    const staffApi = await apiRequest.newContext({
      storageState: { cookies: [], origins: [] },
      extraHTTPHeaders: { Authorization: `Basic ${STAFF_AUTH}` },
    });
    const checkRes = await staffApi.get(`${BASE_URL}/api/tickets/1/`);
    expect(checkRes.status()).toBe(200);
    const ticketData = await checkRes.json();
    expect(ticketData.id).toBe(1);
    expect(ticketData.queue).toBe(1);
    await staffApi.dispose();
  });

  test('UC-04 Exc2: customer sam denied access to /tickets/ staff dashboard', async ({ browser }) => {
    const custContext = await browser.newContext({
      storageState: 'playwright/.auth/customer.json',
    });
    const custPage = await custContext.newPage();

    const res = await custPage.goto(`${BASE_URL}/tickets/`);
    await custPage.waitForLoadState('networkidle');

    const currentUrl = custPage.url();
    const status = res?.status();
    const content = await custPage.content();

    // Customer must be denied access or redirected away from the staff dashboard
    const isBlocked =
      status === 403 ||
      status === 404 ||
      currentUrl.includes('/login/') ||
      currentUrl === `${BASE_URL}/` ||
      content.includes('Access Denied') ||
      content.includes('Permission Denied');

    expect(isBlocked).toBeTruthy();
    expect(content).not.toContain('Assigned to me');

    await custContext.close();
  });

});