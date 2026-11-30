// Evidence capture only. API responses are intercepted fixtures, not live analysis.
// Run from the repository root with a built frontend at http://127.0.0.1:5175.
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { createHash } from 'node:crypto';

const root = fileURLToPath(new URL('../../../../../', import.meta.url));
const output = fileURLToPath(new URL('./', import.meta.url));
const web = resolve(root, 'apps/web');
const require = createRequire(resolve(web, 'package.json'));
const { chromium, expect } = require('@playwright/test');
const { capabilities, discussionJob, completedDiscussion } = await import(
  pathToFileURL(resolve(web, 'tests/discussion-fixtures.mjs')).href
);
const recordings = JSON.parse(readFileSync(resolve(root, 'tests/fixtures/jev/responses.json'), 'utf8'));
const baseURL = process.env.PHASE1_CAPTURE_URL || 'http://127.0.0.1:5175';
const results = { baseURL, evidence_class: 'local built frontend, intercepted API fixtures; no providers', screenshots: [], errors: [] };
mkdirSync(resolve(output, 'screenshots'), { recursive: true });
const browser = await chromium.launch();

async function openPage(viewport, response = null, job = null) {
  const context = await browser.newContext({
    viewport, locale: 'en-US', timezoneId: 'UTC', colorScheme: 'light', reducedMotion: 'reduce',
    ...(viewport.width < 500 ? { isMobile: true, hasTouch: true } : {}),
  });
  const page = await context.newPage();
  page.on('pageerror', error => results.errors.push(error.message));
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/api/v1/ready') return route.fulfill({ json: { ready: true, mode: 'live' } });
    if (path === '/api/v1/discussions/capabilities') return route.fulfill({ json: { ...capabilities, synthesis_enabled: true } });
    if (path === '/api/v1/analyze' && response) {
      expect(route.request().postDataJSON().text).toBe(response.submitted_text);
      return route.fulfill({ json: response });
    }
    if (path === '/api/v1/discussions' && job) return route.fulfill({ status: 202, json: job });
    if (job && path === `/api/v1/discussions/${job.job_id}`) return route.fulfill({ json: job });
    results.errors.push(`Unexpected API request: ${route.request().method()} ${path}`);
    return route.fulfill({ status: 503, json: { detail: 'No live backend used in baseline capture.' } });
  });
  await page.goto(baseURL);
  await expect(page.getByText('Live analysis ready', { exact: true })).toBeVisible();
  return { context, page };
}

async function capture(page, name, source) {
  await page.evaluate(() => document.fonts.ready);
  const dimensions = await page.evaluate(() => ({ viewport: window.innerWidth, scroll: document.documentElement.scrollWidth }));
  expect(dimensions.scroll).toBeLessThanOrEqual(dimensions.viewport + 1);
  const filename = `screenshots/${name}.png`;
  const png = await page.screenshot({ path: resolve(output, filename), fullPage: true, animations: 'disabled' });
  results.screenshots.push({ filename, source, width: png.readUInt32BE(16), height: png.readUInt32BE(20), sha256: createHash('sha256').update(png).digest('hex') });
  console.log(`Captured ${filename}`);
}

async function submitClaim(page, response) {
  await page.locator('#live-claim').fill(response.submitted_text);
  await page.getByRole('button', { name: 'Analyze claim', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'What does the evidence say?' })).toBeVisible();
}

async function submitDiscussion(page, job, perspectives = true) {
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  await expect(page.getByText('Live discussion service enabled', { exact: true })).toBeVisible();
  await page.getByLabel('Main post text', { exact: true }).fill(job.request.main_post.text);
  await page.getByRole('button', { name: 'Add comment', exact: true }).click();
  await page.getByLabel('Comment 1 author', { exact: true }).fill(job.request.comments[0].author);
  await page.getByLabel('Comment 1 text', { exact: true }).fill(job.request.comments[0].text);
  await page.getByText('Reference date and time zone', { exact: true }).click();
  await page.getByLabel('Original discussion date (optional)').fill(job.request.reference_date);
  await page.getByLabel('Named time zone').fill('UTC');
  await page.getByRole('button', { name: 'Analyze live discussion' }).click();
  if (!perspectives) {
    await expect(page.getByRole('heading', { name: 'Analyzing the discussion', exact: true })).toBeVisible();
    return;
  }
  await expect(page.getByRole('heading', { name: 'Every contribution', exact: true })).toBeVisible();
  await page.getByRole('navigation', { name: 'Discussion workflow' }).getByRole('button', { name: 'Perspectives', exact: true }).click();
  await expect(page.getByRole('region', { name: 'Arbiter assessment' })).toBeVisible();
}

try {
  for (const [device, viewport] of [['desktop', { width: 1280, height: 900 }], ['mobile', { width: 390, height: 844 }]]) {
    const claim = discussionJob().result.sources[0].analysis;
    let { page, context } = await openPage(viewport, claim);
    await capture(page, `${device}-claim-input`, 'Current default input; readiness intercepted.');
    await submitClaim(page, claim);
    await expect(page.locator('#argument-C1')).toBeVisible();
    await capture(page, `${device}-claim-evidence`, 'ARG-006 frozen recording, 0.10.0 envelope as used by discussion browser fixture.');
    await context.close();

    const ambiguous = structuredClone(recordings['ARG-019']);
    ambiguous.schema_version = '0.10.0';
    ({ page, context } = await openPage(viewport, ambiguous));
    await submitClaim(page, ambiguous);
    await expect(page.getByText('Needs clarification', { exact: true }).first()).toBeVisible();
    await capture(page, `${device}-claim-clarification`, 'ARG-019 frozen partial-grounding recording; only transport version updated to 0.10.0.');
    await context.close();

    ({ page, context } = await openPage(viewport));
    await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
    await expect(page.getByText('Live discussion service enabled', { exact: true })).toBeVisible();
    await page.getByRole('button', { name: 'Load example', exact: true }).click();
    await capture(page, `${device}-discussion-input`, 'Existing Discussion Load example, no submission.');
    await context.close();

    const running = discussionJob({ status: 'running', result: null });
    running.stages = running.stages.map(stage => ({ ...stage, status: 'pending', attempts: 0, error_code: null }));
    running.stages[0] = { ...running.stages[0], status: 'completed', attempts: 1 };
    running.stages[1] = { ...running.stages[1], status: 'running', attempts: 1 };
    ({ page, context } = await openPage(viewport, null, running));
    await submitDiscussion(page, running, false);
    await expect(page.getByRole('region', { name: 'Discussion processing' })).toContainText('Checking facts.');
    await expect(page.getByRole('progressbar')).toBeHidden();
    await capture(page, `${device}-discussion-processing`, 'Running server-job fixture; current verification stage, technical counts collapsed.');
    await context.close();

    for (const [state, job] of [['completed', completedDiscussion()], ['incomplete', discussionJob()]]) {
      ({ page, context } = await openPage(viewport, null, job));
      await submitDiscussion(page, job);
      const arbiter = page.getByRole('region', { name: 'Arbiter assessment' });
      await expect(arbiter).toContainText(state === 'completed' ? 'Factual results do not establish' : 'This report is unavailable.');
      await capture(page, `${device}-discussion-${state}`, state === 'completed' ? 'completedDiscussion() synthetic role text, recorded factual input.' : 'discussionJob(): partial result with synthesis-disabled roles; no successful arbiter invented.');
      await context.close();
    }
  }
  expect(results.errors).toEqual([]);
} finally {
  await browser.close();
  writeFileSync(resolve(output, 'capture-results.json'), JSON.stringify(results, null, 2) + '\n');
}
