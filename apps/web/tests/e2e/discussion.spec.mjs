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
  role,
  asPasted,
  asText,
  pastedRequest,
} from '../discussion-fixtures.mjs';

async function open(page, cap = capabilities) {
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/discussions/capabilities', (route) =>
    route.fulfill({ json: cap }),
  );
  await page.goto('/app');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  await expect(
    page.getByText(
      cap.enabled
        ? 'Discussion service enabled'
        : 'Discussion analysis is disabled',
      { exact: true },
    ),
  ).toBeVisible();
}
async function fill(page) {
  await page
    .getByLabel('Paste the post and comments')
    .fill(asText(discussionRequest()));
}
test('live mode is explicit and disabled capabilities cannot submit or create live jobs', async ({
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
    page.getByRole('button', { name: 'Analyze discussion' }),
  ).toBeDisabled();
  expect(mutations).toEqual([]);
});
test('submit freezes attributed input, shows server stages and partial facts, and cancels the server job', async ({
  page,
}) => {
  const base = asPasted(discussionJob());
  const progressive = asPasted(
    discussionJob({ status: 'running', revision: 1 }),
  );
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
  await page.getByRole('button', { name: 'Analyze discussion' }).click();
  await expect(
    page.getByRole('heading', {
      name: 'Checking the discussion…',
      exact: true,
    }),
  ).toBeVisible();
  expect(sent).toEqual(pastedRequest());
  // Both contributions are processed in the next status, so their boxes exist.
  await expect(
    page.getByRole('heading', { name: 'Results so far · 2 of 2', exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole('region', { name: 'Discussion screening' }),
  ).toContainText('2 of 2 contributions processed');
  await expect(
    page.getByRole('region', { name: 'Discussion processing' }),
  ).toContainText('support report: unavailable');
  await expect(
    page
      .locator('#discussion-source-comment_1')
      .getByText('Comment author', { exact: true }),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'Inspect post / C2 evidence', exact: true })
    .click();
  await expect(page.getByRole('dialog')).toContainText('Unemployment Rate');
  await page.keyboard.press('Escape');
  // Cancelling works like Claim: once stopped, back to the editable input.
  await page
    .getByRole('button', { name: 'Cancel calculations', exact: true })
    .click();
  await expect(
    page.getByRole('heading', {
      name: 'Check the facts behind an argument',
      exact: true,
    }),
  ).toBeVisible();
  await expect(page.getByLabel('Paste the post and comments')).not.toBeEmpty();
  expect(cancelled).toBe(true);
  const stopped = gets;
  await page.waitForTimeout(2000);
  expect(gets).toBe(stopped);
});
test('a plain /app starts at the input step; only the job link reopens the last discussion', async ({
  page,
}) => {
  const job = asPasted(completedDiscussion());
  await page.route('**/api/v1/discussions', (route) =>
    route.fulfill({ status: 202, json: job }),
  );
  await page.route(`**/api/v1/discussions/${job.job_id}`, (route) =>
    route.fulfill({ json: job }),
  );
  await open(page, { ...capabilities, synthesis_enabled: true });
  await fill(page);
  await page.getByRole('button', { name: 'Analyze discussion' }).click();
  const perspectives = page.getByRole('heading', {
    name: 'Compare the cases',
    exact: true,
  });
  await expect(perspectives).toBeVisible();
  await expect(page).toHaveURL(`/app?discussion=${job.job_id}`);

  await page.goto('/app');
  await expect(
    page.getByRole('tab', { name: 'Claim', exact: true }),
  ).toHaveAttribute('aria-selected', 'true');
  await expect(
    page.getByRole('button', { name: 'Your input', exact: true }),
  ).toHaveAttribute('aria-current', 'step');
  await expect(perspectives).toHaveCount(0);
  await expect(page).toHaveURL('/app');

  await page.goBack();
  await expect(perspectives).toBeVisible();
});
test('refresh resumes the same job, citations retain ownership, edits start a clean revision, and narrow layout stays usable', async ({
  page,
}) => {
  const job = asPasted(completedDiscussion());
  job.result.roles.arbiter.conclusion.push({
    text: 'The asserted relationship has its own assessment.',
    citation_ids: ['relationship:post:L1'],
  });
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
  await page.getByRole('button', { name: 'Analyze discussion' }).click();
  // A finished discussion opens on Perspectives, its end result.
  await expect(
    page.getByRole('heading', { name: 'Compare the cases', exact: true }),
  ).toBeVisible();
  const beforeReload = readinessCalls;
  await page.reload();
  // The input tabs can disappear before restoration finishes on mobile.
  // Assert the restored job, not that transient input screen.
  await expect(
    page.getByRole('heading', { name: 'Compare the cases', exact: true }),
  ).toBeVisible();
  const results = steps(page).getByRole('button', {
    name: 'Results',
    exact: true,
  });
  const yourInput = steps(page).getByRole('button', {
    name: 'Your input',
    exact: true,
  });
  const resultsHeading = page.getByRole('heading', {
    name: 'What does the evidence say?',
    exact: true,
  });
  await results.click();
  await expect(resultsHeading).toBeVisible();
  await page.evaluate(() =>
    window.scrollTo({
      top: document.documentElement.scrollHeight,
      behavior: 'instant',
    }),
  );
  await expect(yourInput).toBeInViewport({ ratio: 1 });
  await yourInput.click();
  await expect(yourInput).toHaveAttribute('aria-current', 'step');
  await expect(
    page.getByRole('region', { name: 'Original discussion' }),
  ).toContainText(job.request.comments[0].text);
  await results.click();
  await expect(resultsHeading).toBeVisible();
  expect(submits).toBe(1);
  expect(readinessCalls).toBe(beforeReload);
  // A finished job keeps its stage record under Details, not at the top.
  await expect(
    page.getByRole('region', { name: 'Discussion processing' }),
  ).toHaveCount(0);
  await page.getByText('Details and provenance', { exact: true }).click();
  await expect(page.locator('.discussion-more')).toContainText(
    'arbiter report: accepted',
  );
  await expect(page).toHaveURL(`/app?discussion=${job.job_id}`);
  // Both of the post's claims were checked, so its uncertain extraction is
  // kept in the details rather than flagged on the card.
  await expect(page.locator('#discussion-source-post')).not.toContainText(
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
  // The discussion branches into the two cases, which converge into the arbiter.
  const roleCards = page.locator('.pv-card');
  await expect(roleCards).toHaveCount(3);
  await expect(roleCards.nth(0)).toHaveAttribute(
    'aria-label',
    'Supporting case',
  );
  await expect(roleCards.nth(1)).toHaveAttribute('aria-label', 'Opposing case');
  await expect(roleCards.nth(2)).toHaveAttribute(
    'aria-label',
    'Arbiter assessment',
  );
  // The full assessment, with every paragraph's citations, opens in the drawer.
  const openArbiter = () =>
    page
      .getByRole('button', { name: 'Read the full arbiter assessment' })
      .click();
  await openArbiter();
  const drawer = page.getByRole('dialog');
  const sourceLink = drawer
    .getByRole('button', {
      name: 'View Post author · Main post · Original statement',
      exact: true,
    })
    .first();
  await sourceLink.focus();
  await expect(sourceLink).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(drawer.locator('summary').first()).toBeFocused();
  await sourceLink.click();
  await expect(page.getByRole('dialog')).toContainText(
    'Source assertion: this establishes what the participant said',
  );
  await page
    .getByRole('dialog')
    .getByText('Citation details', { exact: true })
    .click();
  await expect(
    page.getByRole('dialog').getByText('source:post', { exact: true }),
  ).toBeVisible();
  await page.keyboard.press('Escape');
  // A fact on the arbiter's scale opens its evidence straight from the card.
  await page
    .getByRole('region', { name: 'Arbiter assessment' })
    .locator('.pv-weight', { hasText: 'Inflation' })
    .click();
  await expect(page.getByRole('dialog')).toContainText('Consumer Price Index');
  await page.keyboard.press('Escape');
  await openArbiter();
  await page
    .getByRole('dialog')
    .getByRole('button', {
      name: 'View Post author · Main post · Relationship 1',
      exact: true,
    })
    .click();
  await expect(page.getByRole('dialog')).toContainText(
    'Relationship validity remains unassessed',
  );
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
  // Editing reopens the submitted discussion as text in the same box.
  await expect(page.getByLabel('Paste the post and comments')).toHaveValue(
    asText(job.request),
  );
  await expect(
    page.getByRole('heading', { name: 'Checked discussion', exact: true }),
  ).toHaveCount(0);
  await page.getByRole('button', { name: 'Load example', exact: true }).click();
  await expect(page.getByLabel('Paste the post and comments')).toHaveValue(
    asText(example),
  );
  expect(submits).toBe(1);
});

for (const status of ['pending', 'unavailable']) {
  test(`arbiter follows both cases when its report is ${status}`, async ({
    page,
  }) => {
    const job = asPasted(completedDiscussion());
    job.status = status === 'pending' ? 'running' : 'partial';
    job.result.roles.arbiter = role('arbiter', status);
    const stage = job.stages.find((s) => s.id === 'arbiter');
    stage.status = status === 'pending' ? 'pending' : 'skipped';
    stage.attempts = 0;
    stage.error_code = status === 'pending' ? null : 'synthesis_disabled';
    await page.route('**/api/v1/discussions', (route) =>
      route.fulfill({ status: 202, json: job }),
    );
    await page.route(`**/api/v1/discussions/${job.job_id}`, (route) =>
      route.fulfill({ json: job }),
    );
    await open(page, { ...capabilities, synthesis_enabled: true });
    await fill(page);
    await page.getByRole('button', { name: 'Analyze discussion' }).click();
    // With the evidence assembled, the discussion moves on to Perspectives.
    await expect(
      page.getByRole('heading', {
        name:
          status === 'pending' ? 'Preparing the cases…' : 'Compare the cases',
        exact: true,
      }),
    ).toBeVisible();
    if (status === 'pending') {
      // Its card is already in place, waiting, with no generated text.
      const arbiter = page.getByRole('region', { name: 'Arbiter assessment' });
      await expect(arbiter).toHaveAttribute('aria-busy', 'true');
      await expect(arbiter).toContainText('Waiting');
      await expect(arbiter).toContainText(
        'Weighs both cases once they are written.',
      );
      await expect(page.locator('.pv-card').last()).toHaveAttribute(
        'aria-label',
        'Arbiter assessment',
      );
      await expect(page.getByRole('status')).toContainText(
        'Moving to the next report',
      );
      await expect(page.getByText('2 of 3 reports done')).toBeVisible();
    } else {
      // The cases converge into the arbiter, last in the flow.
      const arbiter = page.locator('.pv-card').last();
      await expect(arbiter).toHaveAttribute('aria-label', 'Arbiter assessment');
      await expect(arbiter).toContainText('This report is unavailable');
      await expect(
        arbiter.getByText('AI-generated interpretation', { exact: true }),
      ).toHaveCount(0);
    }
    await expect(
      page.getByRole('region', { name: 'Supporting case' }),
    ).toContainText('Factual results do not establish');
  });
}
test('invalid status response cannot replace verified evidence or create generated prose', async ({
  page,
}) => {
  const job = asPasted(discussionJob());
  // A running job keeps polling automatically, so the next status response
  // arrives without any manual refresh.
  const running = { ...job, status: 'running' };
  let invalid = false;
  await page.route('**/api/v1/discussions', (route) =>
    route.fulfill({ status: 202, json: { ...running, revision: 1 } }),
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
        : running,
    }),
  );
  await open(page);
  await fill(page);
  await page.getByRole('button', { name: 'Analyze discussion' }).click();
  const results = page.getByRole('heading', {
    name: 'Results so far · 2 of 2',
    exact: true,
  });
  await expect(results).toBeVisible();
  invalid = true;
  await expect(page.getByRole('alert')).toContainText(
    'unexpected discussion response',
    { timeout: 15_000 },
  );
  await expect(results).toBeVisible();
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
  await expect(page.getByLabel('Paste the post and comments')).toHaveValue(
    asText(example),
  );
  await expect(page.locator('.paste-box')).toContainText(
    `${1 + example.comments.length} contributions`,
  );
  expect(submissions).toEqual([]);
  await expect(
    page.getByRole('heading', { name: 'Checked discussion', exact: true }),
  ).toHaveCount(0);
  await page.screenshot({
    path: test.info().outputPath('discussion-input-example.png'),
    fullPage: true,
    animations: 'disabled',
  });
  await page
    .getByRole('button', { name: 'Analyze discussion', exact: true })
    .click();
  await expect(page.getByRole('alert')).toContainText(
    'Discussion request could not be completed',
  );
  // Unchanged example text keeps its reply targets and reference date.
  expect(submissions).toEqual([example]);
  await expect(page.getByLabel('Paste the post and comments')).toHaveValue(
    asText(example),
  );
});

/** The completed fixture mid-run: the given stages done, reports pending. */
function midway(done, revision) {
  const job = asPasted(completedDiscussion());
  job.status = 'running';
  job.revision = revision;
  job.stages = job.stages.map((s, i) => ({
    ...s,
    status: i < done ? 'completed' : i === done ? 'running' : 'pending',
  }));
  for (const name of ['support', 'oppose', 'arbiter'])
    job.result.roles[name] = role(name, 'pending');
  return job;
}
async function runThrough(page, jobs) {
  const at = { index: 0 };
  await page.route('**/api/v1/discussions', (route) =>
    route.fulfill({ status: 202, json: jobs[0] }),
  );
  await page.route(`**/api/v1/discussions/${jobs[0].job_id}`, (route) =>
    route.fulfill({ json: jobs[at.index] }),
  );
  await open(page, { ...capabilities, synthesis_enabled: true });
  await fill(page);
  await page.getByRole('button', { name: 'Analyze discussion' }).click();
  return at;
}
const steps = (page) =>
  page.getByRole('navigation', { name: 'Discussion workflow' });

test('a watched checkpoint carries on into Perspectives, with the switch at hand', async ({
  page,
}) => {
  // Two contributions: classify and verify each, then assemble (index 4).
  const at = await runThrough(page, [midway(1, 1), midway(5, 2)]);
  await expect(
    page.getByRole('heading', { name: 'Checking the discussion…' }),
  ).toBeVisible();
  // Scrolled a little into the scene: Perspectives takes its place on screen
  // (scroll anchoring would otherwise follow the results and jump the page).
  await page.evaluate(() => window.scrollTo(0, 120));
  const scrolled = await page.evaluate(() => window.scrollY);
  const sceneTop = await page
    .locator('.discussion-checkpoint')
    .evaluate((el) => el.getBoundingClientRect().top);
  at.index = 1;
  await expect(
    page.getByRole('heading', { name: 'Preparing the cases…' }),
  ).toBeVisible({ timeout: 15_000 });
  expect(scrolled).toBeGreaterThan(0);
  const flowTop = await page
    .locator('.pv-flow')
    .evaluate((el) => el.getBoundingClientRect().top);
  expect(Math.abs(flowTop - sceneTop)).toBeLessThan(2);
  // The flow is in place from the start: the case being written, the one
  // waiting its turn and the arbiter, each filled when its report exists.
  await expect(page.getByRole('status')).toContainText(
    'Writing the supporting case',
  );
  const supporting = page.getByRole('region', { name: 'Supporting case' });
  await expect(supporting).toHaveAttribute('aria-busy', 'true');
  await expect(supporting).toContainText('Writing');
  await expect(supporting).toContainText(
    'Reading 2 checks from 2 contributions.',
  );
  await expect(
    page.getByRole('region', { name: 'Opposing case' }),
  ).toContainText('Next, from the same evidence.');
  await expect(
    page.getByRole('region', { name: 'Arbiter assessment' }),
  ).toContainText('Waiting');
  const perspectives = steps(page).getByRole('button', {
    name: 'Perspectives (in progress)',
  });
  await expect(perspectives).toHaveAttribute('aria-current', 'step');
  // Results are one click away.
  await steps(page)
    .getByRole('button', { name: 'Results', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await expect(page.locator('.dcp-elsewhere')).toContainText(
    'The cases are being prepared in Perspectives',
  );
  await expect(page.locator('.discussion-checkpoint')).toHaveCount(0);
});

test('reading the claims is not interrupted when Perspectives begins', async ({
  page,
}) => {
  const at = await runThrough(page, [midway(3, 1), midway(5, 2)]);
  // Reading: a contribution's details are open in the drawer.
  await page
    .getByRole('button', { name: 'Review contribution post', exact: true })
    .click();
  await expect(page.getByRole('dialog')).toBeVisible();
  at.index = 1;
  // The page behind the open drawer is hidden from assistive tech, so wait on
  // the step's state directly.
  await expect(
    page.locator('.dcp-switch .workflow-step.is-live'),
  ).toContainText('Perspectives', { timeout: 15_000 });
  await page.keyboard.press('Escape');
  await expect(
    steps(page).getByRole('button', { name: 'Perspectives (in progress)' }),
  ).toBeVisible();
  // Still on the claims, which now point to Perspectives instead of moving.
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await expect(page.locator('.dcp-elsewhere')).toContainText(
    'The cases are being prepared in Perspectives',
  );
  await page.getByRole('button', { name: 'Watch Perspectives' }).click();
  await expect(
    page.getByRole('heading', { name: 'Preparing the cases…' }),
  ).toBeVisible();
});
