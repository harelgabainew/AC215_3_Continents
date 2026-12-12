import { test, expect } from '@playwright/test';
import {
  discussionJob,
  completedDiscussion,
  capabilities,
  caseCoverage,
} from '../discussion-fixtures.mjs';

test('withheld cases explain citation rejection and the dependent comparison', async ({
  page,
}) => {
  const job = completedDiscussion();
  job.status = 'partial';
  job.result.case_coverage = caseCoverage(job, {
    post: 'support',
    comment_1: 'oppose',
  });
  for (const [name, status, code] of [
    ['support', 'rejected', 'uncited_number_rejected'],
    ['arbiter', 'unavailable', 'case_unavailable'],
  ]) {
    job.result.roles[name] = {
      ...job.result.roles[name],
      status,
      error_code: code,
      headline: null,
      summary: [],
      conclusion: [],
      contributions: [],
    };
  }
  await page.route('**/api/v1/preparations/capabilities', (r) =>
    r.fulfill({ json: { enabled: false } }),
  );
  await page.route('**/api/v1/ready', (r) =>
    r.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/discussions**', (r) =>
    r.fulfill({
      json: r.request().url().endsWith('/capabilities')
        ? { ...capabilities, synthesis_enabled: true }
        : job,
    }),
  );
  await page.goto(`/app?discussion=${job.job_id}`);
  await page
    .getByRole('navigation', { name: 'Discussion workflow' })
    .getByRole('button', { name: 'Perspectives', exact: true })
    .click();
  await expect(page.locator('#discussion-role-support')).toContainText(
    'a number that could not be matched to its cited evidence',
  );
  await expect(page.locator('#discussion-role-arbiter')).toContainText(
    'The comparison needs both cases',
  );
  await expect(
    page.getByRole('region', { name: 'Established', exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText('The report could not be generated.', { exact: true }),
  ).toHaveCount(0);
});

test('Claim shows evidence first and loads its assessment inline across refreshes', async ({
  page,
}) => {
  const analysis = discussionJob().result.sources[0].analysis;
  let assessmentCalls = 0;
  let claimCalls = 0;
  let current = {
    schema_version: 'claim-preparation-session-1',
    id: 'e'.repeat(32),
    revision: 0,
    status: 'running',
    work: 'prepare',
    request: {
      source: { id: 'claim', text: analysis.submitted_text },
      context: [],
      reference_date: '2026-11-30',
      time_zone: 'UTC',
      evidence_first: true,
    },
    preparation: null,
    evidence: [],
    relationships: [],
    error: null,
    expires_at: '2026-12-10T00:00:00Z',
    usage: {},
    analysis: null,
    recovery_attempted: false,
    assessment_enabled: true,
    assessment: null,
  };
  await page.route('**/api/v1/ready', (r) =>
    r.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/preparations**', (r) => {
    if (r.request().url().endsWith('/capabilities'))
      return r.fulfill({
        json: { enabled: true, single_claim_recovery: true, assessment: true },
      });
    if (
      r.request().method() === 'POST' &&
      r.request().url().endsWith('/preparations')
    )
      claimCalls++;
    if (
      r.request().method() === 'POST' &&
      r.request().url().endsWith('/assessment')
    ) {
      expect(current.status).toBe('completed');
      expect(r.request().postDataJSON()).toEqual({ expected_revision: 0 });
      expect(r.request().headers()['idempotency-key']).toBeTruthy();
      assessmentCalls++;
      current = {
        ...current,
        status: 'running',
        work: 'assess',
        assessment: {
          version: 'claim-assessment-1',
          status: 'pending',
          evidence_fingerprint: 'f'.repeat(64),
          sentences: [],
        },
      };
    }
    return r.fulfill({ json: current });
  });
  await page.goto('/app');
  await page
    .getByRole('textbox', { name: 'Economic claim' })
    .fill(analysis.submitted_text);
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  await expect(page.locator('.live-pending .checkpoint')).toBeVisible();
  expect(assessmentCalls).toBe(0);
  current = { ...current, status: 'completed', analysis };
  const evidenceHeading = page.getByRole('heading', {
    name: 'What does the evidence say?',
  });
  const workflow = page.getByRole('navigation', { name: 'Analysis workflow' });
  const yourInput = workflow.getByRole('button', {
    name: 'Your input',
    exact: true,
  });
  const results = workflow.getByRole('button', {
    name: 'Results',
    exact: true,
  });
  const input = page.getByRole('textbox', { name: 'Economic claim' });
  const panel = page.getByRole('region', { name: 'Claim assessment' });
  const progress = panel.getByRole('progressbar', {
    name: 'Assessment progress',
  });
  const evidence = page.getByRole('region', { name: 'Claim review' });
  await expect(evidenceHeading).toBeVisible();
  await expect(evidence).toBeVisible();
  await expect(progress).toBeVisible();
  await expect(progress).not.toHaveAttribute('aria-valuenow', /./);
  await expect(workflow.getByRole('button')).toHaveCount(2);
  await expect.poll(() => assessmentCalls).toBe(1);
  await page.evaluate(() =>
    window.scrollTo({
      top: document.documentElement.scrollHeight,
      behavior: 'instant',
    }),
  );
  expect(await page.evaluate(() => window.scrollY)).toBeGreaterThan(0);
  for (const button of [yourInput, results]) {
    await expect(button).toBeInViewport({ ratio: 1 });
    expect((await button.locator('b').boundingBox()).width).toBeGreaterThan(24);
  }
  await yourInput.click();
  await expect(input).toHaveValue(analysis.submitted_text);
  await expect(
    page.getByRole('button', { name: 'Analyze claim', exact: true }),
  ).toBeDisabled();
  await results.click();
  await expect(progress).toBeVisible();

  await page.reload();
  await expect(evidence).toBeVisible();
  await expect(progress).toBeVisible();
  await evidence
    .getByRole('button', { name: /^View evidence for/ })
    .first()
    .click();
  const drawer = page.getByRole('dialog', { name: /^Evidence for/ });
  await expect(drawer).toBeVisible();
  current = {
    ...current,
    status: 'completed',
    assessment: {
      ...current.assessment,
      status: 'completed',
      version: 'claim-assessment-2',
      headline: {
        text: 'Facts checked; the connection remains open.',
        citation_ids: ['analysis'],
      },
      sentences: [
        {
          text: 'The argument has independently checked premises.',
          citation_ids: ['source'],
        },
        {
          text: 'The factual checks do not establish causality.',
          citation_ids: ['analysis'],
        },
      ],
      model: 'controlled',
      prompt_version: 'claim-assessment-1',
      error_code: null,
      input_tokens: 10,
      output_tokens: 20,
    },
  };
  await expect(
    page
      .locator('.claim-assessment')
      .getByText('The factual checks do not establish causality.'),
  ).toBeVisible();
  await expect(drawer).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(
    panel.getByRole('heading', {
      name: 'Facts checked; the connection remains open.',
    }),
  ).toBeVisible();
  await expect(evidenceHeading).toBeVisible();
  await expect(progress).toHaveCount(0);
  await panel
    .getByRole('button', { name: 'Original argument', exact: true })
    .click();
  await expect(
    page.getByRole('dialog', { name: 'Original argument' }),
  ).toContainText(analysis.submitted_text);
  await page.keyboard.press('Escape');
  await page.reload();
  await expect(
    panel.getByText('The factual checks do not establish causality.'),
  ).toBeVisible();
  await expect(evidenceHeading).toBeVisible();
  // Visiting the input is navigation, not deletion of the saved analysis.
  await yourInput.click();
  await expect(
    page.getByRole('heading', { name: 'Check the facts behind an argument' }),
  ).toBeVisible();
  await expect(input).toHaveValue(analysis.submitted_text);
  const draft = 'A revised economic claim for a future check.';
  await input.fill(draft);
  await results.click();
  await expect(page.locator('.argument-parent')).toContainText(
    analysis.submitted_text,
  );
  await expect(
    panel.getByRole('heading', {
      name: 'Facts checked; the connection remains open.',
    }),
  ).toBeVisible();
  await yourInput.click();
  await expect(input).toHaveValue(draft);
  await results.click();
  expect(claimCalls).toBe(1);
  expect(assessmentCalls).toBe(1);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth > innerWidth,
    ),
  ).toBe(false);
});

test('Compact cases flow from the post through both cases into the ruling', async ({
  page,
}) => {
  const job = completedDiscussion();
  job.result.case_coverage = caseCoverage(job, {
    post: 'support',
    comment_1: 'oppose',
  });
  for (const role of Object.values(job.result.roles)) {
    role.report_version = 'case-3';
    role.headline = {
      text: `${role.role} finding with recorded limits.`,
      citation_ids: role.summary[0].citation_ids,
    };
    role.summary = role.summary.slice(0, 1);
    role.conclusion = role.conclusion.slice(0, 1);
    role.contributions = [];
  }
  await page.route('**/api/v1/preparations/capabilities', (r) =>
    r.fulfill({ json: { enabled: false } }),
  );
  await page.route('**/api/v1/ready', (r) =>
    r.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/discussions**', (r) =>
    r.fulfill({
      json: r.request().url().endsWith('/capabilities')
        ? { ...capabilities, synthesis_enabled: true }
        : job,
    }),
  );
  await page.goto(`/app?discussion=${job.job_id}`);
  await page
    .getByRole('navigation', { name: 'Discussion workflow' })
    .getByRole('button', { name: 'Perspectives', exact: true })
    .click();
  // Read top to bottom: the post, both cases, then the arbiter's ruling.
  expect(
    await page
      .locator('.cf-flow section[aria-label]:not(.cf-col)')
      .evaluateAll((all) => all.map((el) => el.getAttribute('aria-label'))),
  ).toEqual([
    'Under debate',
    'Supporting case',
    'Opposing case',
    'Arbiter assessment',
  ]);
  await expect(
    page.getByText('Assessment of every contribution', { exact: true }),
  ).toHaveCount(0);
  // The ruling's columns come from the checks, not from the report text.
  const ruling = page.getByRole('region', { name: 'Arbiter assessment' });
  await expect(
    ruling.getByRole('region', { name: 'Established' }),
  ).toContainText('unemployment rose from March 2020 to March 2021');
  await expect(
    ruling.getByRole('region', { name: 'Still open' }),
  ).toContainText('The post’s “therefore”');
  await expect(ruling.getByRole('region', { name: 'Rejected' })).toContainText(
    'Inflation rose from January 2020 to January 2021',
  );
  await expect(
    page
      .getByRole('region', { name: 'Supporting case' })
      .getByLabel('How this case came out'),
  ).toHaveText(/1 of 2 facts hold.*The link is not tested.*1 refuted/);
  // A checked claim opens its evidence.
  await ruling
    .getByRole('region', { name: 'Rejected' })
    .getByRole('button', { name: /Inflation rose/ })
    .click();
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await page
    .getByRole('region', { name: 'Supporting case' })
    .getByText('Contributions to this case', { exact: true })
    .click();
  await expect(
    page.getByRole('region', { name: 'Supporting case' }),
  ).toContainText(job.result.sources[0].source.text);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth > innerWidth,
    ),
  ).toBe(false);
});
