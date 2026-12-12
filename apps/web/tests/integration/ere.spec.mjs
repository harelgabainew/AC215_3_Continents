import { expect, test } from '@playwright/test';

test('versioned model context crosses Nginx, API and ERE without changing facts', async ({
  page,
}) => {
  await page.goto('/app');
  await expect(
    page.getByText('Live analysis ready', { exact: true }),
  ).toBeVisible();
  await page
    .locator('#live-claim')
    .fill(
      'RSAFS rose by more than 0.1% from May 2024 to June 2024, therefore INDPRO rose from May 2024 to June 2024.',
    );
  const pending = page.waitForResponse((response) =>
    response.url().endsWith('/api/v1/analyze'),
  );
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  const response = await pending;
  expect(response.status()).toBe(200);
  const body = await response.json();
  expect(body.claim_results.map((result) => result.verdict)).toEqual([
    'SUPPORTED',
    'SUPPORTED',
  ]);
  const relation = body.relationships[0];
  expect(relation.ere_status).toBe('completed');
  expect(relation.ere_model.response.schema_version).toBe('ere-service-3.0');
  expect(relation.ere_model.response.result.evaluation_mode).toBe('in_sample');
  expect(relation.ere_model.request).toMatchObject({
    target: 'INDPRO',
    predictors: ['RSAFS'],
    premise_statement_ids: ['C1'],
  });
  expect(relation.assessment_status).toBe('not_assessed');
  const context = page.getByRole('region', {
    name: 'Statistical context for L1',
  });
  await expect(context).toContainText('RSAFS');
  await context.getByText('Model details', { exact: true }).click();
  await expect(context).toContainText(
    'In sample; uncertainty and held-out forecasting not evaluated',
  );
});

test('passed facts attach HTTP ERE context without changing either verdict', async ({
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
    .fill(
      'CPIAUCSL rose by more than 0.1% from May 2024 to June 2024, therefore UNRATE rose from May 2024 to June 2024.',
    );
  const pending = page.waitForResponse((response) =>
    response.url().endsWith('/api/v1/analyze'),
  );
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  const response = await pending;
  expect(response.status()).toBe(200);
  const body = await response.json();
  expect(body.schema_version).toBe('0.10.0');
  expect(body.claim_results.map((result) => result.verdict)).toEqual([
    'SUPPORTED',
    'SUPPORTED',
  ]);
  const relationship = body.relationships[0];
  expect(relationship.gate).toBe('passed');
  expect(relationship.assessment_status).toBe('not_assessed');
  expect(relationship.ere_status).toBe('completed');
  expect(relationship.ere_response.result.context_only).toBe(true);
  expect(relationship.ere_response.result.causal_status).toBe(
    'not_established',
  );
  const context = page.getByRole('region', {
    name: 'Statistical context for L1',
  });
  await expect(
    context
      .getByRole('list', { name: 'Claim inputs' })
      .getByText('Did not help explain', { exact: true }),
  ).toBeVisible();
  await context.getByText('Model details', { exact: true }).click();
  await expect(
    context.getByText('Predictor not retained in this model.', { exact: true }),
  ).toBeVisible();
  await expect(
    context.getByText(
      'Synthetic test-only in-sample report; no causal conclusion.',
      { exact: true },
    ),
  ).toBeVisible();
  await expect(
    context.getByText('CPIAUCSL — percentage change from the previous month', {
      exact: true,
    }),
  ).toBeVisible();
  await expect(
    context.getByText('UNRATE — observed level', { exact: true }),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'View evidence for C2', exact: true })
    .click();
  await expect(
    page.getByRole('dialog').locator('.claim-conclusion .verdict'),
  ).toHaveText(/Supported/);
  expect(errors).toEqual([]);
});

for (const predictor of ['RSAFS', 'PCE']) {
  test(`on-demand ERE keeps facts separate from ${predictor === 'RSAFS' ? 'the fitted history' : 'a provider failure'}`, async ({
    page,
  }) => {
    await page.goto('/app');
    await expect(
      page.getByText('Live analysis ready', { exact: true }),
    ).toBeVisible();
    await page
      .locator('#live-claim')
      .fill(
        `${predictor} rose by more than 0.1% from May 2024 to June 2024, therefore UNRATE rose from May 2024 to June 2024.`,
      );
    const pending = page.waitForResponse((response) =>
      response.url().endsWith('/api/v1/analyze'),
    );
    await page
      .getByRole('button', { name: 'Analyze claim', exact: true })
      .click();
    const response = await pending;
    expect(response.status()).toBe(200);
    const body = await response.json();
    expect(body.claim_results.map((result) => result.verdict)).toEqual([
      'SUPPORTED',
      'SUPPORTED',
    ]);
    const relationship = body.relationships[0];
    expect(relationship.assessment_status).toBe('not_assessed');
    expect(relationship.ere_live.request).toMatchObject({
      predictor,
      target: 'UNRATE',
    });
    const context = page.getByRole('region', {
      name: 'Statistical context for L1',
    });
    if (predictor === 'RSAFS') {
      expect(relationship.ere_status).toBe('completed');
      await expect(
        context
          .getByRole('list', { name: 'Claim inputs' })
          .getByText('direction unavailable', { exact: true }),
      ).toBeVisible();
      await context.getByText('Model details', { exact: true }).click();
      await expect(
        context.getByText('Predictor retained in this model.'),
      ).toBeVisible();
      await expect(
        context.getByText(/2000-07-01 to 2009-12-01.*114 monthly observations/),
      ).toBeVisible();
    } else {
      expect(relationship.ere_status).toBe('error');
      expect(relationship.ere_code).toBe('provider_failure');
      await expect(
        context.getByText('The historical model could not complete the fit.'),
      ).toBeVisible();
    }
    await page
      .getByRole('button', { name: 'View evidence for C2', exact: true })
      .click();
    await expect(
      page.getByRole('dialog').locator('.claim-conclusion .verdict'),
    ).toHaveText(/Supported/);
  });
}
