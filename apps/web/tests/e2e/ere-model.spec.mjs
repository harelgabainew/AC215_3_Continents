import { readFile } from 'node:fs/promises';
import { test, expect } from '@playwright/test';

const recorded = JSON.parse(
  await readFile(
    new URL(
      '../../../../tests/fixtures/ere-model-analysis.json',
      import.meta.url,
    ),
    'utf8',
  ),
);

for (const available of [true, false]) {
  test(`recorded ERE model ${available ? 'result' : 'failure'} preserves the evidence-first Claim flow`, async ({
    page,
  }, info) => {
    const body = structuredClone(recorded);
    if (!available) {
      const relation = body.relationships[0];
      Object.assign(relation, {
        ere_status: 'unavailable',
        ere_code: 'busy',
        ere_message: 'Model capacity is busy.',
      });
      relation.ere_model.response = {
        schema_version: 'ere-service-3.0',
        status: 'unavailable',
        code: 'busy',
        message: 'Model capacity is busy.',
        result: null,
      };
    }
    await page.route('**/api/v1/ready', (r) =>
      r.fulfill({ json: { ready: true, mode: 'live' } }),
    );
    await page.route('**/api/v1/preparations/capabilities', (r) =>
      r.fulfill({ json: { enabled: false } }),
    );
    await page.route('**/api/v1/analyze', (r) => r.fulfill({ json: body }));
    await page.goto('/');
    await page.locator('#live-claim').fill(body.submitted_text);
    await page
      .getByRole('button', { name: 'Analyze claim', exact: true })
      .click();
    await expect(
      page.getByRole('heading', {
        name: 'What does the evidence say?',
        exact: true,
      }),
    ).toBeVisible();
    const context = page.getByRole('region', {
      name: 'Statistical context for L1',
    });
    await expect(context).toBeVisible();
    if (available) {
      await expect(
        context.getByText('Retained in model', { exact: true }),
      ).toBeVisible();
      await expect(context).toContainText('negative long-run estimate');
      await expect(context).toContainText('315 monthly observations');
      await context.getByText('Model details', { exact: true }).click();
      await expect(context).toContainText('monthly change (%)');
      await expect(context).toContainText(
        'In sample; uncertainty and held-out forecasting not evaluated',
      );
    } else {
      await expect(context).toContainText('Model capacity is busy.');
      await expect(
        context.getByText('Retained in model', { exact: true }),
      ).toHaveCount(0);
    }
    await expect(page.getByText('View evidence', { exact: true })).toHaveCount(
      2,
    );
    await page.screenshot({
      path: info.outputPath(`phase6-${available ? 'model' : 'fallback'}.png`),
      fullPage: true,
    });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    ).toBe(true);
  });
}
