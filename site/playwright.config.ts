import { defineConfig, devices } from '@playwright/test';

const PORT = 4329;

/**
 * Browser tests of the directories. The server builds the site from the committed
 * fixture, never from `data/`, so a data refresh cannot turn them red; the build
 * overwrites `dist/`.
 */
export default defineConfig({
  testDir: 'e2e',
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  // No retry: a test that passes the second time only is a bug to look at.
  retries: 0,
  reporter: process.env.CI ? [['list'], ['github']] : 'list',
  use: {
    baseURL: `http://localhost:${PORT}/awesome-ev-charging/`,
    trace: 'retain-on-failure',
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] }, testIgnore: '**/phone.spec.ts' },
    { name: 'phone', use: { ...devices['Pixel 7'] }, testMatch: '**/phone.spec.ts' },
  ],
  webServer: {
    // --ignore-lock keeps the server in the foreground: without it, Astro moves it to
    // the background when a coding agent runs the tests, and Playwright sees it exit.
    command: `npx astro build && npx astro preview --ignore-lock --port ${PORT}`,
    url: `http://localhost:${PORT}/awesome-ev-charging/`,
    env: { AEC_DATA_DIR: 'fixtures/data' },
    reuseExistingServer: false,
    timeout: 120_000,
  },
});
