import { expect, test } from '@playwright/test';
import { csmsProducts, expectQuery, shownProducts } from './support';

const rows = '#csms-table tbody tr:visible';
const certifiedOpen = csmsProducts.filter((p) => p.source_available && p.certificates.length);

test('combines filters, and keeps them on reload', async ({ page }) => {
  await page.goto('csms/');
  await expect(page.locator(rows)).toHaveCount(csmsProducts.length);
  await page.getByLabel('Source available').check();
  await page.getByLabel('OCA certificate').check();
  await expectQuery(page, '?certified=1&source=1');
  await page.reload();
  await expectQuery(page, '?certified=1&source=1');
  await expect(page.getByLabel('OCA certificate')).toBeChecked();
  await expect(page.getByLabel('Source available')).toBeChecked();
  // Sorted on both sides: the page's order is not what this test is about.
  await expect.poll(async () => (await shownProducts(page)).sort()).toEqual(certifiedOpen.map((p) => p.id).sort());
  await expect(page.locator('#csms-count')).toHaveText(`${certifiedOpen.length} of ${csmsProducts.length} products`);
});

test('filters on OCPP version, OCPI and deployment', async ({ page }) => {
  const saas = csmsProducts.filter((p) => ['saas', 'both'].includes(p.deployment ?? ''));
  const saas16 = saas.filter((p) => p.ocpp_versions?.includes('1.6'));
  await page.goto('csms/');
  await page.getByLabel('Deployment').selectOption({ label: 'SaaS' });
  await expect(page.locator(rows)).toHaveCount(saas.length);
  await page.getByLabel('OCPP version').selectOption('1.6');
  await expect(page.locator(rows)).toHaveCount(saas16.length);
  await page.getByLabel('OCPI attested').check();
  await expectQuery(page, '?ocpi=1&ocpp=1.6&deployment=saas');
  const withOcpi = await page.locator(rows).count();
  expect(withOcpi).toBeGreaterThan(0);
  expect(withOcpi).toBeLessThan(saas16.length);

  await page.reload();
  await expect(page.locator(rows)).toHaveCount(withOcpi);
  await page.getByRole('button', { name: 'Reset' }).click();
  await expectQuery(page, '');
  await expect(page.locator(rows)).toHaveCount(csmsProducts.length);
});

test('keeps unknown apart, and shows an unknown option of the address', async ({ page }) => {
  await page.goto('csms/?ocpp=unknown');
  await expect(page.locator(rows)).toHaveCount(csmsProducts.filter((p) => !p.ocpp_versions).length);
  await page.goto('csms/?ocpp=9.9');
  await expect(page.getByLabel('OCPP version')).toHaveValue('9.9');
  await expect(page.locator(rows)).toHaveCount(0);

  await page.getByRole('button', { name: 'Reset' }).click();
  await expectQuery(page, '');
  await expect(page.getByLabel('OCPP version')).toHaveValue('');
  await expect(page.getByLabel('OCPP version').locator('option', { hasText: '9.9' })).toHaveCount(0);
  await expect(page.locator(rows)).toHaveCount(csmsProducts.length);
});

test('follows Back to an older address of the same page', async ({ page }) => {
  await page.goto('csms/?q=citrineos');
  const found = await page.locator(rows).count();
  expect(found).toBeGreaterThan(0);
  // A details link is a page anchor: it adds a history entry, the filters do not.
  await page.locator(rows).first().getByRole('link', { name: /^Details of/ }).click();
  await page.getByLabel('Search products and companies').fill('no such product');
  await expect(page.getByRole('heading', { name: 'No product matches these filters' })).toBeVisible();

  await page.goBack();
  await expectQuery(page, '?q=citrineos');
  await expect(page.getByLabel('Search products and companies')).toHaveValue('citrineos');
  await expect(page.locator(rows)).toHaveCount(found);
});
