import { expect, test } from '@playwright/test';
import { writeFileSync } from 'node:fs';
import { isLiveAnalysis } from '../../api/contracts.ts';

test('opt-in real Jev, RAG, FRED and ERE diagnostic through the browser proxy', async ({
  page,
}, testInfo) => {
  test.setTimeout(540_000);
  test.skip(
    process.env.LIVE_ERE_SMOKE !== '1',
    'Explicit credentialed ERE smoke only',
  );
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto('/');
  await expect(
    page.getByText('Live analysis ready', { exact: true }),
  ).toBeVisible({ timeout: 180_000 });
  const text =
    'CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.';
  await page.locator('#live-claim').fill(text);
  const pending = page.waitForResponse(
    (response) => response.url().endsWith('/api/v1/analyze'),
    { timeout: 330_000 },
  );
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  const response = await pending;
  expect(response.status()).toBe(200);
  const body = await response.json();
  expect(isLiveAnalysis(body)).toBe(true);
  expect(body.submitted_text).toBe(text);
  expect(
    body.claim_results.map((result) => result.grounding.implementation),
  ).toEqual(['jev', 'jev']);
  expect(body.claim_results.map((result) => result.verdict)).toEqual([
    'SUPPORTED',
    'SUPPORTED',
  ]);
  const assessment = body.relationships[0];
  expect(assessment.gate).toBe('passed');
  expect(assessment.assessment_status).toBe('not_assessed');
  expect(assessment.ere_status).toBe('completed');
  expect(assessment.ere_response.analysis_id).toBe(body.analysis_id);
  expect(assessment.ere_response.result.evaluation_mode).toBe('in_sample');
  expect(assessment.ere_response.result.context_only).toBe(true);
  expect(assessment.ere_response.result.causal_status).toBe('not_established');
  const context = page.getByRole('region', {
    name: `Statistical context for ${assessment.link_id}`,
  });
  await expect(context).toContainText('Predictor not retained in this model.');
  await expect(context).toContainText('Causation is not established');
  await expect(
    page.getByText('Relationship: Not assessed.', { exact: true }),
  ).toBeVisible();
  await context
    .getByText('Inspect statistical evidence and limitations', { exact: true })
    .click();
  await expect(context).toContainText(
    'CPIAUCSL — percentage change from the previous month',
  );
  await expect(context).toContainText('UNRATE — observed level');
  await expect(context).toContainText(
    assessment.ere_response.result.snapshot_id,
  );
  await page.screenshot({
    path: testInfo.outputPath('live-ere-argument.png'),
    fullPage: true,
    animations: 'disabled',
  });
  await page
    .getByRole('button', { name: 'View evidence for C2', exact: true })
    .click();
  const evidence = page.getByRole('dialog').locator('.live-review');
  await expect(evidence).toContainText('Unemployment Rate');
  await expect(evidence).not.toContainText('Consumer Price Index');
  await page.screenshot({
    path: testInfo.outputPath('live-ere-c2.png'),
    fullPage: true,
    animations: 'disabled',
  });
  expect(errors).toEqual([]);
  writeFileSync(
    testInfo.outputPath('live-response.json'),
    JSON.stringify(body, null, 2),
  );
});
