import { expect, test } from '@playwright/test';
import { writeFileSync } from 'node:fs';

test('opt-in real Jev, RAG and FRED argument through the browser proxy', async ({
  page,
}, testInfo) => {
  test.setTimeout(540_000);
  test.skip(
    process.env.LIVE_ARGUMENT_SMOKE !== '1',
    'Explicit credentialed smoke only',
  );
  await page.goto('/app');
  await expect(
    page.getByText('Live analysis ready', { exact: true }),
  ).toBeVisible({ timeout: 180_000 });
  await page
    .locator('#live-claim')
    .fill(
      'Inflation rose from January 2020 to January 2021; therefore, unemployment rose from March 2020 to March 2021.',
    );
  const pending = page.waitForResponse(
    (r) => r.url().endsWith('/api/v1/analyze'),
    { timeout: 330_000 },
  );
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  const response = await pending;
  expect(response.status()).toBe(200);
  const body = await response.json();
  expect(body.claim_results.map((r) => r.grounding.implementation)).toEqual([
    'jev',
    'jev',
  ]);
  expect(body.claim_results.map((r) => r.verdict)).toEqual([
    'REFUTED',
    'SUPPORTED',
  ]);
  expect(body.relationships[0].gate).toBe('failed');
  expect(body.relationships[0].assessment_status).toBe('not_assessed');
  await expect(page.locator('#argument-C2')).toBeVisible();
  await page.screenshot({
    path: testInfo.outputPath('live-argument.png'),
    fullPage: true,
    animations: 'disabled',
  });
  await page
    .getByRole('button', { name: 'View evidence for C2', exact: true })
    .click();
  await expect(page.getByRole('dialog').locator('.live-review')).toContainText(
    'Unemployment Rate',
  );
  writeFileSync(
    testInfo.outputPath('live-response.json'),
    JSON.stringify(body, null, 2),
  );
});
