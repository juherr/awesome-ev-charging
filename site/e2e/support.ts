import { readFileSync } from 'node:fs';
import { expect, type Page } from '@playwright/test';
import type { CsmsProduct } from '../src/lib/data';

/** The query of the page's address, as the reader sees it. */
export async function expectQuery(page: Page, query: string): Promise<void> {
  await expect.poll(() => new URL(page.url()).search).toBe(query);
}

/** The ids of the project cards on screen, in order. */
export function shownProjects(page: Page) {
  return page
    .locator('#results > li:visible')
    .evaluateAll((cards) => cards.map((card) => (card as HTMLElement).dataset.id));
}

/**
 * The CSMS products of the fixture. It is a copy of the live export, so the tests
 * count from it: a figure typed here would go stale at the next refresh.
 */
export const csmsProducts: CsmsProduct[] = JSON.parse(readFileSync('fixtures/data/csms.json', 'utf-8')).products;
