import { test, expect } from '@playwright/test';
import { capabilities, completedDiscussion } from '../discussion-fixtures.mjs';

async function ready(page) {
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/discussions/capabilities', (route) =>
    route.fulfill({ json: capabilities }),
  );
}

test('claim coverage keeps the original cards, exact evidence and relationship limits', async ({
  page,
}) => {
  const response = completedDiscussion().result.sources[0].analysis;
  await ready(page);
  await page.route('**/api/v1/analyze', (route) =>
    route.fulfill({ json: response }),
  );
  await page.goto('/');
  await page.locator('#live-claim').fill(response.submitted_text);
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  const coverage = page.getByRole('button', { name: 'Evidence coverage' });
  await coverage.focus();
  await page.keyboard.press('Enter');
  await expect(
    page.getByRole('region', { name: 'At a glance', exact: true }),
  ).toContainText('2 of 2');
  await page.keyboard.press('Escape');
  await expect(coverage).toBeFocused();
  await expect(page.locator('.argument-parent blockquote').first()).toHaveText(
    response.submitted_text,
  );
  await expect(page.locator('.argument-claims .claim-review')).toHaveCount(2);
  await expect(page.locator('.argument-relationships')).toContainText(
    'Factual checks failed',
  );
  await page
    .getByRole('button', { name: 'View evidence for C2', exact: true })
    .click();
  const drawer = page.getByRole('dialog');
  const fact = response.claim_results.find((r) => r.claim.claim_id === 'C2');
  for (const o of fact.observations) {
    await expect(drawer.locator('.live-observations')).toContainText(o.date);
    await expect(drawer.locator('.live-observations')).toContainText(o.value);
  }
  await drawer.getByText('How it was checked', { exact: true }).click();
  await expect(drawer).toContainText(fact.calculation.expression);
  await drawer.getByText('Complete factual receipt', { exact: true }).click();
  await expect(drawer.locator('.receipt-record')).toContainText(
    fact.claim.claim_text,
  );
  await page.keyboard.press('Escape');
  await expect(drawer).not.toBeVisible();
  await expect(
    page.getByRole('button', { name: 'View evidence for C2', exact: true }),
  ).toBeFocused();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBeTruthy();
  await expect(
    page.getByRole('button', { name: 'Compare the cases', exact: true }),
  ).toHaveCount(0);
  const workflow = page.getByRole('navigation', { name: 'Analysis workflow' });
  await expect(workflow.getByRole('button')).toHaveCount(2);
  await expect(
    workflow.getByRole('button', { name: 'Claims & evidence' }),
  ).toHaveAttribute('aria-current', 'step');
});

test('discussion tags stay on original comments and organized drawers preserve source and evidence', async ({
  page,
}) => {
  const job = completedDiscussion();
  const comment = job.result.sources[1];
  comment.classification = {
    ...comment.classification,
    status: 'partial',
    stance: 'refutes',
    content_types: ['opinion', 'reaction'],
    inflammatory_present: null,
    uncertainties: ['inflammatory_present:model_selected_unclear'],
  };
  await ready(page);
  await page.route('**/api/v1/discussions', (route) =>
    route.fulfill({ status: 202, json: job }),
  );
  await page.route(`**/api/v1/discussions/${job.job_id}`, (route) =>
    route.fulfill({ json: job }),
  );
  await page.goto('/');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  await page
    .getByRole('button', { name: 'Enter separately', exact: true })
    .click();
  await page
    .getByLabel('Main post text', { exact: true })
    .fill(job.request.main_post.text);
  await page.getByRole('button', { name: 'Add comment', exact: true }).click();
  await page
    .getByLabel('Comment 1 author', { exact: true })
    .fill(comment.source.author);
  await page
    .getByLabel('Comment 1 text', { exact: true })
    .fill(comment.source.text);
  await page.getByText('Reference date and time zone', { exact: true }).click();
  await page
    .getByLabel('Original discussion date (optional)')
    .fill(job.request.reference_date);
  await page.getByLabel('Named time zone').fill('UTC');
  await page
    .getByRole('button', { name: 'Analyze live discussion', exact: true })
    .click();
  await expect(
    page.getByRole('region', { name: 'Evidence coverage', exact: true }),
  ).toContainText('2 of 2');
  const card = page.locator('#discussion-source-comment_1');
  await expect(card.locator('.discussion-original')).toHaveText(
    comment.source.text,
  );
  for (const tag of [
    'Opposes main post',
    'Opinion',
    'Reaction',
    'Language flag unknown',
  ])
    await expect(
      card.getByRole('list', { name: 'Comment classification' }),
    ).toContainText(tag);
  await expect(
    page.getByRole('heading', { name: 'Discussion overview', exact: true }),
  ).toHaveCount(0);
  await page
    .getByRole('button', { name: 'Review contribution post', exact: true })
    .click();
  const drawer = page.getByRole('dialog');
  await expect(drawer).toContainText('How the comment was classified');
  await drawer
    .getByText('Attribution and original spans', { exact: false })
    .click();
  await expect(drawer).toContainText('Original span:');
  await drawer
    .getByRole('button', { name: 'Inspect post / C2 evidence', exact: true })
    .click();
  await expect(drawer.locator('.live-observations')).toBeVisible();
  await drawer
    .getByRole('button', { name: 'Original comment & details', exact: true })
    .click();
  await expect(drawer.locator('.discussion-original')).toHaveText(
    job.request.main_post.text,
  );
  await page.keyboard.press('Escape');
  await page
    .getByRole('navigation', { name: 'Discussion workflow' })
    .getByRole('button', { name: 'Perspectives', exact: true })
    .click();
  for (const [key, title] of [
    ['arbiter', 'Arbiter assessment'],
    ['support', 'Supporting case'],
    ['oppose', 'Opposing case'],
  ]) {
    const panel = page.getByRole('region', { name: title, exact: true });
    for (const n of [
      ...job.result.roles[key].summary,
      ...job.result.roles[key].conclusion,
    ])
      await expect(panel).toContainText(n.text);
    await expect(
      panel.getByText('Conclusion and limits', { exact: true }),
    ).toBeVisible();
  }
  await expect(
    page.getByRole('region', { name: 'Evidence coverage', exact: true }),
  ).toHaveCount(0);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBeTruthy();
});
