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

test('opens and closes the filter panel from the keyboard', async ({ page }) => {
  await page.goto('projects/');
  const toggle = page.getByRole('button', { name: 'Filters', exact: true });
  const panel = page.locator('#filter-panel');
  await expect(toggle).toHaveAttribute('aria-controls', 'filter-panel');
  await expect(panel).toBeHidden();

  // Closed, the panel is skipped by the Tab key; open, it comes right after its button.
  await page.getByLabel('Search').focus();
  await page.keyboard.press('Tab');
  await expect(toggle).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(toggle).toHaveAttribute('aria-expanded', 'true');
  await expect(panel).toBeVisible();
  await page.keyboard.press('Tab');
  await expect(page.getByLabel('Protocol', { exact: true })).toBeFocused();

  await page.keyboard.press('Shift+Tab');
  await page.keyboard.press('Space');
  await expect(toggle).toHaveAttribute('aria-expanded', 'false');
  await expect(panel).toBeHidden();
  await page.keyboard.press('Tab');
  await expect(page.locator('#filter-panel :focus')).toHaveCount(0);
});
