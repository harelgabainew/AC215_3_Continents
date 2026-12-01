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
    const relationship = page.getByRole('article', {
      name: 'Asserted relationship L1',
    });
    const label = available ? 'Historical pattern found' : 'Model unavailable';
    const result = relationship.getByRole('button', {
      name: label,
      exact: true,
    });
    await expect(result).toHaveText(available ? '' : '?');
    await expect(result).toHaveCSS('color', 'rgb(255, 255, 255)');
    await expect(result).toHaveCSS(
      'background-color',
      available ? 'rgb(36, 116, 67)' : 'rgb(149, 80, 24)',
    );
    const card = await relationship.boundingBox();
    for (const part of [relationship.locator('.argument-link-route'), result]) {
      const box = await part.boundingBox();
      expect(
        Math.abs(box.x + box.width / 2 - (card.x + card.width / 2)),
      ).toBeLessThan(2);
    }
    const tooltip = relationship.getByRole('tooltip');
    await expect(tooltip).toBeHidden();
    if (info.project.use.hasTouch) await result.tap();
    else await result.hover();
    await expect(tooltip).toContainText(label);
    if (available) {
      await expect(result.locator('.lucide-check')).toBeVisible();
      await expect(result).toHaveAccessibleDescription('No causation implied.');
      await expect(tooltip).toContainText('No causation implied.');
    }
    await page.keyboard.press('Escape');
    await expect(tooltip).toBeHidden();
    if (available) {
      const infoButton = relationship.getByRole('button', {
        name: 'Relationship details',
      });
      await infoButton.click();
      const explanation = page.getByRole('dialog', { name: 'Relationship L1' });
      await expect(explanation).toContainText(
        'At least one input helped explain the outcome',
      );
      await expect(explanation).toContainText('Establishing causation');
      await expect(explanation).toContainText('Factual checks passed');
      await page.keyboard.press('Escape');
      await expect(infoButton).toBeFocused();
      await expect(context.locator('.ere-model-takeaway')).toHaveText(
        'Past values of Personal Consumption Expenditures helped the model explain Industrial Production: Total Index.',
      );
      await expect(context.locator('.ere-model-result')).toContainText(
        'The model’s long-run estimate pairs higher monthly growth in Personal Consumption Expenditures with lower monthly growth in Industrial Production: Total Index.',
      );
      await expect(context).toContainText(
        'Causation requires separate evidence.',
      );
      await expect(context.locator('.ere-model-scope')).toContainText(
        /315 monthly observations.*Aug 2000.*Oct 2026/,
      );
      await expect(context.getByText('Long-run model quantities')).toBeHidden();
      await context.getByText('Model details', { exact: true }).click();
      const sample = context.getByText(/2000-08-01 to 2026-10-01/);
      await expect(sample).toBeVisible();
      await expect(context).toContainText('monthly change (%)');
      await expect(context).toContainText(
        'In sample; uncertainty and held-out forecasting not evaluated',
      );
    } else {
      await relationship
        .getByRole('button', { name: 'Relationship details' })
        .click();
      const explanation = page.getByRole('dialog', { name: 'Relationship L1' });
      await expect(explanation).toContainText('no completed model fit');
      await expect(explanation).toContainText('Model capacity is busy.');
      await page.keyboard.press('Escape');
      await expect(context.locator('.ere-model-takeaway')).toHaveText(
        'The historical model was unavailable for this request.',
      );
      await context.getByRole('button', { name: 'Status details' }).click();
      await expect(
        page.getByRole('dialog', { name: 'Statistical context for L1' }),
      ).toContainText('Model capacity is busy.');
      await page.getByRole('button', { name: 'Close information' }).click();
      await expect(context.locator('.ere-model-scope')).toHaveCount(0);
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
