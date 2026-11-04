import { test, expect } from '@playwright/test';
import { receipt, REFERENCE_CLAIM } from '../live-fixtures.mjs';

// Deterministic browser fixtures; these never enter the application bundle.
async function prepare(page, respond = (text) => receipt({}, text)) {
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/analyze', async (route) => {
    const body = route.request().postDataJSON();
    expect(body.input_type).toBe('single_claim');
    await route.fulfill({ json: respond(body.text) });
  });
  await page.goto('/');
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

test('visual baseline: input, claim review, evidence map, drawer and perspectives', async ({
  page,
}) => {
  await prepare(page);
  await page.getByRole('button', { name: 'Load example', exact: true }).click();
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
  await page.getByRole('button', { name: 'Compare the cases' }).click();
  await expect(page.getByText('Synthesis is not connected yet.')).toBeVisible();
  await expect(page).toHaveScreenshot('perspectives.png', { fullPage: true });
});

test('edit rechecks, preserves original text, and inclusion changes the shared pool', async ({
  page,
}) => {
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
    page.getByRole('button', { name: 'Compare the cases' }),
  ).toBeDisabled();
  await page.getByRole('button', { name: 'Save claim' }).click();
  await expect(page.locator('.claim-conclusion .verdict')).toHaveText(
    /Refuted/,
  );
  await page.getByText('Original comment', { exact: true }).click();
  await expect(page.locator('.claim-source')).toContainText(original);
  await page
    .getByRole('checkbox', { name: 'Include C1 in perspectives' })
    .uncheck();
  await page.getByRole('button', { name: 'Compare the cases' }).click();
  await expect(page.getByText('0 shared sources')).toBeVisible();
  await page.getByRole('button', { name: 'Swap sides' }).click();
  await expect(page.locator('.case-title').first()).toContainText(
    'Opposing case',
  );
  await page.getByRole('button', { name: /Back to claims/ }).click();
  await expect(page.locator('.claim-conclusion .verdict')).toHaveText(
    /Refuted/,
  );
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

test('discussion demo retains analysis, editing, graph and scripted perspectives', async ({
  page,
}) => {
  await prepare(page);
  await page.getByRole('tab', { name: 'Discussion · Demo' }).click();
  await page.getByRole('button', { name: 'Analyze discussion' }).click();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await expect(page).toHaveScreenshot('demo-review.png', { fullPage: true });
  await page.getByRole('button', { name: 'Edit C1', exact: true }).click();
  await page.locator('#edit-claim').fill('An unknown demo claim.');
  await page.getByRole('button', { name: 'Save claim' }).click();
  await expect(page.locator('#claim-C1')).toContainText(
    'Insufficient evidence',
  );
  await page.getByRole('tab', { name: 'Evidence map' }).click();
  await expect(page.getByText('From source to conclusion')).toBeVisible();
  await page.getByRole('button', { name: 'Compare the cases' }).click();
  await expect(
    page.getByText('Supporting case', { exact: true }),
  ).toBeVisible();
  await expect(page.getByText('Opposing case', { exact: true })).toBeVisible();
});

test('screenshots retain local preview and manual transcription demo', async ({
  page,
}) => {
  await prepare(page);
  await page.getByRole('tab', { name: 'Screenshot · Demo' }).click();
  await page.locator('#screenshot').setInputFiles({
    name: 'test.png',
    mimeType: 'image/png',
    buffer: Buffer.from(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aXm0AAAAASUVORK5CYII=',
      'base64',
    ),
  });
  await expect(page.locator('.screenshot-preview')).toBeVisible();
  await page
    .locator('textarea:visible')
    .fill('U.S. unemployment increased from 2023 to 2024.');
  await page.getByRole('button', { name: 'Analyze discussion' }).click();
  await expect(page.locator('.claim-conclusion')).toContainText('Supported');
});

test('new investigation stays in live mode and clears the previous result', async ({
  page,
}) => {
  await prepare(page);
  await analyze(page);
  await page.getByRole('button', { name: 'Compare the cases' }).click();
  await page
    .getByRole('button', { name: 'New discussion', exact: true })
    .click();
  await expect(
    page.getByRole('tab', { name: 'Single claim', exact: true }),
  ).toHaveAttribute('aria-selected', 'true');
  await expect(page.getByLabel('Economic claim', { exact: true })).toHaveValue(
    '',
  );
  await expect(
    page.getByRole('button', { name: 'Claims & evidence', exact: true }),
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
