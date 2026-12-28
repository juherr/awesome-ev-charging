import { expect, test } from '@playwright/test';
import { expectQuery, shownProjects } from './support';

test('opens the filter panel, filters and closes it', async ({ page }) => {
  await page.goto('projects/');
  const toggle = page.locator('#filters-toggle');
  const protocol = page.getByLabel('Protocol', { exact: true });
  await expect(toggle).toHaveAttribute('aria-expanded', 'false');
  await expect(protocol).toBeHidden();
  await expect(page.getByLabel('Search')).toBeVisible();

  await toggle.tap();
  await expect(toggle).toHaveAttribute('aria-expanded', 'true');
  await protocol.selectOption('OCPI');
  await expect(toggle).toHaveText('Filters · 1');
  await expectQuery(page, '?protocol=OCPI');

  await toggle.tap();
  await expect(toggle).toHaveAttribute('aria-expanded', 'false');
  await expect(protocol).toBeHidden();
  await expect.poll(() => shownProjects(page)).toContain('ocpi-tools/ocpi-node');
});
