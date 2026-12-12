import { expect, test } from '@playwright/test';
import {
  asPasted,
  asText,
  capabilities,
  discussionJob,
  discussionRequest,
} from '../discussion-fixtures.mjs';

const FUTURE = '2099-01-01T00:00:00Z';
const tab = (page, name) => page.getByRole('tab', { name, exact: true });

async function liveRoutes(page) {
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/discussions/capabilities', (route) =>
    route.fulfill({ json: capabilities }),
  );
}

test('a submitted claim appears in History and reopens from it', async ({
  page,
}) => {
  const id = 'c'.repeat(32);
  const claim = 'Real GDP fell from 2019 to 2020.';
  let session;
  let reads = 0;
  await page.route('**/api/v1/preparations/capabilities', (r) =>
    r.fulfill({ json: { enabled: true, single_claim_recovery: true } }),
  );
  await page.route('**/api/v1/preparations', (r) => {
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
      expires_at: FUTURE,
      usage: {},
      analysis: null,
      recovery_attempted: false,
    };
    return r.fulfill({ status: 202, json: session });
  });
  await page.route(`**/api/v1/preparations/${id}`, (r) => {
    reads++;
    return r.fulfill({ json: session });
  });
  await page.goto('/app');
  await page.getByLabel('Economic claim', { exact: true }).fill(claim);
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  await expect(page).toHaveURL(`/app?preparation=${id}`);

  // A fresh start: the claim is no longer in the address.
  await page.goto('/app');
  await tab(page, 'History').click();
  const rows = page.locator('.history-item');
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText('Claim');
  await expect(rows).toContainText(claim);
  await expect(rows).toContainText('Just now');
  const before = reads;
  await rows.click();
  await expect(page).toHaveURL(`/app?preparation=${id}`);
  await expect.poll(() => reads).toBeGreaterThan(before);
});

test('a submitted discussion appears in History and reopens from it', async ({
  page,
}) => {
  const job = asPasted(discussionJob({ expires_at: FUTURE }));
  await liveRoutes(page);
  await page.route('**/api/v1/discussions', (route) =>
    route.fulfill({ status: 202, json: job }),
  );
  await page.route(`**/api/v1/discussions/${job.job_id}`, (route) =>
    route.fulfill({ json: job }),
  );
  await page.goto('/app');
  await tab(page, 'Discussion').click();
  await page
    .getByLabel('Paste the post and comments')
    .fill(asText(discussionRequest()));
  await page.getByRole('button', { name: 'Analyze discussion' }).click();
  await expect(page).toHaveURL(`/app?discussion=${job.job_id}`);

  // A plain /app starts at the input step, on Claim.
  await page.goto('/app');
  await expect(tab(page, 'Claim')).toHaveAttribute('aria-selected', 'true');
  await tab(page, 'History').click();
  const row = page.locator('.history-item');
  await expect(row).toContainText('Discussion');
  await expect(row).toContainText('2 posts');
  await expect(row).toContainText(
    discussionRequest().main_post.text.slice(0, 30),
  );
  const restored = page.waitForRequest(
    (r) =>
      r.method() === 'GET' &&
      r.url().endsWith(`/api/v1/discussions/${job.job_id}`),
  );
  await row.click();
  await restored;
  await expect(page).toHaveURL(`/app?discussion=${job.job_id}`);
});

test('History keeps the current input draft and lists nothing at first', async ({
  page,
}) => {
  await liveRoutes(page);
  await page.goto('/app');
  await tab(page, 'Discussion').click();
  const paste = page.getByLabel('Paste the post and comments');
  await paste.fill('Alex: Draft that should survive.');
  await tab(page, 'History').click();
  await expect(
    page.getByText('No recent requests in this browser.'),
  ).toBeVisible();
  await expect(paste).toBeHidden();
  await tab(page, 'Discussion').click();
  await expect(paste).toHaveValue('Alex: Draft that should survive.');
});

test('expired and other-account entries are not shown', async ({ page }) => {
  await liveRoutes(page);
  await page.addInitScript((future) => {
    const entry = (id, preview, expiresAt) => ({
      kind: 'claim',
      id: id.repeat(32),
      preview,
      submittedAt: '2026-12-01T10:00:00Z',
      expiresAt,
    });
    localStorage.setItem(
      'antagonist:history:v1:/api/v1/:local',
      JSON.stringify([
        entry('1', 'Still available', future),
        entry('2', 'Already expired', '2020-01-01T00:00:00Z'),
      ]),
    );
    localStorage.setItem(
      'antagonist:history:v1:/api/v1/:someone-else',
      JSON.stringify([entry('3', 'Not mine', future)]),
    );
  }, FUTURE);
  await page.goto('/app');
  await tab(page, 'History').click();
  const rows = page.locator('.history-item');
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText('Still available');
  await page.getByRole('button', { name: 'Clear', exact: true }).click();
  await expect(
    page.getByText('No recent requests in this browser.'),
  ).toBeVisible();
});
