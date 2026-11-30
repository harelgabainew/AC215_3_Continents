import { expect, test } from '@playwright/test';

for (const predictor of ['RSAFS', 'PCE']) {
  test(`on-demand ERE keeps facts separate from ${predictor === 'RSAFS' ? 'the fitted history' : 'a provider failure'}`, async ({
    page,
  }) => {
    await page.goto('/');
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
    expect(body.schema_version).toBe('0.10.0');
    expect(body.claim_results.map((result) => result.verdict)).toEqual([
      'SUPPORTED',
      'SUPPORTED',
    ]);
    const relationship = body.relationships[0];
    expect(relationship.assessment_status).toBe('not_assessed');
    expect(relationship.ere_live.request).toMatchObject({
      predictors: [predictor],
      target: 'UNRATE',
    });
    const context = page.getByRole('region', {
      name: 'Statistical context for L1',
    });
    if (predictor === 'RSAFS') {
      expect(relationship.ere_status).toBe('completed');
      expect(relationship.ere_live.response.result.explanatory).toMatchObject([
        { series_id: 'RSAFS', relevant: true, direction: 'positive' },
      ]);
      await expect(
        context.getByText('Pattern found', { exact: true }),
      ).toBeVisible();
      await expect(
        context.getByText(/with a positive long-run relationship/),
      ).toBeVisible();
      await context.getByText('Model details', { exact: true }).click();
      await expect(context.getByText(/^UNRATE\(t\) = /)).toBeVisible();
      await expect(
        context.getByText(/2000-07-01 to 2009-12-01.*114 monthly observations/),
      ).toBeVisible();
    } else {
      expect(relationship.ere_status).toBe('error');
      expect(relationship.ere_code).toBe('provider_failure');
      await expect(context.getByText('Could not complete.')).toBeVisible();
    }
    await page
      .getByRole('button', { name: 'View evidence for C2', exact: true })
      .click();
    await expect(
      page.getByRole('dialog').locator('.claim-conclusion .verdict'),
    ).toHaveText(/Supported/);
  });
}
