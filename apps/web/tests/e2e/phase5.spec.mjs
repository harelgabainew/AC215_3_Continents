import { test, expect } from '@playwright/test';
import {
  discussionJob,
  completedDiscussion,
  capabilities,
} from '../discussion-fixtures.mjs';

test('Claim assessment is explicit, keeps evidence, and restores without another call', async ({
  page,
}) => {
  const analysis = discussionJob().result.sources[0].analysis;
  let assessmentCalls = 0;
  let current = {
    schema_version: 'claim-preparation-session-1',
    id: 'e'.repeat(32),
    revision: 0,
    status: 'completed',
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
    analysis,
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
    if (r.request().method() === 'POST') {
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
  await page.goto('/?preparation=' + current.id);
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  expect(assessmentCalls).toBe(0);
  // The forward action belongs at the bottom, as in the approved evidence flow.
  await page
    .getByRole('button', { name: 'View assessment', exact: true })
    .click();
  await expect(
    page.getByText('Preparing a short assessment from your existing evidence…'),
  ).toBeVisible();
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
    page.getByText('The factual checks do not establish causality.'),
  ).toBeVisible();
  await expect(
    page.getByRole('heading', {
      name: 'Facts checked; the connection remains open.',
    }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByText('The factual checks do not establish causality.'),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'Back to Claims & evidence', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  // Visiting the input is navigation, not deletion of the saved analysis.
  await page
    .getByRole('navigation', { name: 'Analysis workflow' })
    .getByRole('button', { name: 'Your input', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'Check the facts behind an argument' }),
  ).toBeVisible();
  await expect(
    page.getByRole('textbox', { name: 'Economic claim' }),
  ).toHaveValue(analysis.submitted_text);
  await page
    .getByRole('button', { name: '2 Claims & evidence', exact: true })
    .click();
  await expect(page.locator('.argument-parent')).toContainText(
    analysis.submitted_text,
  );
  expect(assessmentCalls).toBe(1);
  await page.getByRole('button', { name: '3 Assessment', exact: true }).click();
  expect(assessmentCalls).toBe(1);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth > innerWidth,
    ),
  ).toBe(false);
});

test('Compact cases keep arbiter first, computed coverage and original sources', async ({
  page,
}) => {
  const job = completedDiscussion();
  job.result.case_coverage = {
    version: 'case-coverage-1',
    evidence_revision: job.result.evidence_revision,
    main_source_id: job.request.main_post.id,
    target_origin: 'main_post',
    memberships: job.result.sources.map((s, i) => ({
      source_id: s.source.id,
      is_main_post: i === 0,
      stance: i === 0 ? 'supports' : 'refutes',
      sides: [i === 0 ? 'support' : 'oppose'],
      support_mention_ids: [],
      oppose_mention_ids: [],
      reason: 'Expressed position; factual status remains separate.',
    })),
    metrics: [],
  };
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
  await page.addInitScript(
    (id) =>
      sessionStorage.setItem('antagonist:discussion:/api/v1/discussions', id),
    job.job_id,
  );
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
  await page.goto('/');
  await page
    .getByRole('navigation', { name: 'Discussion workflow' })
    .getByRole('button', { name: 'Perspectives', exact: true })
    .click();
  await expect(page.locator('.discussion-role').first()).toHaveAttribute(
    'aria-label',
    'Arbiter assessment',
  );
  await expect(
    page.getByText('Assessment of every contribution', { exact: true }),
  ).toHaveCount(0);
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
