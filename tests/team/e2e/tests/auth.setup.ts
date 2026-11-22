import { test as setup, expect, Page } from '@playwright/test';

async function login(page: Page, username: string, password: string) {
  await page.goto('/login/?next=/');
  await page.locator('input[name="username"]').fill(username);
  await page.locator('input[name="password"]').fill(password);
  
  // Submit button click
  await page.locator('button[type="submit"]').first().click();
  
  // Wait until we're NOT on login page anymore (any successful redirect)
  await page.waitForURL(url => !url.pathname.includes('/login/'), { timeout: 15000 });
  
  console.log(`✅ ${username} logged in. Current URL: ${page.url()}`);
}

setup('authenticate as Customer (sam)', async ({ page }) => {
  await login(page, 'sam', process.env.HELPDESK_CUSTOMER_PASS || 'Pa33w0rd');
  await page.context().storageState({ path: 'playwright/.auth/customer.json' });
});

setup('authenticate as Staff (alice)', async ({ page }) => {
  await login(page, 'alice', process.env.HELPDESK_STAFF_PASS || 'Pa33w0rd');
  await page.context().storageState({ path: 'playwright/.auth/staff.json' });
});

setup('authenticate as Staff (bruno)', async ({ page }) => {
  const brunoPass = process.env.HELPDESK_STAFF_PASS || 'Pa33w0rd';
  await login(page, 'bruno', brunoPass);
  await page.context().storageState({ path: 'playwright/.auth/bruno.json' });
});
