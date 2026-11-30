import { expect, test } from '@playwright/test';
import { writeFileSync } from 'node:fs';
import { isLiveAnalysis } from '../../api/contracts.ts';

test('opt-in real Jev, RAG, FRED and on-demand ERE fit through the browser proxy', async ({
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
  // The default argument; the CPI/UNRATE example currently hits a FRED gap.
  const text =
    'Personal consumption expenditures fell by more than 10 percent from March 2020 to April 2020; therefore, industrial production fell from March 2020 to April 2020.';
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
  const { request, response: fit } = assessment.ere_live;
  expect(request.analysis_id).toBe(body.analysis_id);
  expect([request.predictors, request.target]).toEqual([['PCE'], 'INDPRO']);
  expect(fit.result.equation.target.series_id).toBe('INDPRO');
  const context = page.getByRole('region', {
    name: `Statistical context for ${assessment.link_id}`,
  });
  await expect(context).toContainText(/(No pattern|Pattern) found/);
  expect(fit.result.explanatory[0].series_id).toBe('PCE');
  await expect(context).toContainText('does not establish causation');
  await expect(
    page.getByText('Relationship: Not assessed.', { exact: true }),
  ).toBeVisible();
  await context.getByText('Model details', { exact: true }).click();
  await expect(context).toContainText('Fitted on demand');
  await expect(context).toContainText(fit.result.data_vintage);
  await page.screenshot({
    path: testInfo.outputPath('live-ere-argument.png'),
    fullPage: true,
    animations: 'disabled',
  });
  await page
    .getByRole('button', { name: 'View evidence for C2', exact: true })
    .click();
  const evidence = page.getByRole('dialog').locator('.live-review');
  await expect(evidence).toContainText('Industrial Production');
  await expect(evidence).not.toContainText('Personal Consumption Expenditures');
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
