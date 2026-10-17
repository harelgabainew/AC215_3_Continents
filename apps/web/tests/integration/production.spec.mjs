import { expect, test } from '@playwright/test';

test('Nginx forwards analysis and rechecks to the real API and verifier', async ({
  page,
}) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto('/');
  await expect(
    page.getByText('Live analysis ready', { exact: true }),
  ).toBeVisible();
  const result = page.waitForResponse((response) =>
    response.url().endsWith('/api/v1/analyze'),
  );
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  const response = await result;
  expect(response.status()).toBe(200);
  const body = await response.json();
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
  await page.getByRole('button', { name: 'Save claim', exact: true }).click();
  await expect(page.locator('.claim-conclusion .verdict')).toHaveText(
    /Refuted/,
  );
  await page.getByRole('tab', { name: 'Evidence map', exact: true }).click();
  await expect(page.getByText('From source to conclusion')).toBeVisible();
  expect(errors).toEqual([]);
});
