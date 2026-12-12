import { test, expect } from '@playwright/test';
import { discussionJob, capabilities, role } from '../discussion-fixtures.mjs';

function waiting() {
  const job = discussionJob();
  job.schema_version = 'discussion-2.0';
  Object.assign(job.request, {
    schema_version: 'discussion-2.0',
    evidence_first: true,
    focus: {
      text: job.request.main_post.text,
      source_id: 'post',
      kind: 'unclear',
    },
    facts_only: false,
    context: [],
    suggest_focus: false,
  });
  Object.assign(job, {
    status: 'waiting',
    evidence_revision: 0,
    preparation_approved: false,
    recovery_review: true,
    recovery_attempted: false,
    suggested_focus: null,
  });
  Object.assign(job.result, {
    schema_version: 'discussion-2.0',
    facts_only: false,
  });
  const source = job.result.sources[0];
  source.analysis = null;
  source.mentions = [];
  source.status = 'error';
  source.error_code = 'verification_dependency_unavailable';
  job.result.citations = job.result.citations.filter(
    (c) => c.kind === 'source',
  );
  for (const name of ['support', 'oppose', 'arbiter']) {
    job.result.roles[name] = role(name, 'pending');
    Object.assign(
      job.stages.find((s) => s.id === name),
      { status: 'pending', error_code: null },
    );
  }
  return job;
}

async function defaults(page) {
  await page.route('**/api/v1/ready', (r) =>
    r.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/preparations/capabilities', (r) =>
    r.fulfill({ json: { enabled: true, evidence_first: true } }),
  );
}

test('daily quota failure is explained during recovery, without a no-facts verdict', async ({
  page,
}) => {
  await defaults(page);
  const job = waiting();
  for (const source of job.result.sources) {
    Object.assign(source, {
      analysis: null,
      mentions: [],
      status: 'error',
      error_code: 'classification_unavailable',
    });
  }
  Object.assign(job.stages[0], {
    status: 'failed',
    error_code: 'BUDGET_EXHAUSTED',
  });
  await page.route('**/api/v1/discussions**', (r) =>
    r.fulfill({
      json: r.request().url().endsWith('/capabilities')
        ? { ...capabilities, preparation_enabled: true }
        : job,
    }),
  );
  await page.goto(`/app?discussion=${job.job_id}`);
  await expect(
    page.getByRole('region', { name: 'Optional recovery' }),
  ).toBeVisible();
  await expect(page.getByRole('alert')).toContainText('daily usage limit');
  await expect(
    page.getByRole('region', { name: 'Evidence coverage' }),
  ).toContainText('Analysis incomplete');
  await expect(page.getByText('No factual claim', { exact: true })).toHaveCount(
    0,
  );
  await expect(
    page.getByText('No factual claims found', { exact: true }),
  ).toHaveCount(0);
});

test('modern example submits directly with its known main post and no mandatory review', async ({
  page,
}) => {
  await defaults(page);
  const sent = [];
  await page.route('**/api/v1/discussions**', (r) => {
    if (r.request().url().endsWith('/capabilities'))
      return r.fulfill({
        json: { ...capabilities, preparation_enabled: true },
      });
    sent.push(r.request().postDataJSON());
    return r.fulfill({
      status: 503,
      json: { detail: 'Controlled submission capture' },
    });
  });
  await page.goto('/app');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  const form = page.locator('.discussion-import');
  await form.getByRole('button', { name: 'Load example', exact: true }).click();
  await expect(
    page.getByRole('heading', { name: 'Review the discussion' }),
  ).toHaveCount(0);
  await form
    .getByRole('button', { name: 'Analyze discussion', exact: true })
    .click();
  await expect.poll(() => sent.length).toBe(1);
  expect(sent[0].evidence_first).toBe(true);
  expect(sent[0].main_post.id).toBe('post');
  expect(sent[0].comments).toHaveLength(4);
  expect(sent[0].reference_date).toBe('2026-12-12');
  expect(sent[0].suggest_focus).toBe(false);
});

test('Claim starts on the earlier evidence loading screen without a preparation call', async ({
  page,
}) => {
  await defaults(page);
  let submitted = 0,
    prepared = 0;
  await page.route('**/api/v1/analyze', async (r) => {
    submitted++;
    await new Promise((resolve) => setTimeout(resolve, 1500));
    return r.fulfill({ json: discussionJob().result.sources[0].analysis });
  });
  await page.route('**/api/v1/preparations', (r) => {
    prepared++;
    return r.abort();
  });
  await page.goto('/app');
  await page
    .locator('#live-claim')
    .fill(discussionJob().request.main_post.text);
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  await expect(page.locator('.live-pending .checkpoint')).toBeVisible();
  await expect(
    page.getByRole('heading', {
      name: 'What does the evidence say?',
      exact: true,
    }),
  ).toBeVisible();
  expect(submitted).toBe(1);
  expect(prepared).toBe(0);
});

test('running discussion stays on evidence, then one recovery leads to perspectives', async ({
  page,
}) => {
  await defaults(page);
  const paused = waiting();
  let current = structuredClone(paused);
  const actions = [];
  current.status = 'running';
  current.result = null;
  current.recovery_review = false;
  current.stages.forEach((s, i) => {
    s.status = i === 0 ? 'running' : 'pending';
    s.error_code = null;
  });
  await page.route('**/api/v1/discussions**', (r) => {
    if (r.request().url().endsWith('/capabilities'))
      return r.fulfill({
        json: { ...capabilities, preparation_enabled: true },
      });
    if (r.request().method() === 'POST') {
      const action = r.request().postDataJSON();
      actions.push(action);
      current = structuredClone(paused);
      Object.assign(current, {
        status: 'partial',
        revision: 5,
        evidence_revision: 1,
        recovery_review: false,
        recovery_attempted: true,
      });
      for (const name of ['support', 'oppose', 'arbiter']) {
        current.result.roles[name] = role(name);
        Object.assign(
          current.stages.find((s) => s.id === name),
          { status: 'completed' },
        );
      }
    }
    return r.fulfill({ json: current });
  });
  await page.goto(`/app?discussion=${current.job_id}`);
  // Before the evidence record exists, Results shows the screening scene.
  await expect(
    page.getByRole('heading', {
      name: 'Checking the discussion…',
      exact: true,
    }),
  ).toBeVisible();
  await expect(
    page.getByRole('region', { name: 'Discussion screening' }),
  ).toContainText('Identifying statements · Main post');
  current = paused;
  await page.reload();
  await expect(
    page.getByRole('region', { name: 'Optional recovery' }),
  ).toBeVisible();
  await expect(
    page.getByRole('button', { name: 'Compare the cases', exact: true }),
  ).toBeDisabled();
  await page
    .getByLabel('Hint for Post author (optional)')
    .fill('Use the monthly observations for the dates stated.');
  await page
    .getByRole('button', { name: 'Re-check once', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'Compare the cases', exact: true }),
  ).toBeVisible();
  expect(actions).toHaveLength(1);
  expect(actions[0].kind).toBe('recover');
  await expect(
    page.getByRole('region', { name: 'Optional recovery' }),
  ).toHaveCount(0);
  await page.reload();
  await expect(
    page.getByRole('heading', { name: 'Compare the cases', exact: true }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
