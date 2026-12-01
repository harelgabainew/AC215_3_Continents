import { readFile } from 'node:fs/promises';
import { expect, test } from '@playwright/test';
import { isLiveAnalysis } from '../../api/contracts.ts';

const examples = JSON.parse(
  await readFile(
    new URL('../../../../tests/fixtures/jev/responses.json', import.meta.url),
    'utf8',
  ),
);

async function showArgument(page, example) {
  const response = structuredClone(example);
  response.schema_version = '0.10.0';
  expect(isLiveAnalysis(response)).toBe(true);
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/preparations/capabilities', (route) =>
    route.fulfill({ json: { enabled: false } }),
  );
  await page.route('**/api/v1/analyze', (route) =>
    route.fulfill({ json: response }),
  );
  await page.goto('/');
  await page
    .getByLabel('Economic claim', { exact: true })
    .fill(response.submitted_text);
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  await expect(page.locator('.argument-parent blockquote').first()).toHaveText(
    response.submitted_text,
  );
}

test('claim identifiers and icon-only verdicts are centered and the labels open on demand', async ({
  page,
}, info) => {
  const response = examples['ARG-006'];
  await showArgument(page, response);
  for (const result of response.claim_results) {
    const claim = page.locator('#claim-card-' + result.claim.claim_id);
    const label = result.verdict === 'SUPPORTED' ? 'Supported' : 'Refuted';
    const status = claim.getByRole('button', { name: label, exact: true });
    const tooltip = page.getByRole('tooltip', { name: label, exact: true });
    await expect(status).toHaveText('');
    await expect(status).toHaveCSS('color', 'rgb(255, 255, 255)');
    await expect(status).toHaveCSS('border-radius', '50%');
    await expect(status).toHaveCSS(
      'background-color',
      result.verdict === 'SUPPORTED' ? 'rgb(36, 116, 67)' : 'rgb(179, 40, 50)',
    );
    await expect(tooltip).not.toBeVisible();
    await expect(
      status.locator(
        result.verdict === 'SUPPORTED' ? '.lucide-check' : '.lucide-x',
      ),
    ).toBeVisible();
    const evidence = claim.getByRole('button', {
      name: 'View evidence for ' + result.claim.claim_id,
    });
    await expect(evidence.locator('.lucide-file-search')).toBeVisible();
    await expect(
      claim.getByRole('button', { name: 'Check details' }),
    ).toHaveCount(0);
    const card = await claim.boundingBox();
    const badge = await claim.locator('.claim-number').boundingBox();
    const icon = await status.boundingBox();
    const cardCenter = card.x + card.width / 2;
    expect(badge.width).toBeGreaterThanOrEqual(48);
    expect(icon.width).toBeGreaterThanOrEqual(36);
    expect(icon.height).toBe(icon.width);
    expect(Math.abs(badge.x + badge.width / 2 - cardCenter)).toBeLessThan(2);
    expect(Math.abs(icon.x + icon.width / 2 - cardCenter)).toBeLessThan(2);
    expect(icon.y).toBeGreaterThanOrEqual(badge.y + badge.height);
    if (info.project.use.hasTouch) await status.tap();
    else await status.hover();
    await expect(tooltip).toHaveText(label);
    await page.keyboard.press('Escape');
    await expect(tooltip).not.toBeVisible();
  }
  if (!info.project.use.hasTouch) {
    await page.mouse.move(0, 0);
    await page.locator('#claim-card-C1').focus();
    await page.keyboard.press('Tab');
    await expect(
      page.locator('#claim-card-C1 .argument-claim-verdict'),
    ).toBeFocused();
    await expect(
      page.getByRole('tooltip', { name: 'Refuted', exact: true }),
    ).toBeVisible();
  }
});

test('the paired layout follows the extracted direction when the premise appears second', async ({
  page,
}, info) => {
  const response = structuredClone(examples['EDGE-036']);
  response.argument.statements.pop();
  response.executions = response.executions.filter(
    (entry) => entry.statement_id !== 'C3',
  );
  response.claim_results = response.claim_results.filter(
    (entry) => entry.claim.claim_id !== 'C3',
  );
  await showArgument(page, response);
  await expect(page.locator('.argument-parent mark')).toHaveText('because');
  const relationship = page.getByRole('article', {
    name: 'Asserted relationship L1',
  });
  const route = relationship.locator('.argument-link-route');
  await expect(route).toHaveText('C2 Therefore C1');
  await expect(route.locator('svg')).toHaveCount(0);
  await expect(route.locator('.argument-link-claim')).toHaveCount(2);
  await expect(route.locator('.argument-link-operator')).toHaveCSS(
    'text-transform',
    'uppercase',
  );
  await expect(relationship.getByRole('heading')).toHaveClass('sr-only');
  expect(await relationship.getByRole('link').allTextContents()).toEqual([
    'C2',
    'C1',
  ]);
  await expect(relationship.locator('.relationship-verdict')).toHaveText(
    'Factual checks unresolved',
  );
  await expect(relationship.locator('.relationship-verdict')).toHaveAttribute(
    'data-tone',
    'not-evaluated',
  );
  const first = await page.locator('#claim-card-C1').boundingBox();
  const second = await page.locator('#claim-card-C2').boundingBox();
  const edge = await relationship.boundingBox();
  const statisticalContext = await page
    .getByRole('region', { name: 'Statistical context for L1' })
    .boundingBox();
  if (info.project.use.isMobile) {
    expect(first.y).toBeLessThan(edge.y);
    expect(edge.y).toBeLessThan(second.y);
  } else {
    expect(first.x + first.width).toBeLessThan(edge.x);
    expect(edge.x + edge.width).toBeLessThan(second.x);
  }
  expect(statisticalContext.y).toBeGreaterThan(second.y + second.height);

  const details = relationship.getByRole('button', {
    name: 'Relationship details',
  });
  if (info.project.use.hasTouch) await details.tap();
  else {
    await details.focus();
    await page.keyboard.press('Enter');
  }
  const dialog = page.getByRole('dialog', { name: 'Relationship L1' });
  await expect(dialog).toContainText(response.relationships[0].reason);
  await expect(dialog).toContainText('causal inference');
  await expect(dialog).toContainText('because');
  await page.keyboard.press('Escape');
  await expect(dialog).not.toBeVisible();
  await expect(details).toBeFocused();
});

test('shared claims, joint and alternative premises, conditionals, contrasts and denials stay separate', async ({
  page,
}) => {
  const response = structuredClone(examples['EDGE-049']);
  const shapes = [
    { premise_ids: ['C1', 'C2'], conclusion_id: 'C3' },
    { premise_ids: ['C3'], conclusion_id: 'C4', relation: 'conditional' },
    { premise_ids: ['C4'], conclusion_id: 'C5', relation: 'contrast' },
    {
      premise_ids: ['C6'],
      conclusion_id: 'C2',
      inference_kind: 'causal',
      polarity: 'negative',
    },
    {
      premise_ids: ['C3', 'C5'],
      conclusion_id: 'C6',
      premise_combination: 'any_of',
    },
  ];
  response.argument.links = shapes.map((shape, index) => ({
    id: 'L' + (index + 1),
    premise_combination: 'all_of',
    relation: 'asserted_inference',
    inference_kind: 'unspecified',
    polarity: 'positive',
    connective: null,
    assessment_status: 'not_assessed',
    matched_rule_id: null,
    ...shape,
  }));
  response.relationships = response.argument.links.map((link, index) => ({
    link_id: link.id,
    required_statement_ids: [...link.premise_ids, link.conclusion_id],
    gate: index === 0 ? 'unresolved' : 'unsupported',
    reason: 'This fixture has no completed relationship check.',
    assessment_status: 'not_assessed',
    ere_status: index === 0 ? 'blocked' : 'unsupported',
  }));

  await showArgument(page, response);
  await expect(page.locator('.argument-claims .claim-review')).toHaveCount(6);
  await expect(
    page.getByRole('button', { name: /^View evidence for C/ }),
  ).toHaveCount(6);
  const relationships = page.getByRole('region', {
    name: 'Relationships between claims',
  });
  await expect(relationships.locator('article')).toHaveCount(shapes.length);
  const joint = relationships.getByRole('article', {
    name: 'Asserted relationship L1',
  });
  await expect(joint.locator('.argument-link-premises')).toHaveText(
    'C1 and C2',
  );
  const conditional = relationships.getByRole('article', {
    name: 'Conditional relationship L2',
  });
  await expect(conditional.locator('.argument-link-route')).toHaveText(
    'If C3 Then C4',
  );
  const contrast = relationships.getByRole('article', { name: 'Contrast L3' });
  await expect(contrast.locator('.argument-link-route')).toContainText('vs');
  await expect(contrast.locator('.argument-link-route svg')).toHaveCount(0);
  const denied = relationships.getByRole('article', {
    name: 'Denied inference L4',
  });
  await expect(denied.locator('.argument-link-route')).toHaveText(
    'C6 Does not imply C2',
  );
  await expect(denied).toContainText('Factual gate unsupported');
  const alternative = relationships.getByRole('article', {
    name: 'Asserted relationship L5',
  });
  await expect(alternative.locator('.argument-link-premises')).toHaveText(
    'C3 or C5',
  );
  const alternativeContext = relationships.getByRole('region', {
    name: 'Statistical context for L5',
  });
  await expect(alternativeContext).toContainText(
    'This relationship is outside what the historical model can test.',
  );
  await alternative.getByRole('link', { name: 'C5', exact: true }).click();
  await expect(page).toHaveURL(/#claim-card-C5$/);
  await expect(page.locator('#claim-card-C5')).toBeFocused();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

test('zero claims and independent claims never acquire an invented link', async ({
  page,
}) => {
  await showArgument(page, examples['EDGE-007']);
  await expect(
    page.getByText(/No checkable economic proposition/),
  ).toBeVisible();
  await expect(
    page.locator('.claim-review, .argument-relationship-card, .ere-context'),
  ).toHaveCount(0);

  await showArgument(page, examples['EDGE-047']);
  await expect(page.locator('.argument-claims .claim-review')).toHaveCount(1);
  await expect(page.locator('.argument-relationship-card')).toHaveCount(0);
  const clarification = page.getByRole('button', {
    name: 'Needs clarification',
    exact: true,
  });
  await expect(clarification).toHaveText('?');
  await expect(clarification).toHaveCSS('color', 'rgb(255, 255, 255)');
  await expect(clarification).toHaveCSS('background-color', 'rgb(149, 80, 24)');
  await page.getByRole('button', { name: 'View evidence for C1' }).click();
  await expect(page.getByRole('dialog')).toContainText('Needs clarification');
  await page.keyboard.press('Escape');

  await showArgument(page, examples['EDGE-026']);
  await expect(page.locator('.argument-claims .claim-review')).toHaveCount(2);
  await expect(
    page.locator('.argument-relationship-card, .ere-context'),
  ).toHaveCount(0);
});
