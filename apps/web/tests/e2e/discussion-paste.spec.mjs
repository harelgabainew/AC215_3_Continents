import { expect, test } from '@playwright/test';
import { capabilities } from '../discussion-fixtures.mjs';

async function open(page, modern = false) {
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/discussions/capabilities', (route) =>
    route.fulfill({ json: { ...capabilities, preparation_enabled: modern } }),
  );
  await page.goto('/');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  return page.locator('.discussion-import');
}
/** Capture submissions without creating a job. */
async function capture(page) {
  const sent = [];
  await page.route('**/api/v1/discussions', (route) => {
    sent.push(route.request().postDataJSON());
    return route.fulfill({
      status: 503,
      json: { detail: 'Controlled test: request captured.' },
    });
  });
  return sent;
}

test('a pasted discussion is analyzed directly as one source-owned batch', async ({
  page,
}) => {
  const sent = await capture(page);
  const form = await open(page);
  await expect(
    page.getByRole('button', { name: 'Enter separately' }),
  ).toHaveCount(0);
  await form
    .getByLabel('Paste the post and comments')
    .fill(
      'Alice: Prices rose.\nA second paragraph.\n\nBob: I disagree 😊.\n\nAlice: Why?',
    );
  await expect(form.locator('.paste-box')).toContainText('3 contributions');
  await expect(
    form.getByRole('button', { name: 'Review comments' }),
  ).toHaveCount(0);
  expect(sent).toEqual([]);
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
        author: 'Bob',
        text: 'I disagree 😊.',
        reply_to: null,
      },
      { id: 'comment_2', author: 'Alice', text: 'Why?', reply_to: null },
    ],
    reference_date: null,
    time_zone: 'UTC',
  });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

test('comments without an original post request a shared topic and keep every source', async ({
  page,
}) => {
  const sent = await capture(page);
  const form = await open(page, true);
  await form
    .getByLabel('Paste the post and comments')
    .fill('Alice: Prices rose.\n\nBob: Wages rose too.');
  await form.getByLabel('First contribution is the original post').uncheck();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: test.info().outputPath('comments-only-input.png'),
    fullPage: true,
  });
  await form.getByRole('button', { name: 'Analyze live discussion' }).click();
  await expect.poll(() => sent.length).toBe(1);
  expect(sent[0]).toMatchObject({
    schema_version: 'discussion-2.0',
    evidence_first: true,
    main_post: null,
    focus: null,
    suggest_focus: true,
    facts_only: false,
    comments: [
      { author: 'Alice', text: 'Prices rose.', reply_to: null },
      { author: 'Bob', text: 'Wages rose too.', reply_to: null },
    ],
  });
  expect(new Set(sent[0].comments.map((row) => row.id)).size).toBe(2);
  // Loading the bundled example restores its actual original post and replies.
  await form.getByRole('button', { name: 'Load example', exact: true }).click();
  await expect(
    form.getByLabel('First contribution is the original post'),
  ).toBeChecked();
  await form.getByRole('button', { name: 'Analyze live discussion' }).click();
  await expect.poll(() => sent.length).toBe(2);
  expect(sent[1]).toMatchObject({
    suggest_focus: false,
    main_post: { id: 'post', author: 'Post author' },
    focus: { source_id: 'post' },
  });
  expect(sent[1].comments).toHaveLength(4);
});

test('a discussion over the service limits is stopped in place, with the text kept', async ({
  page,
}) => {
  const sent = await capture(page);
  const form = await open(page);
  const raw = Array.from(
    { length: 7 },
    (_, i) => `Person ${i}: Comment ${i}.`,
  ).join('\n\n');
  const box = form.getByLabel('Paste the post and comments');
  await box.fill(raw);
  await form.getByRole('button', { name: 'Analyze live discussion' }).click();
  await expect(form.getByRole('alert')).toContainText(
    'This discussion has 7 contributions',
  );
  await expect(box).toHaveValue(raw);
  expect(sent).toEqual([]);
});

test('the box draws a chat while typing and never changes the text', async ({
  page,
}) => {
  const form = await open(page);
  const box = form.getByLabel('Paste the post and comments');
  const bubbles = form.locator('.chat-bubble');
  // The example discussion is there by default.
  await expect(box).toContainText('Participant D:');
  await expect(bubbles).toHaveCount(5);
  // Emptied: the placeholder is drawn as a faded chat.
  await box.fill('');
  await expect(form.locator('.paste-box.is-empty .chat-bubble')).toHaveCount(3);
  // Text without a name is one contribution with an unknown author.
  await box.fill('Just a sentence without a name.');
  await expect(bubbles).toHaveCount(1);
  await expect(form.locator('.chat-avatar')).toHaveText('?');
  await expect(form.locator('.chat-name')).toHaveCount(0);
  await box.fill('Alex: Prices rose.');
  await expect(bubbles).toHaveCount(1);
  await expect(form.locator('.chat-name')).toHaveText(['Alex:']);
  await box.press('End');
  await box.pressSequentially('\n\nSam: Not for rents.');
  await expect(bubbles).toHaveCount(2);
  await expect(box).toHaveValue('Alex: Prices rose.\n\nSam: Not for rents.');
  await expect(form.locator('.paste-box')).toContainText('2 contributions');
  // The drawn text sits exactly under the typed text.
  const [typed, drawn] = await Promise.all([
    box.evaluate((el) => {
      const s = getComputedStyle(el);
      return [s.paddingLeft, s.paddingTop, s.fontSize, s.lineHeight];
    }),
    form.locator('.chat-mirror').evaluate((el) => {
      const s = getComputedStyle(el);
      return [s.paddingLeft, s.paddingTop, s.fontSize, s.lineHeight];
    }),
  ]);
  expect(drawn).toEqual(typed);
  await page.screenshot({
    path: test.info().outputPath('paste-chat.png'),
    fullPage: true,
  });
});

test('the example is editable text and token overflow is stopped before any job', async ({
  page,
}) => {
  const sent = await capture(page);
  const form = await open(page);
  await form.getByRole('button', { name: 'Load example', exact: true }).click();
  const box = form.getByLabel('Paste the post and comments');
  await expect(box).toContainText('Participant D:');
  await expect(form.locator('.chat-bubble')).toHaveCount(5);
  await page.screenshot({
    path: test.info().outputPath('paste-input.png'),
    fullPage: true,
  });
  await box.fill(`Post author: ${'word '.repeat(241)}\n\nAlex: Fine.`);
  await form.getByRole('button', { name: 'Analyze live discussion' }).click();
  await expect(form.getByRole('alert')).toContainText('240 tokens');
  expect(sent).toEqual([]);
});
