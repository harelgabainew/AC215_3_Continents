import { expect, test } from '@playwright/test';

test('offline examples produce saved reports and reopen through History', async ({
  page,
}) => {
  test.skip(
    !process.env.OFFLINE_DEMO,
    'Requires the isolated offline Compose application.',
  );
  test.setTimeout(90_000);
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto('/app');
  await expect(
    page.getByText('Offline demonstration', { exact: false }).first(),
  ).toBeVisible();
  await page.getByRole('button', { name: 'Load example', exact: true }).click();
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  await expect(page).toHaveURL(/preparation=[a-f0-9]{32}/);
  const claimUrl = page.url();
  // New submissions generate their assessment automatically. Wait for that
  // normal flow before reloading; an early reload races the automatic request.
  await expect(
    page.getByText('Recorded facts and their limits', { exact: true }).first(),
  ).toBeVisible({ timeout: 20_000 });
  await page.goto('/app');
  await page.getByRole('tab', { name: 'History', exact: true }).click();
  await page.locator('.history-item').first().click();
  await expect(page).toHaveURL(claimUrl);
  await expect(
    page.getByText('Recorded facts and their limits', { exact: true }).first(),
  ).toBeVisible();

  await page.goto('/app');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  await page.getByRole('button', { name: 'Load example', exact: true }).click();
  await page
    .getByRole('button', { name: 'Analyze discussion', exact: true })
    .click();
  await expect(page).toHaveURL(/discussion=[a-f0-9]{32}/);
  const discussionUrl = page.url();
  const id = new URL(discussionUrl).searchParams.get('discussion');
  await expect
    .poll(async () => {
      const job = await (
        await page.request.get(`/api/v1/discussions/${id}`)
      ).json();
      return Object.values(job.result?.roles ?? {}).filter(
        (role) => role.status === 'completed',
      ).length;
    })
    .toBe(3);
  await page.reload();
  await expect(
    page
      .getByText('The United States should accelerate AI adoption.', {
        exact: false,
      })
      .first(),
  ).toBeVisible();
  await expect(
    page.getByText(/invalid response|could not be loaded/i),
  ).toHaveCount(0);
  await page.goto('/app');
  await page.getByRole('tab', { name: 'History', exact: true }).click();
  await expect(page.locator('.history-item')).toHaveCount(2);
  await page.locator('.history-item').first().click();
  await expect(page).toHaveURL(discussionUrl);
  expect(errors).toEqual([]);
});
