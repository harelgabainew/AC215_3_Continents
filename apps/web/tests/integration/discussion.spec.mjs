import { test, expect } from '@playwright/test';

test('production discussion routes persist source evidence, complete controlled roles and restore the owned job', async ({
  page,
}) => {
  await page.goto('/');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  await page
    .getByRole('button', { name: 'Enter separately', exact: true })
    .click();
  await expect(
    page.getByText('Live discussion service enabled', { exact: true }),
  ).toBeVisible();
  await page
    .getByLabel('Main post text', { exact: true })
    .fill('UNRATE rose from January 2019 to June 2019.');
  await page.getByRole('button', { name: 'Add comment', exact: true }).click();
  await page
    .getByLabel('Comment 1 author', { exact: true })
    .fill('Participant B');
  await page
    .getByLabel('Comment 1 text', { exact: true })
    .fill('I favor prioritizing employment.');
  await page
    .getByRole('button', { name: 'Analyze live discussion', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'Analysis complete', exact: true }),
  ).toBeVisible({ timeout: 25000 });
  await expect(
    page.getByRole('heading', { name: 'Every contribution', exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText('I favor prioritizing employment.', { exact: true }).first(),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'Inspect post / C1 evidence', exact: true })
    .click();
  await expect(page.getByRole('dialog')).toContainText('Unemployment Rate');
  await page.keyboard.press('Escape');
  await page
    .getByRole('button', { name: 'Review contribution post', exact: true })
    .click();
  await expect(page.getByRole('dialog')).toContainText('Factual checks');
  await page.keyboard.press('Escape');
  await page
    .getByRole('navigation', { name: 'Discussion workflow' })
    .getByRole('button', { name: 'Perspectives', exact: true })
    .click();
  await expect(
    page.getByRole('region', { name: 'Arbiter assessment' }),
  ).toContainText('AI-generated interpretation');
  await page.screenshot({
    path: test.info().outputPath('discussion-real-http-perspectives.png'),
    fullPage: true,
    animations: 'disabled',
  });

  await page.reload();
  await expect(
    page.getByRole('heading', { name: 'Analysis complete', exact: true }),
  ).toBeVisible();
  await page.screenshot({
    path: test.info().outputPath('discussion-real-http.png'),
    fullPage: true,
    animations: 'disabled',
  });
  await page
    .getByRole('button', { name: 'Edit discussion and start a new job' })
    .click();
  await expect(page.getByLabel('Main post text', { exact: true })).toHaveValue(
    'UNRATE rose from January 2019 to June 2019.',
  );
  await expect(
    page.getByRole('heading', { name: 'Every contribution', exact: true }),
  ).toHaveCount(0);
});
