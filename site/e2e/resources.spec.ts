import { expect, test } from '@playwright/test';
import { expectQuery } from './support';

const cards = 'li[data-id]:visible';

test('combines filters, hides the empty sections and keeps them on reload', async ({ page }) => {
  await page.goto('resources/');
  await page.getByLabel('Deployment').selectOption('hosted');
  await expect(page.locator(cards)).toHaveCount(3);
  await page.getByLabel('Pricing').selectOption('paid');
  await expectQuery(page, '?pricing=paid&deployment=hosted');
  await page.reload();
  await expect(page.locator(cards)).toHaveCount(1);
  await expect(page.locator(cards)).toHaveAttribute('data-id', 'acme-tariff-api');
  await expect(page.getByRole('heading', { level: 2 })).toHaveText(['Data APIs']);
});

test('follows Back to an older address of the same page', async ({ page }) => {
  await page.goto('resources/?pricing=paid');
  await page.getByRole('link', { name: 'Skip to content' }).press('Enter');
  await page.getByLabel('Pricing').selectOption('free');
  await expectQuery(page, '?pricing=free');

  await page.goBack();
  await expectQuery(page, '?pricing=paid');
  await expect(page.getByLabel('Pricing')).toHaveValue('paid');
  await expect(page.locator(cards)).toHaveAttribute('data-id', 'acme-tariff-api');
});

test('shows an unknown option of the address, then forgets it', async ({ page }) => {
  await page.goto('resources/?pricing=donation');
  const pricing = page.getByLabel('Pricing');
  await expect(pricing).toHaveValue('donation');
  await expect(page.locator(cards)).toHaveCount(0);

  await page.getByRole('button', { name: 'Reset filters' }).click();
  await expectQuery(page, '');
  await expect(pricing).toHaveValue('');
  await expect(pricing.locator('option', { hasText: 'donation' })).toHaveCount(0);
});
