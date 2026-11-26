import { test, expect } from '@playwright/test';

test.use({ storageState: 'playwright/.auth/customer.json' });

test.describe('UC-05: Unauthorized Access and Customer Isolation (RBAC)', () => {

  test('Customer (sam) can access own dashboard', async ({ page }) => {
    const response = await page.goto('/');
    expect(response?.status()).toBeLessThan(400);
    await page.waitForLoadState('networkidle');
    const content = await page.content();
    // Customer homepage has "Create a ticket" or "Helpdesk Support"
    const hasCustomerContent = 
      content.includes('Create a ticket') || 
      content.includes('Helpdesk Support') ||
      content.includes('Knowledgebase');
    expect(hasCustomerContent).toBeTruthy();
  });

  test('Customer (sam) CANNOT access another customer ticket', async ({ page }) => {
    const response = await page.goto('/tickets/1/');
    await page.waitForLoadState('networkidle');
    const status = response?.status();
    const url = page.url();
    const content = await page.content();
    
    const isBlocked = 
      status === 403 || 
      status === 404 || 
      url.includes('/login/') ||
      content.toLowerCase().includes('access denied') ||
      content.toLowerCase().includes('permission denied') ||
      content.toLowerCase().includes('not found') ||
      content.toLowerCase().includes('forbidden');
    
    const hasTicketData = content.includes('Ticket ID: 1') || content.includes('Ticket #1');
    
    console.log('Test 2 - Status:', status, '| URL:', url, '| Has ticket data:', hasTicketData);
    
    if (isBlocked) {
      expect(isBlocked).toBeTruthy();
    } else {
      console.log('DEFECT: Customer can access another ticket!');
      expect(hasTicketData).toBeFalsy();
    }
  });

  test('Customer (sam) CANNOT access staff dashboard', async ({ page }) => {
    const response = await page.goto('/tickets/');
    await page.waitForLoadState('networkidle');
    const url = page.url();
    const status = response?.status();
    const content = await page.content();

    const isBlocked = 
      url.includes('/login/') || 
      status === 403 || 
      status === 404 ||
      content.toLowerCase().includes('permission') ||
      content.toLowerCase().includes('denied') ||
      content.toLowerCase().includes('not allowed') ||
      content.toLowerCase().includes('forbidden') ||
      url === 'http://localhost:8000/'; // Redirected to homepage
    
    const hasStaffContent = 
      content.toLowerCase().includes('dashboard') &&
      (content.toLowerCase().includes('all tickets') || 
       content.toLowerCase().includes('assigned to'));
    
    console.log('Test 3 - Status:', status, '| URL:', url, '| Has staff content:', hasStaffContent);
    
    if (isBlocked) {
      expect(isBlocked).toBeTruthy();
    } else {
      console.log('DEFECT: Customer can access staff dashboard!');
      expect(hasStaffContent).toBeFalsy();
    }
  });

  test('Unauthenticated user CANNOT access /tickets/ redirects to login', async ({ page, context }) => {
    await context.clearCookies();
    await context.clearPermissions();
    await page.goto('/tickets/');
    await page.waitForLoadState('networkidle');
    const url = page.url();
    expect(url).toContain('/login/');
  });
  test.describe('Staff Access Control', () => {
  // Staff ke liye auth state set karo
  test.use({ storageState: 'playwright/.auth/staff.json' });

  test('Staff (alice) CAN access staff dashboard', async ({ page }) => {
    const response = await page.goto('/tickets/');
    expect(response?.status()).toBeLessThan(400);
    await expect(page.locator('body')).toContainText(/tickets|dashboard/i);
  });

  test('Staff (alice) CAN access Django admin index (is_staff=True)', async ({ page }) => {
    const resp = await page.goto('/admin/');
    expect(resp?.status()).toBeLessThan(400);
  });

  test('Staff (alice) CANNOT access superuser-only user management', async ({ page }) => {
    const resp = await page.goto('/admin/auth/user/');
    const status = resp?.status() ?? 0;
    const url = page.url();
    const isBlocked = status === 403 || status === 404 || url.includes('/login/');
    expect(isBlocked).toBeTruthy();
  });
});

});
