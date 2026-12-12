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
    await page.goto('/app');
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
    await expect(context).toHaveCSS('background-color', 'rgb(255, 255, 255)');
    const relationship = page.getByRole('article', {
      name: 'Asserted relationship L1',
    });
    const label = available ? 'Claim input kept in model' : 'Model unavailable';
    const result = relationship.getByRole('button', {
      name: label,
      exact: true,
    });
    await expect(result).toHaveText(available ? '' : '?');
    await expect(result).toHaveCSS(
      'color',
      available ? 'rgb(45, 90, 67)' : 'rgb(255, 255, 255)',
    );
    await expect(result).toHaveCSS(
      'background-color',
      available ? 'rgb(255, 255, 255)' : 'rgb(117, 85, 33)',
    );
    // The node carries the model's reading in Statistical context's words.
    const finding = relationship.locator('.argument-relationship-finding');
    if (available) {
      await expect(relationship).toHaveAttribute('data-tone', 'found');
      await expect(finding).toHaveText('Helped explain opposite direction');
    } else {
      await expect(relationship).toHaveAttribute('data-tone', 'not-evaluated');
      await expect(finding).toHaveCount(0);
    }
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
      await expect(
        result.locator('.lucide-chart-no-axes-combined'),
      ).toBeVisible();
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
      const flow = context.getByRole('figure', {
        name: 'Historical model flow',
      });
      await expect(flow).toHaveCSS('border-top-width', '0px');
      await expect(flow).toHaveCSS('background-color', 'rgba(0, 0, 0, 0)');
      await expect(
        flow.getByText('Claim input', { exact: true }),
      ).toBeVisible();
      await expect(flow.getByText('Output', { exact: true })).toBeVisible();
      const inputs = flow.getByRole('list', { name: 'Claim inputs' });
      await expect(inputs).toContainText('Personal Consumption Expenditures');
      await expect(inputs).toContainText('Helped explain');
      await expect(inputs).toContainText('opposite direction');
      await expect(inputs).toContainText('When it grew faster');
      await expect(inputs).toContainText('monthly growth (%)');
      const output = flow.locator('.ere-flow-outcome');
      await expect(output).toHaveCSS('background-color', 'rgb(255, 255, 255)');
      await expect(output).toContainText('Industrial Production: Total Index');
      await expect(output).toContainText('it tended to grow more slowly');
      await expect(output).toContainText('monthly growth (%)');
      await expect(flow).not.toContainText('Claimed level fell');
      const comparison = context.getByRole('region', {
        name: 'Claim and model comparison',
      });
      await expect(comparison).toBeHidden();
      const inputBox = await inputs.locator('.ere-flow-node').boundingBox();
      const outputBox = await output.boundingBox();
      if (info.project.name === 'mobile') {
        // A narrow card reads top to bottom: input, link, output.
        expect(inputBox.y + inputBox.height).toBeLessThan(outputBox.y);
      } else {
        expect(inputBox.x + inputBox.width).toBeLessThan(outputBox.x);
        expect(inputBox.y + inputBox.height / 2).toBeCloseTo(
          outputBox.y + outputBox.height / 2,
        );
      }
      const links = flow.locator('.ere-flow-connections[data-drawn]');
      await expect(links).toHaveAttribute('data-drawn', '1');
      expect(
        await links.evaluate((canvas) => {
          const pixels = canvas
            .getContext('2d')
            .getImageData(0, 0, canvas.width, canvas.height).data;
          return pixels.some((value, index) => index % 4 === 3 && value > 0);
        }),
      ).toBe(true);
      const firstHeight = await links.evaluate((canvas) => canvas.height);
      const outputOffset = () =>
        output.evaluate((element) => element.offsetTop);
      const firstOutputOffset = await outputOffset();

      const controls = flow.getByText('4 other inputs held fixed');
      await expect(
        flow.getByRole('list', { name: 'Other model inputs' }),
      ).toBeHidden();
      await controls.click();
      const controlList = flow.getByRole('list', {
        name: 'Other model inputs',
      });
      await expect(controlList).toBeVisible();
      await expect(
        controlList.getByText('same direction').first(),
      ).toBeVisible();
      await expect
        .poll(() => links.evaluate((canvas) => canvas.height))
        .toBeGreaterThan(firstHeight);
      // Held-fixed inputs feed the output as stubs, not as claim links.
      await expect(links).toHaveAttribute('data-drawn', '1');
      expect(await outputOffset()).toBe(firstOutputOffset);
      await controls.click();
      await expect(controlList).toBeHidden();
      await expect(context.locator('.ere-model-scope')).toContainText(
        'association, not causation',
      );
      await expect(context.locator('.ere-model-scope')).toContainText(
        /315 monthly observations.*Aug 2000.*Oct 2026/,
      );
      await expect(context.getByText('Long-run model quantities')).toBeHidden();
      await context.getByText('Model details', { exact: true }).click();
      await expect(comparison).toBeVisible();
      await expect(comparison).toContainText('Different measures');
      await expect(comparison).toContainText('Claimed level fell');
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
