import { expect, test } from '@playwright/test';
import { capabilities } from '../discussion-fixtures.mjs';

async function open(page) {
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/discussions/capabilities', (route) =>
    route.fulfill({ json: capabilities }),
  );
  await page.goto('/');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  return page.locator('.discussion-import');
}
const confirm = (form) =>
  form.getByRole('checkbox', {
    name: 'I reviewed the main post, authors and comment boundaries.',
  });

test('paste is default, review makes no requests and submit sends one source-owned batch', async ({
  page,
}) => {
  const sent = [];
  await page.route('**/api/v1/discussions', (route) => {
    sent.push(route.request().postDataJSON());
    return route.fulfill({
      status: 503,
      json: { detail: 'Controlled test: request captured.' },
    });
  });
  const form = await open(page);
  await expect(
    page.getByRole('button', { name: 'Paste a discussion', exact: true }),
  ).toHaveAttribute('aria-pressed', 'true');
  await form
    .getByLabel('Paste the post and comments')
    .fill(
      'Alice: Prices rose.\nA second paragraph.\n\nBob: I disagree 😊.\n\nAlice: Why?',
    );
  await form.getByRole('button', { name: 'Review comments' }).click();
  await expect(
    form.getByRole('region', { name: 'Contribution 1', exact: true }),
  ).toBeVisible();
  await expect(form.getByLabel('Contribution 1 text')).toHaveValue(
    'Prices rose.\nA second paragraph.',
  );
  await expect(form.getByLabel('Contribution 3 author')).toHaveValue('Alice');
  expect(sent).toEqual([]);
  await expect(
    form.getByRole('button', { name: 'Analyze live discussion' }),
  ).toBeDisabled();
  await form.getByText('Reference date and time zone', { exact: true }).click();
  await form
    .getByLabel('Original discussion date (optional)')
    .fill('2026-11-30');
  await form.getByLabel('Named time zone').fill('UTC');
  await confirm(form).check();
  await form.getByLabel('Contribution 2 author').fill('Bobby');
  await expect(confirm(form)).not.toBeChecked();
  await confirm(form).check();
  await page.screenshot({
    path: test.info().outputPath('paste-reviewed.png'),
    fullPage: true,
  });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await form.getByRole('button', { name: 'Analyze live discussion' }).click();
  await expect.poll(() => sent.length).toBe(1);
  expect(sent[0]).toEqual({
    schema_version: 'discussion-1.0',
    main_post: {
      id: 'post',
      author: 'Alice',
      text: 'Prices rose.\nA second paragraph.',
      reply_to: null,
    },
    comments: [
      {
        id: 'comment_1',
        author: 'Bobby',
        text: 'I disagree 😊.',
        reply_to: null,
      },
      { id: 'comment_2', author: 'Alice', text: 'Why?', reply_to: null },
    ],
    reference_date: '2026-11-30',
    time_zone: 'UTC',
  });
});

test('oversized discussion keeps every contribution and requires explicit selection', async ({
  page,
}) => {
  const form = await open(page);
  const raw = Array.from(
    { length: 7 },
    (_, i) => `Person ${i}: Comment ${i}.`,
  ).join('\n\n');
  await form.getByLabel('Paste the post and comments').fill(raw);
  await form.getByRole('button', { name: 'Review comments' }).click();
  await expect(form.getByRole('status')).toContainText('7 of 7');
  await confirm(form).check();
  await expect(
    form.getByRole('button', { name: 'Analyze live discussion' }),
  ).toBeDisabled();
  await form
    .getByRole('checkbox', { name: 'Include contribution 6', exact: true })
    .uncheck();
  await form
    .getByRole('checkbox', { name: 'Include contribution 7', exact: true })
    .uncheck();
  await expect(
    form.getByRole('region', { name: /^Contribution / }),
  ).toHaveCount(7);
  await expect(form.getByRole('status')).toContainText('5 of 7');
  await form
    .getByRole('region', { name: 'Contribution 3', exact: true })
    .getByRole('radio')
    .check();
  await confirm(form).check();
  await expect(
    form.getByRole('button', { name: 'Analyze live discussion' }),
  ).toBeEnabled();
  await form.getByText('Original pasted text', { exact: true }).click();
  await expect(form.locator('pre')).toHaveText(raw);
  await page.screenshot({
    path: test.info().outputPath('paste-selection.png'),
    fullPage: true,
  });
});

test('split, merge, reply correction and draft switching are editable without submission', async ({
  page,
}) => {
  const form = await open(page);
  await form
    .getByLabel('Paste the post and comments')
    .fill('Alice: Post.\nBob: First. Second.\nCam: Reply.');
  await page.getByRole('button', { name: 'Enter separately' }).click();
  await page
    .getByLabel('Main post text', { exact: true })
    .fill('Separate draft.');
  await page
    .getByRole('button', { name: 'Paste a discussion', exact: true })
    .click();
  await expect(form.getByLabel('Paste the post and comments')).toHaveValue(
    'Alice: Post.\nBob: First. Second.\nCam: Reply.',
  );
  await form.getByRole('button', { name: 'Review comments' }).click();
  const second = form.getByRole('region', {
    name: 'Contribution 2',
    exact: true,
  });
  await second
    .getByText('Adjust boundaries and replies', { exact: true })
    .click();
  await form.getByLabel('Contribution 2 text').focus();
  await page.keyboard.press('Home');
  for (let i = 0; i < 7; i++) await page.keyboard.press('ArrowRight');
  await second.getByRole('button', { name: 'Split at cursor' }).click();
  await expect(form.getByLabel('Contribution 3 text')).toHaveValue('Second.');
  await second.getByRole('button', { name: 'Merge with next' }).click();
  await expect(form.getByLabel('Contribution 2 text')).toHaveValue(
    'First.\n\nSecond.',
  );
  await form.getByLabel('Contribution 2 author').fill('Bob');
  const third = form.getByRole('region', {
    name: 'Contribution 3',
    exact: true,
  });
  await third
    .getByText('Adjust boundaries and replies', { exact: true })
    .click();
  await form.getByLabel('Contribution 3 replies to').selectOption('comment_1');
  await form
    .getByRole('checkbox', { name: 'Include contribution 2', exact: true })
    .uncheck();
  await expect(form.getByRole('alert')).toContainText('Replies must point');
  await form.getByLabel('Contribution 3 replies to').selectOption('post');
  await confirm(form).check();
  await expect(
    form.getByRole('button', { name: 'Analyze live discussion' }),
  ).toBeEnabled();
  await page.getByRole('button', { name: 'Enter separately' }).click();
  await expect(page.getByLabel('Main post text', { exact: true })).toHaveValue(
    'Separate draft.',
  );
});

test('example is an editable paste and token overflow is stopped before any job', async ({
  page,
}) => {
  const form = await open(page);
  let jobs = 0;
  page.on('request', (request) => {
    if (request.method() === 'POST' && request.url().endsWith('/discussions'))
      jobs++;
  });
  await form.getByRole('button', { name: 'Load example', exact: true }).click();
  await expect(form.getByLabel('Paste the post and comments')).toContainText(
    'Participant D:',
  );
  await page.screenshot({
    path: test.info().outputPath('paste-input.png'),
    fullPage: true,
  });
  await form.getByRole('button', { name: 'Review comments' }).click();
  await expect(form.getByRole('status')).toContainText('5 of 5');
  await form.getByLabel('Contribution 1 text').fill('word '.repeat(241));
  await expect(form.getByRole('alert')).toContainText('240 tokens');
  await confirm(form).check();
  await expect(
    form.getByRole('button', { name: 'Analyze live discussion' }),
  ).toBeDisabled();
  expect(jobs).toBe(0);
});
