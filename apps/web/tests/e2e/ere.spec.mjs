import { expect, test } from '@playwright/test';
import { ereReceipt, ERE_ARGUMENT } from '../ere-fixtures.mjs';

async function analyze(page, response) {
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  // Keep Claim on the stubbed analyze route; never start a real preparation.
  await page.route('**/api/v1/preparations/capabilities', (route) =>
    route.fulfill({ json: { enabled: false } }),
  );
  await page.route('**/api/v1/analyze', (route) =>
    route.fulfill({ json: response }),
  );
  await page.goto('/app');
  await expect(
    page.getByText('Live analysis ready', { exact: true }),
  ).toBeVisible();
  await page.locator('#live-claim').fill(ERE_ARGUMENT);
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
}

test('contextual model evidence stays separate from factual verdicts and fits the viewport', async ({
  page,
}, testInfo) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await analyze(page, ereReceipt());
  await expect(page.getByRole('tab', { name: 'Evidence map' })).toHaveCount(0);
  await expect(
    page
      .locator('#claim-card-C1')
      .getByRole('button', { name: 'Supported', exact: true }),
  ).toBeVisible();
  await expect(
    page
      .locator('#claim-card-C2')
      .getByRole('button', { name: 'Supported', exact: true }),
  ).toBeVisible();
  const context = page.getByRole('region', {
    name: 'Statistical context for L1',
  });
  const flow = context.getByRole('figure', { name: 'Historical model flow' });
  await expect(flow.getByRole('list', { name: 'Claim inputs' })).toContainText(
    'Consumer Price Index',
  );
  await expect(flow).toContainText('Did not help explain');
  await expect(flow.locator('.ere-flow-outcome')).toContainText(
    'Unemployment Rate',
  );
  await expect(
    context.getByRole('region', { name: 'Claim and model comparison' }),
  ).toHaveCount(0);
  const method = context.getByRole('button', { name: 'How this works' });
  await method.focus();
  await page.keyboard.press('Enter');
  const methodPopup = page.getByRole('dialog', {
    name: 'Statistical context for L1',
  });
  await expect(methodPopup).toContainText(
    'Causation requires separate evidence',
  );
  await page.keyboard.press('Escape');
  await expect(methodPopup).not.toBeVisible();
  await expect(method).toBeFocused();
  const relationship = page.getByRole('article', {
    name: 'Asserted relationship L1',
  });
  const finding = relationship.getByRole('button', {
    name: 'Claim input left out of model',
  });
  await expect(finding.locator('.lucide-chart-no-axes-combined')).toBeVisible();
  await expect(finding).toHaveCSS('background-color', 'rgb(255, 255, 255)');
  await expect(finding).toHaveCSS('color', 'rgb(158, 71, 59)');
  await expect(relationship).toHaveAttribute('data-tone', 'not-found');
  await expect(
    relationship.locator('.argument-relationship-finding'),
  ).toHaveText('Did not help explain left out of the model');
  await finding.click();
  await expect(relationship.getByRole('tooltip')).toContainText(
    'No causation implied.',
  );
  await page.keyboard.press('Escape');
  await relationship
    .getByRole('button', { name: 'Relationship details' })
    .click();
  await expect(
    page.getByRole('dialog', { name: 'Relationship L1' }),
  ).toContainText('The fit retained none of the tested inputs.');
  await page.keyboard.press('Escape');
  await context.getByText('Model details', { exact: true }).click();
  await expect(context).toContainText(
    'CPIAUCSL — percentage change from the previous month',
  );
  await expect(context).toContainText('UNRATE — observed level');
  await expect(context).toContainText('302 monthly observations');
  await expect(context).toContainText('Report SHA-256');
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: testInfo.outputPath('statistical-context.png'),
    fullPage: true,
    animations: 'disabled',
  });
  await page
    .getByRole('button', { name: 'View evidence for C2', exact: true })
    .click();
  await expect(page.getByRole('dialog').locator('.live-review')).toContainText(
    'Unemployment Rate',
  );
  await expect(
    page.getByRole('dialog').locator('.live-review'),
  ).not.toContainText('Consumer Price Index');
  await page.keyboard.press('Escape');
  await page
    .getByRole('button', { name: 'View evidence for C1', exact: true })
    .click();
  await expect(page.getByRole('dialog').locator('.live-review')).toContainText(
    'Consumer Price Index',
  );
  await page.keyboard.press('Escape');
  await page
    .getByRole('button', { name: 'Edit argument', exact: true })
    .click();
  await expect(context).toHaveCount(0);
  await expect(page.locator('#argument-C1')).toHaveCount(0);
  await page.getByRole('button', { name: 'Cancel edit', exact: true }).click();
  await expect(context).toContainText('Predictor not retained in this model.');
  expect(errors).toEqual([]);
});

test('unavailable model service leaves factual evidence usable', async ({
  page,
}) => {
  await analyze(page, ereReceipt('error'));
  await expect(page.locator('.ere-model-takeaway')).toHaveText(
    'The historical model could not complete the fit.',
  );
  await page.getByRole('button', { name: 'Status details' }).click();
  await expect(
    page.getByRole('dialog', { name: 'Statistical context for L1' }),
  ).toContainText('Each claim keeps its own factual result.');
  await page.getByRole('button', { name: 'Close information' }).click();
  await expect(
    page
      .locator('#claim-card-C1')
      .getByRole('button', { name: 'Supported', exact: true }),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'View evidence for C1', exact: true })
    .click();
  await expect(page.getByRole('dialog').locator('.live-review')).toContainText(
    'Consumer Price Index',
  );
});
