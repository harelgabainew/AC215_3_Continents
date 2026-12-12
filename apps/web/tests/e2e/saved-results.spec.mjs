import { expect, test } from '@playwright/test';
import {
  capabilities,
  completedDiscussion,
  discussionJob,
} from '../discussion-fixtures.mjs';

const legacyKey = 'antagonist:discussion:/api/v1/discussions';
const future = '2099-01-01T00:00:00Z';
const analysis = discussionJob().result.sources[0].analysis;

async function seedLegacy(page, id) {
  await page.route('**/api/v1/preparations/capabilities', (route) =>
    route.fulfill({
      json: { enabled: true, single_claim_recovery: true, assessment: true },
    }),
  );
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/discussions/capabilities', (route) =>
    route.fulfill({ json: capabilities }),
  );
  await page.goto('/');
  await page.evaluate(({ key, id }) => sessionStorage.setItem(key, id), {
    key: legacyKey,
    id,
  });
}

test('a legacy Discussion restores through authorization once and enters History without new work', async ({
  page,
}) => {
  const job = { ...completedDiscussion(), expires_at: future };
  const writes = [];
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(r.url());
  });
  await page.route(`**/api/v1/discussions/${job.job_id}`, (route) =>
    route.fulfill({ json: job }),
  );
  await seedLegacy(page, job.job_id);
  await page.goto('/app');
  await expect(page).toHaveURL(`/app?discussion=${job.job_id}`);
  await expect
    .poll(() => page.evaluate((key) => sessionStorage.getItem(key), legacyKey))
    .toBe(null);
  await page.reload();
  await expect(page).toHaveURL(`/app?discussion=${job.job_id}`);
  await page.goto('/app');
  await expect(
    page.getByRole('tab', { name: 'Claim', exact: true }),
  ).toHaveAttribute('aria-selected', 'true');
  await page.getByRole('tab', { name: 'History', exact: true }).click();
  await expect(page.locator('.history-item')).toHaveCount(1);
  await expect(page.locator('.history-item')).toContainText('Discussion');
  expect(writes).toEqual([]);
});

for (const status of [401, 403, 404, 410]) {
  test(`legacy Discussion handles ${status} without creating work or leaking a preview`, async ({
    page,
  }) => {
    const job = { ...completedDiscussion(), expires_at: future };
    let reads = 0;
    const writes = [];
    page.on('request', (r) => {
      if (r.method() === 'POST') writes.push(r.url());
    });
    await page.route(`**/api/v1/discussions/${job.job_id}`, (route) => {
      reads++;
      return route.fulfill({ status, json: {} });
    });
    await seedLegacy(page, job.job_id);
    await page.goto('/app');
    await expect(page.getByRole('alert').first()).toBeVisible();
    expect(reads).toBeGreaterThan(0);
    expect(
      await page.evaluate((key) => sessionStorage.getItem(key), legacyKey),
    ).toBe(status === 401 ? job.job_id : null);
    expect(
      await page.evaluate(() =>
        localStorage.getItem('antagonist:history:v1:/api/v1/:local'),
      ),
    ).toBe(null);
    if (status === 401) {
      await page.route(`**/api/v1/discussions/${job.job_id}`, (route) =>
        route.fulfill({ json: job }),
      );
      await page.reload();
      await expect(page).toHaveURL(`/app?discussion=${job.job_id}`);
      expect(
        await page.evaluate((key) => sessionStorage.getItem(key), legacyKey),
      ).toBe(null);
    }
    expect(writes).toEqual([]);
  });
}

for (const status of [
  'completed',
  'partial_evidence',
  'failed',
  'cancelled',
  'not_verifiable',
]) {
  test(`a saved ${status} Claim needs an explicit assessment request, including through an old root link`, async ({
    page,
  }) => {
    const id = 'c'.repeat(32);
    let current = {
      schema_version: 'claim-preparation-session-1',
      id,
      revision: 2,
      status,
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
      expires_at: future,
      usage: {},
      analysis,
      recovery_attempted: true,
      assessment_enabled: true,
      assessment: null,
    };
    const writes = [];
    await page.route('**/api/v1/preparations**', (route) => {
      const r = route.request();
      if (r.url().endsWith('/capabilities'))
        return route.fulfill({
          json: {
            enabled: true,
            single_claim_recovery: true,
            assessment: true,
          },
        });
      if (r.method() === 'POST') {
        writes.push(r.url());
        expect(r.url()).toContain(`/${id}/assessment`);
        expect(r.postDataJSON()).toEqual({ expected_revision: 2 });
        expect(r.headers()['idempotency-key']).toBeTruthy();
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
      return route.fulfill({ json: current });
    });
    await seedLegacy(page, 'a'.repeat(32));
    let discussionReads = 0;
    await page.route('**/api/v1/discussions/' + 'a'.repeat(32), (route) => {
      discussionReads++;
      return route.fulfill({ status: 404, json: {} });
    });
    await page.goto(`/?preparation=${id}`);
    await expect(page).toHaveURL(`/app?preparation=${id}`);
    const generate = page.getByRole('button', {
      name: 'Generate assessment',
      exact: true,
    });
    await expect(generate).toBeVisible();
    await expect(
      page.getByRole('progressbar', { name: 'Assessment progress' }),
    ).toHaveCount(0);
    expect(writes).toEqual([]);
    expect(discussionReads).toBe(0);
    await page.reload();
    await expect(generate).toBeVisible();
    expect(writes).toEqual([]);
    await generate.click();
    await expect(
      page.getByRole('progressbar', { name: 'Assessment progress' }),
    ).toBeVisible();
    expect(writes).toHaveLength(1);
    await page.reload();
    await expect(
      page.getByRole('progressbar', { name: 'Assessment progress' }),
    ).toBeVisible();
    expect(writes).toHaveLength(1);
  });
}
