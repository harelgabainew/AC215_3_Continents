import { test, expect } from '@playwright/test';
import { discussionJob } from '../discussion-fixtures.mjs';

for (const duringSubmission of [false, true]) {
  test(`Cancel calculations returns to Step 1 ${duringSubmission ? 'during' : 'after'} submission`, async ({
    page,
  }) => {
    const id = 'f'.repeat(32);
    const claim = 'Real GDP fell from 2019 to 2020.';
    const acceptSubmission = Promise.withResolvers();
    const confirmCancellation = Promise.withResolvers();
    const cancellations = [];
    let session;
    await page.route('**/api/v1/preparations/capabilities', (r) =>
      r.fulfill({ json: { enabled: true, single_claim_recovery: true } }),
    );
    await page.route('**/api/v1/preparations', async (r) => {
      session = {
        schema_version: 'claim-preparation-session-1',
        id,
        revision: 0,
        status: 'running',
        work: 'prepare',
        request: { ...r.request().postDataJSON(), context: [] },
        preparation: null,
        evidence: [],
        relationships: [],
        error: null,
        expires_at: '2026-12-10T00:00:00Z',
        usage: {},
        analysis: null,
        recovery_attempted: false,
      };
      if (duringSubmission) await acceptSubmission.promise;
      return r.fulfill({ status: 202, json: session });
    });
    await page.route(`**/api/v1/preparations/${id}`, (r) =>
      r.fulfill({ json: session }),
    );
    await page.route(`**/api/v1/preparations/${id}/cancel`, async (r) => {
      cancellations.push(r.request().postDataJSON());
      await confirmCancellation.promise;
      session = { ...session, status: 'cancelled' };
      return r.fulfill({ json: session });
    });
    await page.goto('/app');
    const input = page.getByLabel('Economic claim', { exact: true });
    await input.fill(claim);
    await page.getByText('Reference date for a historical claim').click();
    const referenceDate = page.getByLabel('Original claim date (optional)');
    await referenceDate.fill('2021-01-15');
    await page
      .getByRole('button', { name: 'Analyze claim', exact: true })
      .click();
    if (!duringSubmission)
      await expect(page).toHaveURL(`/app?preparation=${id}`);

    const screening = page.locator('.checkpoint');
    const cancel = page.getByRole('button', { name: 'Cancel calculations' });
    await expect(screening).toBeVisible();
    await expect(cancel).toBeInViewport();
    await expect(
      page.getByText('Returns to Step 1', { exact: true }),
    ).toHaveCount(0);
    const animationBox = await screening.boundingBox();
    const cancelBox = await cancel.boundingBox();
    expect(cancelBox.y).toBeGreaterThan(animationBox.y + animationBox.height);
    await cancel.click();
    await expect(
      page.getByRole('button', { name: 'Cancelling…' }),
    ).toBeDisabled();
    await expect(
      page.getByText('Waiting for cancellation confirmation'),
    ).toBeVisible();
    if (duringSubmission) {
      expect(cancellations).toHaveLength(0);
      acceptSubmission.resolve();
    }
    await expect.poll(() => cancellations).toEqual([{ expected_revision: 0 }]);
    const workflow = page.getByRole('navigation', {
      name: 'Analysis workflow',
    });
    const evidenceStep = workflow.getByRole('button', {
      name: 'Results',
    });
    // Stay on Step 2 until cancellation has been acknowledged.
    await expect(evidenceStep).toHaveAttribute('aria-current', 'step');
    confirmCancellation.resolve();
    await expect(
      workflow.getByRole('button', { name: 'Your input' }),
    ).toHaveAttribute('aria-current', 'step');
    await expect(evidenceStep).toBeDisabled();
    await expect(input).toHaveValue(claim);
    await expect(referenceDate).toHaveValue('2021-01-15');
    await expect(screening).toHaveCount(0);
    await expect(page).toHaveURL('/app');
  });
}

test('a saved Claim link restores quietly and removing its ID opens Step 1', async ({
  page,
}) => {
  const analysis = discussionJob().result.sources[0].analysis;
  const session = {
    schema_version: 'claim-preparation-session-1',
    id: 'b'.repeat(32),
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
  };
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.addInitScript(() => {
    window.screeningHandoffs = 0;
    const start = document.startViewTransition?.bind(document);
    if (start)
      document.startViewTransition = (update) => {
        if (document.querySelector('.checkpoint')) window.screeningHandoffs++;
        return start(update);
      };
  });
  const restore = Promise.withResolvers();
  await page.route('**/api/v1/preparations/capabilities', (r) =>
    r.fulfill({ json: { enabled: true, single_claim_recovery: true } }),
  );
  await page.route(`**/api/v1/preparations/${session.id}`, async (r) => {
    await restore.promise;
    await r.fulfill({ json: session });
  });
  await page.goto(`/app?preparation=${session.id}`);
  const screening = page.locator('.checkpoint');
  await expect(
    page.getByRole('heading', { name: 'Reopening your analysis…' }),
  ).toBeVisible();
  await expect(screening).toHaveCount(0);

  restore.resolve();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await expect(screening).toHaveCount(0);
  expect(await page.evaluate(() => window.screeningHandoffs)).toBe(0);

  // An earlier version left the last Claim ID in browser storage.
  await page.evaluate((id) => {
    sessionStorage.setItem('antagonist.claim-preparation.v1', id);
  }, session.id);
  await page.goto('/app');
  await expect(
    page.getByLabel('Economic claim', { exact: true }),
  ).toBeVisible();
  await expect(page).toHaveURL('/app');
  await expect(
    page.getByRole('button', { name: 'Your input' }),
  ).toHaveAttribute('aria-current', 'step');
});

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

for (const reloadDuringRecovery of [false, true]) {
  test(`Claim checks first, recovers once and preserves results (reload during recovery: ${reloadDuringRecovery})`, async ({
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
        } else if (path.endsWith('/assessment')) {
          current = {
            ...current,
            status: 'running',
            work: 'assess',
            assessment: {
              status: 'pending',
              evidence_fingerprint: 'e'.repeat(64),
            },
          };
        } else if (path.endsWith('/cancel')) {
          current = {
            ...current,
            status: 'completed',
            assessment: {
              ...current.assessment,
              status: 'unavailable',
              error_code: 'ASSESSMENT_CANCELLED',
            },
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
            assessment_enabled: true,
          };
        }
      }
      return r.fulfill({ json: current });
    });
    await page.goto('/app');
    await page.locator('#live-claim').fill(full.submitted_text);
    await page
      .getByRole('button', { name: 'Analyze claim', exact: true })
      .click();
    await expect(page.locator('.live-pending .checkpoint')).toBeVisible();
    expect(actions[0].body.evidence_first).toBe(true);
    current = { ...current, status: 'partial_evidence', analysis: partial };
    await expect(
      page.getByRole('region', { name: 'Optional claim recovery' }),
    ).toBeVisible();
    const assessment = page.getByRole('region', { name: 'Claim assessment' });
    await expect(assessment).toContainText(
      'The assessment follows the review of the unresolved checks.',
    );
    await expect(assessment.getByRole('progressbar')).toHaveCount(0);
    await expect(
      page
        .locator('.argument-claims')
        .getByRole('button', { name: 'Refuted', exact: true }),
    ).toBeVisible();
    await page
      .getByLabel('Hint for the unresolved checks (optional)')
      .fill('Use the monthly series and the stated dates.');
    await page
      .getByRole('button', { name: 'Re-check once', exact: true })
      .click();
    await expect(
      page.getByRole('region', { name: 'Claim recovery progress' }),
    ).toBeVisible();
    await expect(
      page
        .locator('.argument-claims')
        .getByRole('button', { name: 'Refuted', exact: true }),
    ).toBeVisible();
    if (reloadDuringRecovery) await page.reload();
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
    if (reloadDuringRecovery) {
      // Reopening resumes existing recovery, but never starts new model work.
      expect(actions).toHaveLength(2);
      await assessment
        .getByRole('button', { name: 'Generate assessment' })
        .click();
    }
    await expect(assessment.getByRole('progressbar')).toBeVisible();
    await assessment.getByRole('button', { name: 'Cancel assessment' }).click();
    await expect(assessment).toContainText('Assessment cancelled.');
    await expect(
      page.getByRole('button', {
        name: 'Re-check once',
        exact: true,
      }),
    ).toHaveCount(0);
    await page.reload();
    await expect(
      page.getByRole('region', { name: 'Claim recovery outcome' }),
    ).toBeVisible();
    await expect(assessment).toContainText('Assessment cancelled.');
    expect(actions).toHaveLength(4);
    expect(actions[1].body).toEqual({
      expected_revision: 0,
      context: 'Use the monthly series and the stated dates.',
    });
    expect(actions[2].path).toMatch(/\/assessment$/);
    expect(actions[2].body).toEqual({ expected_revision: 1 });
    expect(actions[3].path).toMatch(/\/cancel$/);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
  });
}
