import { test, expect } from '@playwright/test';
import { receipt, REFERENCE_CLAIM } from '../live-fixtures.mjs';
import { LIVE_EXAMPLE } from '../../api/client.ts';

// Deterministic browser fixtures; these never enter the application bundle.
async function prepare(page, respond = (text) => receipt({}, text)) {
  await page.route('**/api/v1/preparations/capabilities', (route) =>
    route.fulfill({ json: { enabled: false } }),
  );
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/analyze', async (route) => {
    const body = route.request().postDataJSON();
    expect(body.input_type).toBe('single_claim');
    await route.fulfill({ json: respond(body.text) });
  });
  await page.goto('/app');
  await expect(
    page.getByText('Live analysis ready', { exact: true }),
  ).toBeVisible();
  await page.locator('#live-claim').fill(REFERENCE_CLAIM);
}

async function analyze(page) {
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
}

test('a pending readiness check survives mode and step changes', async ({
  page,
}) => {
  const release = Promise.withResolvers();
  const pageErrors = [];
  let readinessCalls = 0;
  page.on('pageerror', (error) => pageErrors.push(error.message));
  await page.route('**/api/v1/preparations/capabilities', (route) =>
    route.fulfill({ json: { enabled: false } }),
  );
  await page.route('**/api/v1/discussions/capabilities', (route) =>
    route.fulfill({ json: { enabled: false } }),
  );
  await page.route('**/api/v1/ready', async (route) => {
    readinessCalls++;
    await release.promise;
    await route.fulfill({ json: { ready: true, mode: 'live' } });
  });
  await page.route('**/api/v1/analyze', (route) =>
    route.fulfill({ json: receipt({}, REFERENCE_CLAIM) }),
  );
  const started = page.waitForRequest('**/api/v1/ready');
  try {
    await page.goto('/app');
    const readiness = await started;
    await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
    await page.getByRole('tab', { name: 'Claim', exact: true }).click();
    await page
      .getByRole('textbox', { name: 'Economic claim' })
      .fill(REFERENCE_CLAIM);
    await analyze(page);
    release.resolve();
    expect((await readiness.response())?.ok()).toBe(true);
    expect(readinessCalls).toBe(1);
    expect(pageErrors).toEqual([]);
  } finally {
    release.resolve();
  }
});

test('Claim example restores editable input without submitting and preserves the reference date', async ({
  page,
}) => {
  const submitted = [];
  let readinessCalls = 0;
  page.on('request', (request) => {
    if (request.url().endsWith('/api/v1/ready')) readinessCalls++;
  });
  await prepare(page);
  await expect(page.getByText(/\/ 8,000 characters/)).toHaveCount(0);
  await expect(
    page.getByRole('textbox', { name: 'Economic claim' }),
  ).toHaveAttribute('maxlength', '8000');
  await page.route('**/api/v1/analyze', (route) => {
    const body = route.request().postDataJSON();
    submitted.push(body);
    return route.fulfill({ json: receipt({}, body.text) });
  });
  await page
    .getByText('Reference date for a historical claim', { exact: true })
    .click();
  await page.getByLabel('Original claim date (optional)').fill('2024-07-15');
  const readyBefore = readinessCalls;
  for (const priorText of ['', 'My previous wording']) {
    await page.locator('#live-claim').fill(priorText);
    await page
      .getByRole('button', { name: 'Load example', exact: true })
      .click();
    await expect(page.locator('#live-claim')).toHaveValue(LIVE_EXAMPLE);
    await expect(page.locator('#live-claim')).toBeFocused();
  }
  expect(submitted).toEqual([]);
  expect(readinessCalls).toBe(readyBefore);
  await expect(page.getByLabel('Original claim date (optional)')).toHaveValue(
    '2024-07-15',
  );
  await page.locator('#live-claim').fill(REFERENCE_CLAIM);
  await analyze(page);
  expect(submitted).toHaveLength(1);
  expect(submitted[0].text).toBe(REFERENCE_CLAIM);
  expect(submitted[0].reference_date).toBe('2024-07-15');
});

test('historical reference survives rechecking and resolved dates are inspectable', async ({
  page,
}) => {
  const sent = [];
  await prepare(page);
  await page.route('**/api/v1/analyze', async (route) => {
    const body = route.request().postDataJSON();
    sent.push(body);
    const response = receipt({}, body.text);
    response.time_context = {
      analyzed_at: '2026-10-17T12:00:00Z',
      reference_date: body.reference_date,
      time_zone: body.time_zone,
      reference_source: 'user_supplied',
      week_starts_on: 'Monday',
      observation_policy: 'exact_periods',
    };
    response.claim_results[0].claim.resolved_periods = [
      {
        expression: 'last month',
        start: '2024-06-01',
        end: '2024-06-30',
        granularity: 'month',
      },
    ];
    await route.fulfill({ json: response });
  });
  await page
    .getByText('Reference date for a historical claim', { exact: true })
    .click();
  await page.getByLabel('Original claim date (optional)').fill('2024-07-15');
  await page
    .getByLabel('Economic claim', { exact: true })
    .fill('UNRATE rose from May 2024 to last month.');
  await analyze(page);
  expect(sent[0].reference_date).toBe('2024-07-15');
  expect(sent[0].time_zone).toBe('UTC');
  await page.getByRole('button', { name: /Inspect Unemployment rate/ }).click();
  await page
    .getByText('How the claim was interpreted', { exact: true })
    .click();
  await expect(
    page.getByText('last month: 2024-06-01 to 2024-06-30 (month)', {
      exact: true,
    }),
  ).toBeVisible();
  await page.keyboard.press('Escape');
  await page.getByRole('button', { name: 'Edit C1', exact: true }).click();
  await page
    .locator('#live-edit-claim')
    .fill('UNRATE fell from May 2024 to last month.');
  await page.getByRole('button', { name: 'Save claim', exact: true }).click();
  await expect(page.locator('#live-edit-claim')).toBeHidden();
  expect(sent[1].reference_date).toBe('2024-07-15');
  expect(sent[1].time_zone).toBe('UTC');
});

test('visual baseline: input, claim review, evidence map and drawer', async ({
  page,
}) => {
  await prepare(page);
  await expect(
    page.getByText('How Antagonist works', { exact: true }),
  ).toHaveCount(0);
  await expect(page).toHaveScreenshot('input.png', { fullPage: true });
  await page.locator('#live-claim').fill(REFERENCE_CLAIM);
  await analyze(page);
  await expect(page).toHaveScreenshot('claim-review.png', { fullPage: true });
  await page.getByRole('tab', { name: 'Evidence map' }).click();
  await expect(page.getByText('From source to conclusion')).toBeVisible();
  await expect(page).toHaveScreenshot('evidence-map.png', { fullPage: true });
  await page.getByRole('tab', { name: 'Claim review' }).click();
  await page.getByRole('button', { name: /Inspect Unemployment rate/ }).click();
  await expect(page.getByRole('dialog')).toBeVisible();
  await expect(page).toHaveScreenshot('evidence-drawer.png');
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toBeHidden();
  await expect(
    page.getByRole('button', { name: /Inspect Unemployment rate/ }),
  ).toBeFocused();
  await expect(
    page.getByRole('button', { name: 'Compare the cases' }),
  ).toHaveCount(0);
});

test('edit rechecks and preserves the original text', async ({ page }) => {
  await prepare(page, (text) =>
    receipt(
      { verdict: text.includes('decreased') ? 'REFUTED' : 'SUPPORTED' },
      text,
    ),
  );
  const original = await page
    .getByLabel('Economic claim', { exact: true })
    .inputValue();
  await analyze(page);
  await page.getByRole('button', { name: 'Edit C1', exact: true }).click();
  await expect(page.locator('#live-edit-claim')).toBeFocused();
  await page
    .locator('#live-edit-claim')
    .fill(original.replace('increased', 'decreased'));
  await expect(
    page.getByRole('button', { name: 'New claim', exact: true }),
  ).toBeDisabled();
  await page.getByRole('button', { name: 'Save claim' }).click();
  await expect(page.locator('.claim-conclusion .verdict')).toHaveText(
    /Refuted/,
  );
  await page.getByText('Original comment', { exact: true }).click();
  await expect(page.locator('.claim-source')).toContainText(original);
});

test('failed edit and cancellation preserve the last verified result', async ({
  page,
}) => {
  await prepare(page);
  await analyze(page);
  const original = await page.locator('#live-review-title').innerText();
  await page.route('**/api/v1/analyze', (route) =>
    route.fulfill({ status: 503, json: {} }),
  );
  await page.getByRole('button', { name: 'Edit C1', exact: true }).click();
  await page.locator('#live-edit-claim').fill('A different unverified claim.');
  await page.getByRole('button', { name: 'Save claim' }).click();
  await expect(page.getByRole('alert')).toContainText('has not been verified');
  await page.getByRole('button', { name: 'Cancel', exact: true }).click();
  await expect(page.locator('#live-review-title')).toHaveText(original);
  await expect(page.locator('.claim-conclusion .verdict')).toHaveText(
    /Supported/,
  );
  let release;
  const pending = new Promise((resolve) => {
    release = resolve;
  });
  await page.route('**/api/v1/analyze', async (route) => {
    await pending;
    await route
      .fulfill({ json: receipt({}, route.request().postDataJSON().text) })
      .catch(() => {});
  });
  await page.getByRole('button', { name: 'Edit C1', exact: true }).click();
  await page.locator('#live-edit-claim').fill('Another unverified claim.');
  const sent = page.waitForRequest('**/api/v1/analyze');
  await page.getByRole('button', { name: 'Save claim' }).click();
  await sent;
  await page
    .getByRole('button', { name: 'Cancel request', exact: true })
    .click();
  release();
  await expect(page.locator('#live-review-title')).toHaveText(original);
});

test('new investigation stays in live mode and clears the previous result', async ({
  page,
}) => {
  await prepare(page);
  await analyze(page);
  await page.getByRole('button', { name: 'New claim', exact: true }).click();
  await expect(
    page.getByRole('tab', { name: 'Claim', exact: true }),
  ).toHaveAttribute('aria-selected', 'true');
  await expect(page.getByLabel('Economic claim', { exact: true })).toHaveValue(
    '',
  );
  await expect(
    page.getByRole('button', { name: 'Results', exact: true }),
  ).toBeDisabled();
});

test('unresolved claims have no invented evidence and work with review filters', async ({
  page,
}) => {
  await prepare(page, (text) =>
    receipt(
      {
        eligibility: 'ambiguous',
        verdict: null,
        observations: [],
        calculation: null,
        explanation: 'Specify the measure and dates.',
      },
      text,
    ),
  );
  await analyze(page);
  await expect(page.locator('.claim-conclusion .verdict')).toContainText(
    'Needs clarification',
  );
  await page
    .getByRole('button', { name: 'With evidence', exact: true })
    .click();
  await expect(page.locator('#live-review-title')).toBeHidden();
  await page.getByRole('button', { name: 'Unresolved', exact: true }).click();
  await expect(page.locator('#live-review-title')).toBeVisible();
  await page.getByRole('tab', { name: 'Evidence map' }).click();
  await expect(
    page.getByRole('button', { name: 'No factual evidence · inspect reasons' }),
  ).toBeVisible();
});
