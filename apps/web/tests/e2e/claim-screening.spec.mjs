import { test, expect } from '@playwright/test';
import { receipt, REFERENCE_CLAIM } from '../live-fixtures.mjs';
import { CHECKPOINT_CAPTIONS } from '../../features/workspace/checkpoint/captions.ts';

// The claim-screening loading scene in the real Single claim submission flow.
async function open(page, claim = REFERENCE_CLAIM) {
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.goto('/app');
  await expect(
    page.getByText('Live analysis ready', { exact: true }),
  ).toBeVisible();
  await page.locator('#live-claim').fill(claim);
}

/** Hold /analyze until the returned function is called. */
async function holdAnalysis(page) {
  const release = Promise.withResolvers();
  await page.route('**/api/v1/analyze', async (route) => {
    await release.promise;
    await route
      .fulfill({ json: receipt({}, route.request().postDataJSON().text) })
      .catch(() => {});
  });
  return release.resolve;
}

const submit = (page) =>
  page.getByRole('button', { name: 'Analyze claim', exact: true }).click();
const scene = (page) => page.locator('.live-pending .checkpoint');
const caption = (page) => page.locator('.checkpoint-caption');

test('a pending claim goes through screening, then results replace it', async ({
  page,
}) => {
  const release = await holdAnalysis(page);
  await open(page);
  await submit(page);
  await expect(scene(page)).toBeVisible();
  await expect(page.locator('.checkpoint-card-text')).toHaveText(
    REFERENCE_CLAIM,
  );
  await expect(page.locator('output.checkpoint-status')).toHaveText(
    'Analyzing your claim',
  );
  await expect(caption(page)).toHaveText(CHECKPOINT_CAPTIONS[0]);
  await expect(page.locator('.checkpoint-layer')).toHaveCount(2);
  for (const layer of await page.locator('.checkpoint-layer').all())
    await expect(layer).toHaveAttribute('aria-hidden', 'true');
  release();
  const results = page.getByRole('heading', {
    name: 'What does the evidence say?',
  });
  await expect(results).toBeVisible();
  await expect(results).toBeFocused();
  await expect(scene(page)).toHaveCount(0);
});

test.describe('with motion', () => {
  test.use({ reducedMotion: 'no-preference' });

  test('a fast result does not wait for the entrance animation', async ({
    page,
  }) => {
    await page.route('**/api/v1/analyze', (route) =>
      route.fulfill({ json: receipt({}, REFERENCE_CLAIM) }),
    );
    await open(page);
    const started = Date.now();
    await submit(page);
    await expect(
      page.getByRole('heading', { name: 'What does the evidence say?' }),
    ).toBeVisible();
    // The entrance alone lasts 3 s; results must not wait for it.
    expect(Date.now() - started).toBeLessThan(2500);
    await expect(scene(page)).toHaveCount(0);
  });

  test('results take over with a short view transition that cleans up', async ({
    page,
  }) => {
    await page.addInitScript(() => {
      const start = document.startViewTransition?.bind(document);
      if (start)
        document.startViewTransition = (update) =>
          (window.__handoff = start(update));
    });
    const release = await holdAnalysis(page);
    await open(page);
    await submit(page);
    await expect(scene(page)).toBeVisible();
    release();
    await page.waitForFunction(() => window.__handoff);
    // Results are in the DOM as soon as the update runs, before the animation ends.
    await page.evaluate(() => window.__handoff.updateCallbackDone);
    await expect(
      page.getByRole('heading', { name: 'What does the evidence say?' }),
    ).toBeAttached();
    await page.evaluate(() => window.__handoff.finished);
    await expect(page.locator('html')).not.toHaveClass(/cp-handoff/);
    await expect(scene(page)).toHaveCount(0);
    await expect(
      page.getByRole('heading', { name: 'What does the evidence say?' }),
    ).toBeFocused();
  });

  test('captions rotate without immediate repeats', async ({ page }) => {
    await page.clock.install();
    await holdAnalysis(page);
    await open(page);
    await submit(page);
    await expect(caption(page)).toHaveText(CHECKPOINT_CAPTIONS[0]);
    let previous = CHECKPOINT_CAPTIONS[0];
    for (let i = 0; i < 4; i++) {
      await page.clock.fastForward(6000);
      await expect(caption(page)).not.toHaveText(previous);
      const current = await caption(page).innerText();
      expect(CHECKPOINT_CAPTIONS).toContain(current);
      previous = current;
    }
    await expect(page.locator('output.checkpoint-status')).toHaveText(
      'Analyzing your claim',
    );
  });
});

test('reduced motion keeps one caption and a static scene', async ({
  page,
}) => {
  await page.clock.install();
  await holdAnalysis(page);
  await open(page);
  await submit(page);
  await expect(scene(page)).toBeVisible();
  await page.clock.fastForward(20_000);
  await expect(caption(page)).toHaveText(CHECKPOINT_CAPTIONS[0]);
  expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
});

test('a failure keeps retry, and retry restarts screening with the same claim', async ({
  page,
}) => {
  await page.route('**/api/v1/analyze', (route) =>
    route.fulfill({ status: 503, json: {} }),
  );
  await open(page);
  await submit(page);
  await expect(
    page.getByRole('heading', { name: 'The analysis did not finish' }),
  ).toBeVisible();
  await expect(scene(page)).toHaveCount(0);
  await expect(page.locator('.live-pending blockquote')).toHaveText(
    REFERENCE_CLAIM,
  );
  await page.unrouteAll({ behavior: 'ignoreErrors' });
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await holdAnalysis(page);
  await page.getByRole('button', { name: 'Try again', exact: true }).click();
  await expect(scene(page)).toBeVisible();
  await expect(page.locator('.checkpoint-card-text')).toHaveText(
    REFERENCE_CLAIM,
  );
  await page
    .getByRole('button', { name: 'Cancel calculations', exact: true })
    .click();
  await expect(scene(page)).toHaveCount(0);
  await expect(page.locator('#live-claim')).toHaveValue(REFERENCE_CLAIM);
});

test('a resubmitted claim replaces the previous one on the card', async ({
  page,
}) => {
  await holdAnalysis(page);
  await open(page);
  await submit(page);
  await expect(page.locator('.checkpoint-card-text')).toHaveText(
    REFERENCE_CLAIM,
  );
  await page
    .getByRole('button', { name: 'Cancel calculations', exact: true })
    .click();
  const next = 'Real GDP fell from 2019 to 2020.';
  await page.locator('#live-claim').fill(next);
  await submit(page);
  await expect(page.locator('.checkpoint-card-text')).toHaveText(next);
  await expect(scene(page)).toHaveCount(1);
});

test('a long claim stays inside a fixed-size card', async ({ page }) => {
  const long = Array.from(
    { length: 40 },
    (_, i) => `Clause ${i + 1} adds another condition to this argument.`,
  ).join(' ');
  await holdAnalysis(page);
  await open(page, long);
  await submit(page);
  const card = page.locator('.checkpoint-card');
  await expect(card).toBeVisible();
  const stage = await page.locator('.checkpoint-stage').boundingBox();
  const box = await card.boundingBox();
  // The card keeps its 110 / 300 share of the stage height.
  expect(Math.abs(box.height / stage.height - 110 / 300)).toBeLessThan(0.01);
  const clipped = await page
    .locator('.checkpoint-card-text')
    .evaluate((el) => el.scrollHeight > el.clientHeight);
  expect(clipped).toBe(true);
  const frame = await page.locator('.checkpoint-frame').boundingBox();
  expect(frame.width).toBeLessThanOrEqual(page.viewportSize().width);
});
