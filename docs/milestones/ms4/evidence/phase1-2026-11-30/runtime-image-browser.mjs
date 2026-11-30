// Read-only browser smoke of the freshly rebuilt runtime image on temporary port 5177.
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { writeFileSync } from 'node:fs';

const root = fileURLToPath(new URL('../../../../../', import.meta.url));
const output = fileURLToPath(new URL('./', import.meta.url));
const require = createRequire(resolve(root, 'apps/web/package.json'));
const { chromium, expect } = require('@playwright/test');
const browser = await chromium.launch();
const page = await browser.newPage();
const summary = { baseURL: 'http://127.0.0.1:5177', analysis_requests: 0, page_errors: [] };
page.on('pageerror', error => summary.page_errors.push(error.message));
page.on('request', request => {
  if (request.method() === 'POST' && /\/api\/v1\/(analyze|discussions)$/.test(new URL(request.url()).pathname)) summary.analysis_requests++;
});
try {
  const response = await page.goto(summary.baseURL);
  expect(response.status()).toBe(200);
  await expect(page.getByRole('heading', { name: 'Check the facts behind an argument', exact: true })).toBeVisible();
  await expect(page.getByText('Live analysis ready', { exact: true })).toBeVisible({ timeout: 60000 });
  await page.getByRole('button', { name: 'Load example', exact: true }).click();
  await expect(page.locator('#live-claim')).toBeFocused();
  await expect(page.locator('#live-claim')).toContainText('Personal consumption expenditures');
  expect(summary.analysis_requests).toBe(0);
  expect(summary.page_errors).toEqual([]);
  summary.phase1_heading_visible = true;
  summary.load_example_passed = true;
  summary.passed = true;
} finally {
  writeFileSync(resolve(output, 'runtime-image-browser.json'), JSON.stringify(summary, null, 2) + '\n');
  await browser.close();
}
