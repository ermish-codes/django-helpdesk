import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import * as path from 'path';

test.describe('Accessibility Replica (Before/After Fix)', () => {
  test('Replica should have no critical violations (CURRENTLY FAILS)', async ({ page }) => {
    const filePath = 'file://' + path.resolve('accessibility-replica.html');
    await page.goto(filePath);
    
    const results = await new AxeBuilder({ page }).analyze();
    const criticalViolations = results.violations.filter(v => v.impact === 'critical');
    
    console.log('Critical violations found:', criticalViolations.length);
    criticalViolations.forEach(v => {
      console.log(`[${v.impact}] ${v.id}: ${v.description}`);
    });

    expect(criticalViolations.length).toBe(0);
  });
});
