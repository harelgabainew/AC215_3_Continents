// Phase 2 app screenshots using existing saved responses; all API calls intercepted.
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { readFileSync, mkdirSync } from 'node:fs';
const root = fileURLToPath(new URL('../../../../../', import.meta.url));
const output = fileURLToPath(new URL('./', import.meta.url));
const require = createRequire(resolve(root, 'apps/web/package.json'));
const { chromium, expect } = require('@playwright/test');
const job = JSON.parse(readFileSync(resolve(root, 'docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/browser-live-final-synth001-corrected/latest-job.json'), 'utf8'));
const claim = JSON.parse(readFileSync(resolve(root, 'docs/milestones/ms4/evidence/phase1-2026-11-30/live-claim-response.json'), 'utf8'));
const partial = JSON.parse(readFileSync(resolve(root, 'tests/fixtures/jev/responses.json'), 'utf8'))['ARG-019'];
partial.schema_version = '0.10.0';
mkdirSync(resolve(output, 'screenshots'), { recursive: true });
const browser = await chromium.launch();
try {
  for (const [device, viewport] of [['desktop', { width: 1280, height: 900 }], ['mobile', { width: 390, height: 844 }]]) {
    for (const [scenario, response] of [['claim', claim], ['partial', partial], ['discussion', null]]) {
      const context = await browser.newContext({ viewport, reducedMotion: 'reduce', locale: 'en-US', timezoneId: 'UTC' });
      const page = await context.newPage();
      page.on('pageerror', error => { throw error; });
      await page.route('**/api/v1/**', route => {
        const path = new URL(route.request().url()).pathname;
        if (path === '/api/v1/ready') return route.fulfill({ json: { ready: true, mode: 'live' } });
        if (path === '/api/v1/discussions/capabilities') return route.fulfill({ json: { schema_version: 'discussion-1.0', enabled: true, synthesis_enabled: true, limits: { max_sources: 5, max_source_characters: 8000, max_total_characters: 16000, max_source_tokens: 240, max_total_tokens: 600 }, reason: null } });
        if (path === '/api/v1/analyze') return route.fulfill({ json: response });
        if (path.startsWith('/api/v1/discussions')) return route.fulfill({ status: route.request().method() === 'POST' ? 202 : 200, json: job });
        throw new Error(`Unexpected API call: ${path}`);
      });
      await page.goto('http://127.0.0.1:5175');
      await expect(page.getByText('Live analysis ready', { exact: true })).toBeVisible();
      if (response) {
        await page.locator('#live-claim').fill(response.submitted_text);
        await page.getByRole('button', { name: 'Analyze claim', exact: true }).click();
        await expect(page.locator('#argument-C1')).toBeVisible();
      } else {
        await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
        await page.getByLabel('Main post text', { exact: true }).fill(job.request.main_post.text);
        for (const [i, comment] of job.request.comments.entries()) {
          await page.getByRole('button', { name: 'Add comment', exact: true }).click();
          await page.getByLabel(`Comment ${i + 1} author`, { exact: true }).fill(comment.author);
          await page.getByLabel(`Comment ${i + 1} text`, { exact: true }).fill(comment.text);
          await page.getByLabel(`Comment ${i + 1} replies to`, { exact: true }).selectOption(comment.reply_to ?? '');
        }
        await page.getByText('Reference date and time zone', { exact: true }).click();
        await page.getByLabel('Original discussion date (optional)').fill(job.request.reference_date);
        await page.getByLabel('Named time zone').fill(job.request.time_zone);
        await page.getByRole('button', { name: 'Analyze live discussion' }).click();
        await expect(page.getByRole('heading', { name: 'Every contribution', exact: true })).toBeVisible();
      }
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({ path: resolve(output, `screenshots/${scenario}-${device}.png`), fullPage: true, animations: 'disabled' });
      if(response) {
        await expect(page.getByRole('region',{name:'At a glance',exact:true})).toBeVisible();
        await page.getByRole('button',{name:'View evidence for C1',exact:true}).click();
        await expect(page.getByRole('dialog').locator('.live-observations')).toBeVisible();
        await page.screenshot({path:resolve(output,`screenshots/${scenario}-drawer-${device}.png`),animations:'disabled'});
        await page.keyboard.press('Escape');
      }
      if (!response) {
        await expect(page.getByRole('region',{name:'Evidence coverage',exact:true})).toContainText('1 of 4');
        await expect(page.locator('#discussion-source-comment_3 .classification-tags')).toContainText('Opposes main post');
        await expect(page.locator('#discussion-source-comment_1')).toContainText('Needs clarification');
        await page.getByRole('button',{name:'Review contribution comment_1',exact:true}).click();
        await expect(page.getByRole('dialog')).toContainText('Original comment');
        await page.screenshot({path:resolve(output,`screenshots/comment-drawer-${device}.png`),animations:'disabled'});
        await page.getByRole('button',{name:'Inspect unresolved check',exact:true}).click();
        await expect(page.getByRole('dialog')).toContainText('no_schema');
        await page.screenshot({path:resolve(output,`screenshots/unresolved-check-${device}.png`),animations:'disabled'});
        await page.keyboard.press('Escape');
        await page.getByRole('navigation', { name: 'Discussion workflow' }).getByRole('button', { name: 'Perspectives', exact: true }).click();
        await expect(page.getByRole('region', { name: 'Arbiter assessment' })).toBeVisible();
        await page.screenshot({ path: resolve(output, `screenshots/perspectives-${device}.png`), fullPage: true, animations: 'disabled' });
      }
      await context.close();
      console.log(`Captured ${scenario} / ${device}`);
    }
  }
} finally { await browser.close(); }
