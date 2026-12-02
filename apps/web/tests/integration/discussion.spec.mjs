import { test, expect } from '@playwright/test';

test('production discussion routes persist source evidence, complete controlled roles and restore the owned job', async ({
  page,
}) => {
  await page.goto('/');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  await expect(
    page.getByText('Live discussion service enabled', { exact: true }),
  ).toBeVisible();
  await page
    .getByLabel('Paste the post and comments')
    .fill(
      'Post author: UNRATE rose from January 2019 to June 2019.\n\nParticipant B: I favor prioritizing employment.',
    );
  await page
    .getByRole('button', { name: 'Analyze live discussion', exact: true })
    .click();
  // Finished: the checkpoint is gone and the result is shown (Perspectives
  // when cases were generated, otherwise Claims & evidence).
  await expect(
    page.getByRole('heading', {
      name: /^(What does the evidence say\?|Compare the cases)$/,
    }),
  ).toBeVisible({ timeout: 25000 });
  await expect(page.locator('.discussion-checkpoint')).toHaveCount(0);
  await page
    .getByRole('navigation', { name: 'Discussion workflow' })
    .getByRole('button', { name: 'Claims & evidence', exact: true })
    .click();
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
  const arbiter = page.getByRole('region', { name: 'Arbiter assessment' });
  await expect(arbiter).toContainText(
    'Offline fixture interpretation of the supplied contribution.',
  );
  await arbiter
    .getByRole('button', { name: 'Read the full arbiter assessment' })
    .click();
  await expect(page.getByRole('dialog')).toContainText(
    'AI-generated interpretation',
  );
  await page.keyboard.press('Escape');
  await page.screenshot({
    path: test.info().outputPath('discussion-real-http-perspectives.png'),
    fullPage: true,
    animations: 'disabled',
  });

  await page.reload();
  // Finished: the checkpoint is gone and the result is shown (Perspectives
  // when cases were generated, otherwise Claims & evidence).
  await expect(page.locator('.discussion-checkpoint')).toHaveCount(0);
  await expect(
    page.getByRole('heading', {
      name: /^(What does the evidence say\?|Compare the cases)$/,
    }),
  ).toBeVisible();
  await page.screenshot({
    path: test.info().outputPath('discussion-real-http.png'),
    fullPage: true,
    animations: 'disabled',
  });
  await page
    .getByRole('button', { name: 'Edit discussion and start a new job' })
    .click();
  await expect(page.getByLabel('Paste the post and comments')).toHaveValue(
    'Post author: UNRATE rose from January 2019 to June 2019.\n\nParticipant B: I favor prioritizing employment.',
  );
  await expect(
    page.getByRole('heading', { name: 'Every contribution', exact: true }),
  ).toHaveCount(0);
});
