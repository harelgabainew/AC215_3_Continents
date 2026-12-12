import { expect, test } from '@playwright/test';
const mixed =
  'Inflation rose from January 2020 to January 2021; therefore, unemployment rose from March 2020 to March 2021.';
const three =
  'CPIAUCSL rose from January 2005 to February 2005 because UNRATE fell from March 2005 to April 2005. PAYEMS rose from May 2005 to June 2005.';
const single = 'UNRATE rose from January 2019 to June 2019.';
async function submit(page, text) {
  await page.goto('/app');
  await expect(
    page.getByText('Live analysis ready', { exact: true }),
  ).toBeVisible();
  await page.locator('#live-claim').fill(text);
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
}
test('parent argument, selected evidence, relationship gate and edit invalidation through real API', async ({
  page,
}) => {
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await submit(page, mixed);
  await expect(page.getByText('2 claims', { exact: true })).toBeVisible();
  await expect(
    page.getByText('1 asserted relationship', { exact: true }),
  ).toBeVisible();
  await expect(page.locator('#argument-C1')).toContainText('Inflation');
  await expect(page.locator('#argument-C2')).toContainText('unemployment');
  const relationship = page.getByRole('article', {
    name: 'Asserted relationship L1',
  });
  await expect(
    relationship.getByRole('button', { name: 'Factual checks failed' }),
  ).toBeVisible();
  await expect(
    page.getByRole('region', { name: 'Statistical context for L1' }),
  ).toContainText('The model skipped this relationship');
  await page
    .getByRole('button', { name: 'View evidence for C2', exact: true })
    .click();
  const dialog = page.getByRole('dialog');
  await expect(
    dialog.getByRole('heading', { name: 'Evidence for C2' }),
  ).toBeVisible();
  await expect(dialog.locator('.live-review')).toContainText(
    'Unemployment Rate',
  );
  await expect(dialog.locator('.live-review')).not.toContainText(
    'Consumer Price Index',
  );
  await page.keyboard.press('Escape');
  await page
    .getByRole('button', { name: 'View evidence for C1', exact: true })
    .click();
  await expect(dialog.locator('.live-review')).toContainText(
    'Consumer Price Index',
  );
  await page.keyboard.press('Escape');
  await expect(
    page.getByRole('tab', { name: 'Evidence map', exact: true }),
  ).toHaveCount(0);
  await expect(
    page.getByRole('button', { name: 'View evidence for C2', exact: true }),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'Edit argument', exact: true })
    .click();
  await expect(relationship).toHaveCount(0);
  await page.locator('#live-edit-argument').fill(three);
  await page
    .getByRole('button', { name: 'Save argument', exact: true })
    .click();
  await expect(page.getByText('3 claims', { exact: true })).toBeVisible();
  await expect(
    page.getByText('1 asserted relationship', { exact: true }),
  ).toBeVisible();
  await expect(page.locator('#argument-C3')).toContainText('PAYEMS');
  await page
    .getByText('Original argument before edits', { exact: true })
    .click();
  await expect(page.locator('.argument-parent details blockquote')).toHaveText(
    mixed,
  );
  expect(errors).toEqual([]);
});
test('one claim has no invented relationship; no-claim input can be edited', async ({
  page,
}) => {
  await submit(page, single);
  await expect(page.getByText('1 claim', { exact: true })).toBeVisible();
  await expect(
    page.getByText('0 asserted relationships', { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole('heading', { name: 'Relationship assessment' }),
  ).toHaveCount(0);
  await page
    .getByRole('button', { name: 'Edit argument', exact: true })
    .click();
  await page
    .locator('#live-edit-argument')
    .fill('Can you check the unemployment rate?');
  await page
    .getByRole('button', { name: 'Save argument', exact: true })
    .click();
  await expect(
    page.getByText(/No checkable economic proposition/),
  ).toBeVisible();
  await expect(
    page.getByRole('button', { name: 'Edit argument', exact: true }),
  ).toBeEnabled();
});

test('argument review and evidence are usable on a narrow screen', async ({
  page,
}, testInfo) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await submit(page, three);
  await expect(page.locator('#argument-C3')).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: testInfo.outputPath('argument-mobile.png'),
    fullPage: true,
    animations: 'disabled',
  });
  await page
    .getByRole('button', { name: 'View evidence for C3', exact: true })
    .click();
  await expect(
    page.getByRole('dialog').getByRole('heading', { name: 'Evidence for C3' }),
  ).toBeVisible();
  await page.screenshot({
    path: testInfo.outputPath('argument-evidence-mobile.png'),
    fullPage: true,
    animations: 'disabled',
  });
});

test('failed argument edits and cancellation retain the verified wording', async ({
  page,
}) => {
  await submit(page, mixed);
  await page
    .getByRole('button', { name: 'Edit argument', exact: true })
    .click();
  await page.locator('#live-edit-argument').fill('An unverified draft.');
  await page.route('**/api/v1/analyze', (route) =>
    route.fulfill({ status: 503, json: {} }),
  );
  await page
    .getByRole('button', { name: 'Save argument', exact: true })
    .click();
  await expect(page.getByRole('alert')).toContainText('not ready');
  await expect(page.locator('#argument-C1')).toHaveCount(0);
  await page.getByRole('button', { name: 'Cancel edit', exact: true }).click();
  await expect(page.locator('.argument-parent blockquote')).toHaveText(mixed);
  await page
    .getByRole('button', { name: 'Edit argument', exact: true })
    .click();
  await expect(page.locator('#live-edit-argument')).toHaveValue(mixed);
  await page.locator('#live-edit-argument').fill(three);
  let release;
  const pending = new Promise((resolve) => {
    release = resolve;
  });
  await page.route('**/api/v1/analyze', async (route) => {
    await pending;
    await route.fulfill({ status: 503, json: {} }).catch(() => {});
  });
  const request = page.waitForRequest('**/api/v1/analyze');
  await page
    .getByRole('button', { name: 'Save argument', exact: true })
    .click();
  await request;
  await page
    .getByRole('button', { name: 'Cancel analysis', exact: true })
    .click();
  release();
  await expect(page.locator('.argument-parent blockquote')).toHaveText(mixed);
  await expect(page.locator('#argument-C2')).toBeVisible();
  await expect(page.getByRole('alert')).toHaveCount(0);
});
