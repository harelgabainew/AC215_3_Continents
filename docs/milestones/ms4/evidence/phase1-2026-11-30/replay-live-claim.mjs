// Screenshot-only replay of this phase's saved real response. No provider calls.
// The initial live drawer captures caught CSS transitions; retain those originals.
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { readFileSync, writeFileSync } from 'node:fs';

const root = fileURLToPath(new URL('../../../../../', import.meta.url));
const output = fileURLToPath(new URL('./', import.meta.url));
const require = createRequire(resolve(root, 'apps/web/package.json'));
const { chromium, expect } = require('@playwright/test');
const response = JSON.parse(readFileSync(resolve(output, 'live-claim-response.json'), 'utf8'));
const summary = { evidence_class: 'Screenshot replay of saved live-claim-response.json; all API requests intercepted', screenshots: [], page_errors: [] };
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, reducedMotion: 'reduce' });
page.on('pageerror', error => summary.page_errors.push(error.message));
await page.route('**/api/v1/**', route => {
  const path = new URL(route.request().url()).pathname;
  if (path === '/api/v1/ready') return route.fulfill({ json: { ready: true, mode: 'live' } });
  if (path === '/api/v1/analyze') return route.fulfill({ json: response });
  return route.fulfill({ status: 404, json: {} });
});
try {
  await page.goto('http://127.0.0.1:5175');
  await expect(page.getByText('Live analysis ready', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Load example', exact: true }).click();
  await page.getByRole('button', { name: 'Analyze claim', exact: true }).click();
  await expect(page.locator('#argument-C2')).toBeVisible();
  for (const result of response.claim_results) {
    await page.getByRole('button', { name: `View evidence for ${result.claim.claim_id}`, exact: true }).click();
    await expect(page.getByRole('dialog').locator('.live-review')).toContainText(result.claim.metric);
    const filename = `screenshots/recorded-live-evidence-${result.claim.claim_id}.png`;
    await page.screenshot({ path: resolve(output, filename), fullPage: true, animations: 'disabled' });
    summary.screenshots.push(filename);
    await page.keyboard.press('Escape');
    await expect(page.getByRole('dialog')).not.toBeVisible();
  }
  expect(summary.page_errors).toEqual([]);
  summary.passed = true;
} finally {
  writeFileSync(resolve(output, 'replay-live-claim-summary.json'), JSON.stringify(summary, null, 2) + '\n');
  await browser.close();
}
