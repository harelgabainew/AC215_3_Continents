// One real PCE -> industrial production request through the local frontend.
// No API interception or generation of a Discussion job.
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { writeFileSync } from 'node:fs';

const root = fileURLToPath(new URL('../../../../../', import.meta.url));
const output = fileURLToPath(new URL('./', import.meta.url));
const require = createRequire(resolve(root, 'apps/web/package.json'));
const { chromium, expect } = require('@playwright/test');
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, reducedMotion: 'reduce' });
const summary = { baseURL: 'http://127.0.0.1:5175', evidence_class: 'real local Jev/RAG/FRED request', page_errors: [] };
page.on('pageerror', error => summary.page_errors.push(error.message));
try {
  await page.goto(summary.baseURL);
  await expect(page.getByRole('heading', { name: 'Check the facts behind an argument', exact: true })).toBeVisible();
  await expect(page.getByText('Live analysis ready', { exact: true })).toBeVisible({ timeout: 180000 });
  await page.getByRole('button', { name: 'Load example', exact: true }).click();
  summary.input = await page.locator('#live-claim').inputValue();
  await page.screenshot({ path: resolve(output, 'screenshots/live-claim-input.png'), fullPage: true });
  const pending = page.waitForResponse(response => response.url().endsWith('/api/v1/analyze'), { timeout: 330000 });
  console.log('Submitting the existing PCE example once through the live local app.');
  await page.getByRole('button', { name: 'Analyze claim', exact: true }).click();
  const response = await pending;
  summary.http_status = response.status();
  const body = await response.json();
  writeFileSync(resolve(output, 'live-claim-response.json'), JSON.stringify(body, null, 2) + '\n');
  expect(response.status()).toBe(200);
  await expect(page.locator('#argument-C2')).toBeVisible();
  await expect(page.getByRole('tab', { name: 'Evidence map', exact: true })).toHaveCount(0);
  summary.claims = body.claim_results.map(result => ({ id: result.claim.claim_id, series: result.claim.series_id, verdict: result.verdict }));
  summary.relationships = body.relationships.map(result => ({ gate: result.gate, ere_status: result.ere_status, assessment_status: result.assessment_status }));
  expect(summary.claims.map(result => result.series)).toEqual(['PCE', 'INDPRO']);
  await page.screenshot({ path: resolve(output, 'screenshots/live-claim-evidence.png'), fullPage: true });
  for (const result of body.claim_results) {
    await page.getByRole('button', { name: `View evidence for ${result.claim.claim_id}`, exact: true }).click();
    await expect(page.getByRole('dialog').locator('.live-review')).toContainText(result.claim.metric);
    await page.screenshot({ path: resolve(output, `screenshots/live-evidence-${result.claim.claim_id}.png`), fullPage: true, animations: 'disabled' });
    await page.keyboard.press('Escape');
  }
  await expect(page.getByRole('heading', { name: 'Relationship assessment', exact: true })).toBeVisible();
  expect(summary.page_errors).toEqual([]);
  summary.passed = true;
  console.log(JSON.stringify(summary, null, 2));
} catch (error) {
  summary.passed = false;
  summary.error = String(error);
  await page.screenshot({ path: resolve(output, 'screenshots/live-claim-failure.png'), fullPage: true });
  throw error;
} finally {
  writeFileSync(resolve(output, 'live-claim-summary.json'), JSON.stringify(summary, null, 2) + '\n');
  await browser.close();
}
