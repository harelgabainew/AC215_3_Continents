import { test, expect } from '@playwright/test';
import { discussionJob } from '../discussion-fixtures.mjs';

test('a failed status poll shows a retryable error instead of an endless spinner', async ({
  page,
}) => {
  const analysis = discussionJob().result.sources[0].analysis;
  const session = {
    schema_version: 'claim-preparation-session-1',
    id: 'd'.repeat(32),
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
  };
  let requests = 0;
  await page.route('**/api/v1/preparations**', (r) => {
    if (r.request().url().endsWith('/capabilities'))
      return r.fulfill({
        json: { enabled: true, single_claim_recovery: true },
      });
    requests++;
    return requests === 1
      ? r.fulfill({ json: session })
      : r.fulfill({
          status: 503,
          json: {
            error: {
              code: 'UNAVAILABLE',
              message: 'Status temporarily unavailable.',
            },
          },
        });
  });
  await page.goto('/?preparation=' + session.id);
  await expect(
    page.getByRole('heading', {
      name: 'The analysis did not finish',
      exact: true,
    }),
  ).toBeVisible();
  await expect(
    page.getByRole('button', { name: 'Try again', exact: true }),
  ).toBeVisible();
});

test('Claim checks first, recovers once on evidence, and preserves results across refresh', async ({
  page,
}) => {
  const full = discussionJob().result.sources[0].analysis;
  const partial = structuredClone(full);
  const removed = partial.claim_results.pop();
  const execution = partial.executions.find(
    (e) => e.result_id === removed.claim.claim_id,
  );
  Object.assign(execution, {
    status: 'needs_clarification',
    result_id: null,
    reason: 'The measure needs clarification.',
  });
  let current = null;
  const actions = [];
  await page.route('**/api/v1/ready', (r) =>
    r.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/preparations**', async (r) => {
    const path = new URL(r.request().url()).pathname;
    if (path.endsWith('/capabilities'))
      return r.fulfill({
        json: {
          enabled: true,
          evidence_first: true,
          single_claim_recovery: true,
        },
      });
    if (r.request().method() === 'POST') {
      const body = r.request().postDataJSON();
      actions.push({ path, body });
      if (path.endsWith('/recover')) {
        current = {
          ...current,
          revision: 1,
          status: 'running',
          recovery_attempted: true,
        };
      } else {
        current = {
          schema_version: 'claim-preparation-session-1',
          id: 'c'.repeat(32),
          revision: 0,
          status: 'running',
          work: 'prepare',
          request: { ...body, context: [] },
          preparation: null,
          evidence: [],
          relationships: [],
          error: null,
          expires_at: '2026-12-10T00:00:00Z',
          usage: {},
          analysis: null,
          recovery_attempted: false,
        };
      }
    }
    return r.fulfill({ json: current });
  });
  await page.goto('/');
  await page.locator('#live-claim').fill(full.submitted_text);
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  await expect(page.locator('.live-pending .pending-progress')).toBeVisible();
  expect(actions[0].body.evidence_first).toBe(true);
  current = { ...current, status: 'partial_evidence', analysis: partial };
  await expect(
    page.getByRole('region', { name: 'Optional claim recovery' }),
  ).toBeVisible();
  await expect(
    page
      .locator('.argument-claims')
      .getByRole('button', { name: 'Refuted', exact: true }),
  ).toBeVisible();
  await page
    .getByLabel('Clarification for unresolved checks (optional)')
    .fill('Use the monthly series and the stated dates.');
  await page
    .getByRole('button', { name: 'Try unresolved checks once', exact: true })
    .click();
  await expect(
    page.getByRole('region', { name: 'Claim recovery progress' }),
  ).toBeVisible();
  await expect(
    page
      .locator('.argument-claims')
      .getByRole('button', { name: 'Refuted', exact: true }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole('region', { name: 'Claim recovery progress' }),
  ).toBeVisible();
  current = {
    ...current,
    status: 'completed',
    work: 'execute',
    analysis: full,
  };
  await expect(
    page.getByRole('region', { name: 'Claim recovery outcome' }),
  ).toBeVisible();
  await expect(
    page.getByRole('button', {
      name: 'Try unresolved checks once',
      exact: true,
    }),
  ).toHaveCount(0);
  await page.reload();
  await expect(
    page.getByRole('region', { name: 'Claim recovery outcome' }),
  ).toBeVisible();
  expect(actions).toHaveLength(2);
  expect(actions[1].body).toEqual({
    expected_revision: 0,
    context: 'Use the monthly series and the stated dates.',
  });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
