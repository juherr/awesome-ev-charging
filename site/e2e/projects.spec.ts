import { expect, test } from '@playwright/test';
import { expectQuery, shownProjects } from './support';

const LIBRARIES = 'projects/?protocol=OCPP&category=Libraries&version=ocpp-1.6';

test('combines filters, and mirrors them in the address', async ({ page }) => {
  await page.goto('projects/');
  await page.getByLabel('Protocol', { exact: true }).selectOption('OCPP');
  await page.getByLabel('Category').selectOption('Libraries');
  await page.getByLabel('Protocol version').selectOption('ocpp-1.6');
  await expect.poll(() => shownProjects(page)).toEqual(['mobilityhouse/ocpp', 'matth-x/microocpp']);
  await expect(page.locator('#results-count')).toContainText('2 of ');

  await page.getByLabel('Language').selectOption('Python');
  await expect.poll(() => shownProjects(page)).toEqual(['mobilityhouse/ocpp']);
  await expectQuery(page, '?protocol=OCPP&category=Libraries&version=ocpp-1.6&language=Python');

  await page.getByRole('button', { name: 'Remove filter: Language: Python' }).click();
  await expect.poll(() => shownProjects(page)).toHaveLength(2);
  await expectQuery(page, '?protocol=OCPP&category=Libraries&version=ocpp-1.6');
});

test('searches, sorts and shows the other curation states', async ({ page }) => {
  await page.goto('projects/');
  await page.getByLabel('Search').fill('ocpp-');
  await page.getByLabel('Dormant').check();
  await page.getByLabel('Sort by').selectOption('name');
  await expectQuery(page, '?q=ocpp-&state=selection,dormant&sort=name');
  // By name, the dormant ones among the others.
  await expect.poll(() => shownProjects(page)).toEqual(['chargebridge/ocpp-gateway', 'emptyrepo/ocpp-notes', 'old-org/ocpp-sim']);
});

test('reads a filtered address, and keeps it on reload', async ({ page }) => {
  await page.goto(LIBRARIES);
  for (const load of ['first load', 'reload']) {
    await test.step(load, async () => {
      if (load === 'reload') await page.reload();
      await expect.poll(() => shownProjects(page)).toEqual(['mobilityhouse/ocpp', 'matth-x/microocpp']);
      await expect(page.getByLabel('Category')).toHaveValue('Libraries');
      await expectQuery(page, '?protocol=OCPP&category=Libraries&version=ocpp-1.6');
    });
  }
});

test('restores the filters on Back from a project page', async ({ page }) => {
  await page.goto('projects/');
  await page.getByLabel('Protocol', { exact: true }).selectOption('OCPI');
  await expectQuery(page, '?protocol=OCPI');
  const shown = await shownProjects(page);
  await page.getByRole('link', { name: 'ocpi-tools/ocpi-node' }).click();
  await expect(page).toHaveURL(/\/projects\/ocpi-tools\/ocpi-node\/$/);

  await page.goBack();
  await expectQuery(page, '?protocol=OCPI');
  await expect(page.getByLabel('Protocol', { exact: true })).toHaveValue('OCPI');
  await expect.poll(() => shownProjects(page)).toEqual(shown);
});

test('follows Back to an older address of the same page', async ({ page }) => {
  await page.goto('projects/?protocol=OCPI');
  const before = await shownProjects(page);
  // The skip link is a page anchor: it adds a history entry, the filters do not.
  await page.getByRole('link', { name: 'Skip to content' }).press('Enter');
  await page.getByLabel('Protocol', { exact: true }).selectOption('OCPP');
  await expectQuery(page, '?protocol=OCPP');

  await page.goBack();
  await expectQuery(page, '?protocol=OCPI');
  await expect(page.getByLabel('Protocol', { exact: true })).toHaveValue('OCPI');
  await expect.poll(() => shownProjects(page)).toEqual(before);
});

test('shows an unknown option of the address, then forgets it', async ({ page }) => {
  await page.goto('projects/?language=COBOL');
  const language = page.getByLabel('Language', { exact: true });
  await expect(language).toHaveValue('COBOL');
  await expect(page.getByRole('heading', { name: 'No project matches these filters' })).toBeVisible();

  await language.selectOption('Go');
  await expect.poll(() => shownProjects(page)).toContain('evcc-io/evcc');
  await expect(language.locator('option', { hasText: 'COBOL' })).toHaveCount(0);
});
