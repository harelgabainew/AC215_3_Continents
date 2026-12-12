import { expect, test } from '@playwright/test';

test('Nginx forwards analysis and rechecks to the real API and verifier', async ({
  page,
}) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto('/app');
  await expect(
    page.getByText('Live analysis ready', { exact: true }),
  ).toBeVisible();
  await page
    .locator('#live-claim')
    .fill('UNRATE increased from May 2024 to last month.');
  await page
    .getByText('Reference date for a historical claim', { exact: true })
    .click();
  await page.locator('#live-reference-date').fill('2024-07-15');
  const result = page.waitForResponse((response) =>
    response.url().endsWith('/api/v1/analyze'),
  );
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  const response = await result;
  expect(response.status()).toBe(200);
  const body = await response.json();
  expect(body.schema_version).toBe('0.10.0');
  expect(body.time_context.reference_date).toBe('2024-07-15');
  expect(body.time_context.reference_source).toBe('user_supplied');
  expect(body.claim_results[0].claim.period_b).toBe('2024-06-01');
  expect(body.claim_results[0].claim.resolved_periods[1].end).toBe(
    '2024-06-30',
  );
  expect(body.execution_mode).toBe('live');
  expect(body.claim_results[0].verdict).toBe('SUPPORTED');
  expect(body.claim_results[0].calculation.result).toBe('0.2');
  expect(body.claim_results[0].observations[0].provider).toBe('Test fixture');
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await expect(page.locator('.claim-conclusion .verdict')).toHaveText(
    /Supported/,
  );
  await page.getByRole('button', { name: 'Edit C1', exact: true }).click();
  await page
    .locator('#live-edit-claim')
    .fill(body.submitted_text.replace('increased', 'decreased'));
  const recheck = page.waitForResponse((response) =>
    response.url().endsWith('/api/v1/analyze'),
  );
  await page.getByRole('button', { name: 'Save claim', exact: true }).click();
  expect((await (await recheck).json()).time_context.reference_date).toBe(
    '2024-07-15',
  );
  await expect(page.locator('.claim-conclusion .verdict')).toHaveText(
    /Refuted/,
  );
  await page.getByRole('tab', { name: 'Evidence map', exact: true }).click();
  await expect(page.getByText('From source to conclusion')).toBeVisible();
  expect(errors).toEqual([]);
});
