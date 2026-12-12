import { expect, test } from '@playwright/test';

test('the landing page and analysis workspace link to each other', async ({
  page,
}) => {
  await page.goto('/');
  const title = page.getByRole('heading', {
    level: 1,
    name: 'Check economic claims against trusted public data.',
  });
  const hero = page.locator('section').filter({ has: title });
  const methodology = page.getByRole('heading', {
    name: 'How we verify claims',
  });
  const philosophy = page.locator('#philosophy');
  await expect(title).toBeVisible();
  await expect(page.getByText(/\bFRED\b/i)).toHaveCount(1);
  await expect(
    page
      .getByRole('banner')
      .getByRole('link', { name: 'Open app', exact: true }),
  ).toHaveAttribute('href', '/app');
  await expect(page.getByRole('heading', { name: 'About us' })).toBeVisible();
  await expect(
    philosophy.getByRole('heading', { name: 'Ancient wisdom, modern rigor.' }),
  ).toBeVisible();
  await expect(philosophy.getByRole('heading', { level: 3 })).toHaveText([
    'Check a written claim',
    'Review a written discussion',
    'Explore historical relationships',
  ]);
  await expect(philosophy.locator('.classical-divider')).toHaveCount(0);
  await expect(
    page.locator('section#what-we-do, a[href="#what-we-do"]'),
  ).toHaveCount(0);
  await expect(page.locator('#methodology')).toContainText(
    'sole source of numerical evidence',
  );
  await expect(page.locator('#briefing, #company')).toHaveCount(0);
  await expect(page.getByRole('contentinfo')).not.toContainText(
    'The Antagonist',
  );
  await expect(
    page.getByRole('link', { name: 'Open the workspace' }),
  ).toHaveAttribute('href', '/app');

  await hero.getByRole('link', { name: 'How we verify claims' }).click();
  await expect(page).toHaveURL(/\/#methodology$/);
  await expect(methodology).toBeInViewport();

  await hero.getByRole('link', { name: 'Open app', exact: true }).click();
  await expect(page).toHaveURL(/\/app$/);
  await expect(
    page.getByRole('button', { name: 'Analyze claim' }),
  ).toBeVisible();

  await page.getByRole('link', { name: 'The Antagonist home' }).click();
  await expect(page).toHaveURL('/');
  await expect(title).toBeVisible();
});

test('the Claim example shows its evidence and assessment together', async ({
  page,
}) => {
  const apiRequests = [];
  page.on('request', (request) => {
    if (new URL(request.url()).pathname.startsWith('/api/')) {
      apiRequests.push(request.url());
    }
  });
  await page.goto('/#live-proof');
  const sample = page.getByRole('region', { name: 'Explore sample results' });
  const picker = sample.getByRole('complementary', {
    name: 'Extracted statements',
  });
  const evidence = sample.getByRole('region', { name: 'Claims & evidence' });
  const receipt = evidence.locator('#sample-receipt');
  const assessment = sample.getByRole('region', { name: 'Assessment' });
  const inference = assessment.getByRole('heading', {
    name: 'The inference remains unassessed',
  });

  await expect(inference).toBeVisible();
  await expect(evidence.getByRole('complementary')).toHaveCount(0);
  await expect(receipt.locator('mark')).toContainText(
    'fell by more than 10 percent',
  );
  await expect(receipt).toContainText('13,812.8');
  await expect(receipt).toContainText('12,249.2');
  await expect(receipt).toContainText('−11.32%');
  await expect(
    receipt.getByRole('link', {
      name: 'Personal Consumption Expenditures on FRED',
    }),
  ).toHaveAttribute('href', 'https://fred.stlouisfed.org/series/PCE');

  const production = picker.getByRole('button', {
    name: 'Industrial production Supported',
  });
  await production.focus();
  await production.press('Enter');
  await expect(production).toHaveAttribute('aria-pressed', 'true');
  await expect(receipt.locator('mark')).toHaveText(
    'industrial production fell from March 2020 to April 2020',
  );
  await expect(receipt).toContainText('83.6378 − 96.392');
  await expect(receipt).toContainText('−12.7542');

  await expect(inference).toBeVisible();
  await assessment
    .getByRole('button', { name: 'Inspect statistical context' })
    .click();
  await expect(receipt.locator('summary')).toBeFocused();
  await expect(receipt.getByText('315 months')).toBeVisible();
  await expect(receipt.getByText('August 2000 to October 2026')).toBeVisible();
  await assessment
    .getByRole('button', { name: 'Inspect Consumer spending' })
    .click();
  await expect(receipt).toBeFocused();
  await expect(receipt).toContainText('−11.32%');
  await expect(inference).toBeVisible();
  expect(apiRequests).toEqual([]);
});

test('the Discussion example compares two featured contributions with cited perspectives', async ({
  page,
}) => {
  await page.goto('/#live-proof');
  const sample = page.getByRole('region', { name: 'Explore sample results' });
  const modes = sample.getByRole('group', { name: 'Example type' });
  const claimMode = modes.getByRole('button', { name: 'Claim', exact: true });
  const discussionMode = modes.getByRole('button', {
    name: 'Discussion',
    exact: true,
  });
  const picker = sample.getByRole('complementary', {
    name: 'Featured contributions',
  });
  const evidence = sample.getByRole('region', { name: 'Claims & evidence' });
  const receipt = evidence.locator('#sample-receipt');
  const perspectives = sample.getByRole('region', { name: 'Perspectives' });
  await expect(claimMode).toBeInViewport();
  await expect(discussionMode).toBeInViewport();
  await expect(claimMode).toHaveAttribute('aria-pressed', 'true');
  await expect(discussionMode).toBeEnabled();
  await discussionMode.press('Enter');
  await expect(discussionMode).toHaveAttribute('aria-pressed', 'true');
  await expect(claimMode).toHaveAttribute('aria-pressed', 'false');
  await expect(picker.getByRole('button')).toHaveCount(2);
  const post = picker.getByRole('button', { name: 'Original post Supported' });
  const reply = picker.getByRole('button', {
    name: 'Contradicting reply Refuted',
  });
  await expect(post).toHaveAttribute('aria-pressed', 'true');
  await expect(receipt).toContainText('Unemployment fell');
  await expect(receipt).toContainText('11.0 − 13.2');
  for (const heading of [
    'Supporting case',
    'Opposing case',
    'Arbiter assessment',
  ]) {
    await expect(
      perspectives.getByRole('heading', { name: heading }),
    ).toBeVisible();
  }
  await expect(
    perspectives.getByText('“Does that establish a causal link?”'),
  ).toBeVisible();
  await expect(
    perspectives.getByText(/causal inference remains unassessed/),
  ).toBeVisible();

  await reply.click();
  await expect(receipt).toContainText('Unemployment increased');
  await expect(receipt).toContainText('Refuted');
  await expect(receipt).toContainText('11.0 − 13.2');
  await expect(
    receipt.getByRole('link', { name: 'Unemployment Rate on FRED' }),
  ).toHaveAttribute('href', 'https://fred.stlouisfed.org/series/UNRATE');

  const prices = perspectives.getByRole('button', {
    name: 'Inspect Consumer prices',
  });
  await expect(prices).toContainText('+0.48%');
  await prices.click();
  await expect(receipt).toBeFocused();
  await expect(receipt).toContainText('+0.48%');
  await expect(
    receipt.getByText('Original post', { exact: true }),
  ).toBeVisible();
  await expect(post).toHaveAttribute('aria-pressed', 'true');

  await perspectives
    .getByRole('button', { name: 'Inspect Contradicting reply' })
    .click();
  await expect(receipt).toBeFocused();
  await expect(reply).toHaveAttribute('aria-pressed', 'true');
  await expect(receipt).toContainText('Unemployment increased');
  await expect(perspectives).toBeVisible();

  await claimMode.click();
  await expect(
    sample.getByRole('region', { name: 'Assessment' }),
  ).toBeVisible();
});
