import { expect, test } from '@playwright/test';
import { readFileSync } from 'node:fs';
const example = JSON.parse(
  readFileSync(
    new URL('../../features/input/discussion-example.json', import.meta.url),
    'utf8',
  ),
);
import {
  capabilities,
  discussionJob,
  discussionRequest,
  completedDiscussion,
} from '../discussion-fixtures.mjs';

async function open(page, cap = capabilities) {
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/discussions/capabilities', (route) =>
    route.fulfill({ json: cap }),
  );
  await page.goto('/');
  await page
    .getByRole('tab', { name: 'Discussion · Live', exact: true })
    .click();
  await expect(
    page.getByText(
      cap.enabled
        ? 'Live discussion service enabled'
        : 'Live discussion is disabled',
      { exact: true },
    ),
  ).toBeVisible();
}
async function fill(page) {
  const request = discussionRequest();
  await page
    .getByLabel('Main post text', { exact: true })
    .fill(request.main_post.text);
  await page.getByRole('button', { name: 'Add comment', exact: true }).click();
  await page
    .getByLabel('Comment 1 author', { exact: true })
    .fill('Comment author');
  await page
    .getByLabel('Comment 1 text', { exact: true })
    .fill(request.comments[0].text);
  await page.getByText('Reference date and time zone', { exact: true }).click();
  await page
    .getByLabel('Original discussion date (optional)')
    .fill('2026-10-18');
  await page.getByLabel('Named time zone').fill('UTC');
}
test('live mode is explicit, disabled capabilities cannot submit, and demos create no live jobs', async ({
  page,
}) => {
  const mutations = [];
  page.on('request', (request) => {
    if (
      request.method() === 'POST' &&
      /\/api\/v1\/(analyze|discussions)/.test(request.url())
    )
      mutations.push(request.url());
  });
  await open(page, {
    ...capabilities,
    enabled: false,
    reason: 'Discussion service is not configured.',
  });
  await expect(
    page.getByRole('button', { name: 'Analyze live discussion' }),
  ).toBeDisabled();
  await page
    .getByRole('tab', { name: 'Discussion · Demo', exact: true })
    .click();
  await page
    .getByRole('button', { name: 'Analyze discussion', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await page.getByRole('button', { name: 'Edit C1', exact: true }).click();
  await page.locator('#edit-claim').fill('A changed demo claim.');
  await page.getByRole('button', { name: 'Save claim', exact: true }).click();
  await page
    .getByRole('button', { name: 'Compare the cases', exact: true })
    .click();
  await expect(
    page.getByText('Supporting case', { exact: true }),
  ).toBeVisible();
  expect(mutations).toEqual([]);
  await expect(page.locator('.topbar summary')).toHaveText('Demo');
});
test('submit freezes attributed input, shows server stages and partial facts, and cancels the server job', async ({
  page,
}) => {
  const base = discussionJob();
  const progressive = discussionJob({ status: 'running', revision: 1 });
  progressive.result.evidence_revision = 'f'.repeat(64);
  progressive.stages = progressive.stages.map((stage) => ({
    ...stage,
    status: 'pending',
    attempts: 0,
  }));
  progressive.result.sources = progressive.result.sources.map((source) => ({
    ...source,
    status: 'pending',
    analysis: null,
    mentions: [],
  }));
  progressive.result.citations = progressive.result.citations.filter(
    (citation) => citation.kind === 'source',
  );
  let sent;
  let gets = 0;
  let cancelled = false;
  await page.route('**/api/v1/discussions', (route) => {
    sent = route.request().postDataJSON();
    expect(route.request().headers()['idempotency-key']).toBeTruthy();
    return route.fulfill({
      status: 202,
      json: progressive,
    });
  });
  await page.route(`**/api/v1/discussions/${base.job_id}`, (route) => {
    gets++;
    return route.fulfill({
      json: {
        ...base,
        status: cancelled ? 'cancelled' : 'running',
        revision: cancelled ? 5 : 3,
      },
    });
  });
  await page.route(`**/api/v1/discussions/${base.job_id}/cancel`, (route) => {
    cancelled = true;
    return route.fulfill({
      json: { ...base, status: 'cancelled', revision: 5 },
    });
  });
  await open(page);
  await fill(page);
  await page.getByRole('button', { name: 'Analyze live discussion' }).click();
  await expect(
    page.getByRole('heading', { name: 'Discussion running', exact: true }),
  ).toBeVisible();
  expect(sent).toEqual(discussionRequest());
  await expect(
    page.getByRole('heading', { name: 'Every contribution', exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole('region', { name: 'Discussion processing' }),
  ).toContainText('support report: unavailable');
  await expect(
    page
      .locator('#discussion-source-comment_1')
      .getByText('comment_1 / Comment author', { exact: true }),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'Inspect post / C2 evidence', exact: true })
    .click();
  await expect(page.getByRole('dialog')).toContainText('Unemployment Rate');
  await page.keyboard.press('Escape');
  await page
    .getByRole('button', { name: 'Cancel server job', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'Discussion cancelled', exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole('heading', { name: 'Every contribution', exact: true }),
  ).toBeVisible();
  expect(cancelled).toBe(true);
  const stopped = gets;
  await page.waitForTimeout(2000);
  expect(gets).toBe(stopped);
});
test('refresh resumes the same job, citations retain ownership, edits start a clean revision, and narrow layout stays usable', async ({
  page,
}) => {
  const job = completedDiscussion();
  job.result.sources[0].analysis.argument.status = 'partial';
  job.result.sources[0].analysis.argument.uncertainties = [
    'groups:coverage',
    'model flagged incomplete/uncertain clause coverage',
  ];
  let submits = 0;
  let readinessCalls = 0;
  page.on('request', (request) => {
    if (request.url().endsWith('/api/v1/ready')) readinessCalls++;
  });
  await page.route('**/api/v1/discussions', (route) => {
    submits++;
    return route.fulfill({ status: 202, json: job });
  });
  await page.route(`**/api/v1/discussions/${job.job_id}`, (route) =>
    route.fulfill({ json: job }),
  );
  await open(page, { ...capabilities, synthesis_enabled: true });
  await fill(page);
  await page.getByRole('button', { name: 'Analyze live discussion' }).click();
  await expect(
    page.getByRole('heading', { name: 'Discussion completed', exact: true }),
  ).toBeVisible();
  const beforeReload = readinessCalls;
  await page.reload();
  await expect(
    page.getByRole('tab', { name: 'Discussion · Live', exact: true }),
  ).toHaveAttribute('aria-selected', 'true');
  await expect(
    page.getByRole('heading', { name: 'Discussion completed', exact: true }),
  ).toBeVisible();
  expect(submits).toBe(1);
  expect(readinessCalls).toBe(beforeReload);
  await expect(
    page.getByRole('region', { name: 'Discussion processing' }),
  ).toContainText('arbiter report: accepted');
  expect(await page.evaluate(() => Object.values(sessionStorage))).toContain(
    job.job_id,
  );
  await expect(page.locator('#discussion-source-post')).toContainText(
    'Review extraction uncertainty',
  );
  await page.screenshot({
    path: test.info().outputPath('discussion-evidence.png'),
    fullPage: true,
    animations: 'disabled',
  });
  await page
    .getByRole('button', { name: 'Review contribution post', exact: true })
    .click();
  await expect(page.getByRole('dialog')).toContainText(
    'All source relationships',
  );
  await expect(page.getByRole('dialog')).toContainText(
    'Verification extraction: partial',
  );
  await expect(page.getByRole('dialog')).toContainText(
    'model flagged incomplete/uncertain clause coverage',
  );
  await expect(page.getByRole('dialog')).toContainText(
    'Source processing: completed',
  );
  await page.screenshot({
    path: test.info().outputPath('discussion-extraction-drawer.png'),
    fullPage: true,
    animations: 'disabled',
  });
  await page.keyboard.press('Escape');
  await page
    .getByRole('navigation', { name: 'Discussion workflow' })
    .getByRole('button', { name: 'Perspectives', exact: true })
    .click();
  await expect(
    page.getByRole('region', { name: 'Arbiter assessment' }),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'Inspect source:post', exact: true })
    .first()
    .click();
  await expect(page.getByRole('dialog')).toContainText(
    'Source assertion: this establishes what the participant said',
  );
  await page.keyboard.press('Escape');
  await page
    .getByRole('button', { name: 'Inspect claim:post:C1', exact: true })
    .first()
    .click();
  await expect(page.getByRole('dialog')).toContainText('Consumer Price Index');
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
  const dimensions = await page.evaluate(() => ({
    scroll: document.documentElement.scrollWidth,
    viewport: window.innerWidth,
    rightEdges: Array.from(
      document.querySelectorAll('.discussion-results > *'),
    ).map((element) => element.getBoundingClientRect().right),
  }));
  expect(dimensions.scroll).toBeLessThanOrEqual(dimensions.viewport + 1);
  for (const right of dimensions.rightEdges)
    expect(right).toBeLessThanOrEqual(dimensions.viewport + 1);
  const screenshot = await page.screenshot({
    path: test.info().outputPath('discussion-completed.png'),
    fullPage: true,
    animations: 'disabled',
  });
  expect(screenshot.readUInt32BE(16)).toBe(page.viewportSize().width);
  await page
    .getByRole('button', { name: 'Edit discussion and start a new job' })
    .click();
  await expect(page.getByLabel('Main post text', { exact: true })).toHaveValue(
    job.request.main_post.text,
  );
  await expect(
    page.getByRole('heading', { name: 'Every contribution', exact: true }),
  ).toHaveCount(0);
  await page.getByRole('button', { name: 'Load example', exact: true }).click();
  await expect(page.getByLabel('Main post text', { exact: true })).toHaveValue(
    example.main_post.text,
  );
  expect(submits).toBe(1);
});
test('invalid status response cannot replace verified evidence or create generated prose', async ({
  page,
}) => {
  const job = discussionJob();
  let invalid = false;
  await page.route('**/api/v1/discussions', (route) =>
    route.fulfill({ status: 202, json: job }),
  );
  await page.route(`**/api/v1/discussions/${job.job_id}`, (route) =>
    route.fulfill({
      json: invalid
        ? {
            ...job,
            revision: 9,
            result: {
              ...job.result,
              target: { ...job.result.target, text: 'Foreign target' },
            },
          }
        : job,
    }),
  );
  await open(page);
  await fill(page);
  await page.getByRole('button', { name: 'Analyze live discussion' }).click();
  await expect(
    page.getByRole('heading', { name: 'Discussion partial', exact: true }),
  ).toBeVisible();
  invalid = true;
  await page
    .getByRole('button', { name: 'Refresh status', exact: true })
    .click();
  await expect(page.getByRole('alert')).toContainText(
    'unexpected discussion response',
  );
  await expect(
    page.getByRole('heading', { name: 'Every contribution', exact: true }),
  ).toBeVisible();
  await expect(page.getByText('Foreign target', { exact: true })).toHaveCount(
    0,
  );
});

test('Load example fills editable live input only and submits that exact discussion once', async ({
  page,
}) => {
  const submissions = [];
  await page.route('**/api/v1/discussions', (route) => {
    submissions.push(route.request().postDataJSON());
    return route.fulfill({
      status: 503,
      json: {
        detail: {
          code: 'DISCUSSION_UNAVAILABLE',
          message: 'Offline example submission receipt.',
        },
      },
    });
  });
  await open(page, { ...capabilities, synthesis_enabled: true });
  const inputBounds = await page.locator('.input-grid').boundingBox();
  expect(inputBounds.width).toBeLessThanOrEqual(650);
  await page.getByRole('button', { name: 'Load example', exact: true }).click();
  await expect(page.getByLabel('Main post text', { exact: true })).toHaveValue(
    example.main_post.text,
  );
  for (const [index, source] of example.comments.entries()) {
    await expect(
      page.getByLabel(`Comment ${index + 1} author`, { exact: true }),
    ).toHaveValue(source.author);
    await expect(
      page.getByLabel(`Comment ${index + 1} text`, { exact: true }),
    ).toHaveValue(source.text);
    await expect(
      page.getByLabel(`Comment ${index + 1} replies to`, { exact: true }),
    ).toHaveValue(source.reply_to);
  }
  await expect(
    page.getByLabel('Original discussion date (optional)'),
  ).toHaveValue(example.reference_date);
  await expect(page.getByLabel('Named time zone')).toHaveValue(
    example.time_zone,
  );
  expect(submissions).toEqual([]);
  await expect(
    page.getByRole('heading', { name: 'Every contribution', exact: true }),
  ).toHaveCount(0);
  await expect(
    page.getByRole('button', { name: 'Add comment', exact: true }),
  ).toBeDisabled();
  await page.screenshot({
    path: test.info().outputPath('discussion-input-example.png'),
    fullPage: true,
    animations: 'disabled',
  });
  await page
    .getByRole('button', { name: 'Analyze live discussion', exact: true })
    .click();
  await expect(page.getByRole('alert')).toContainText(
    'Discussion request could not be completed',
  );
  expect(submissions).toEqual([example]);
  await expect(page.getByLabel('Main post text', { exact: true })).toHaveValue(
    example.main_post.text,
  );
});
