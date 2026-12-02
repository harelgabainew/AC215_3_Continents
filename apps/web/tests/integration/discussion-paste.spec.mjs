import { test, expect } from '@playwright/test';

test('pasted five-source batch survives real HTTP, durable worker assembly and job restore', async ({
  page,
  request,
}) => {
  const sources = [
    ['Alex', 'UNRATE rose from January 2019 to June 2019.'],
    ['Blair', 'UNRATE rose from January 2019 to June 2019.'],
    ['Casey', 'I favor prioritizing employment.'],
    ['Alex', 'Does that establish a causal link?'],
    ['Drew', 'I disagree.'],
  ];
  await page.goto('/');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  const form = page.locator('.discussion-import');
  await form
    .getByLabel('Paste the post and comments')
    .fill(sources.map(([author, text]) => `${author}: ${text}`).join('\n\n'));
  const submission = page.waitForResponse(
    (response) =>
      response.request().method() === 'POST' &&
      response.url().endsWith('/api/v1/discussions'),
  );
  await form.getByRole('button', { name: 'Analyze live discussion' }).click();
  const response = await submission;
  expect(response.status()).toBe(202);
  const created = await response.json();
  expect(
    [created.request.main_post, ...created.request.comments].map((source) => [
      source.author,
      source.text,
    ]),
  ).toEqual(sources);
  // Finished: the checkpoint is gone and the result is shown (Perspectives
  // when cases were generated, otherwise Claims & evidence).
  await expect(
    page.getByRole('heading', {
      name: /^(What does the evidence say\?|Compare the cases)$/,
    }),
  ).toBeVisible({ timeout: 25000 });
  await expect(page.locator('.discussion-checkpoint')).toHaveCount(0);
  const finishedResponse = await request.get(
    `/api/v1/discussions/${created.job_id}`,
  );
  expect(finishedResponse.status()).toBe(200);
  const finished = await finishedResponse.json();
  expect(
    finished.result.sources.map((record) => [
      record.source.author,
      record.source.text,
    ]),
  ).toEqual(sources);
  expect(
    finished.result.sources.every((record) => record.status === 'completed'),
  ).toBe(true);
  const [post, comment] = finished.result.sources;
  expect(post.analysis.argument.statements[0].id).toBe('C1');
  expect(comment.analysis.argument.statements[0].id).toBe('C1');
  expect(post.analysis.analysis_id).not.toBe(comment.analysis.analysis_id);
  expect(
    finished.result.citations.some(
      (citation) => citation.id === 'claim:post:C1',
    ),
  ).toBe(true);
  expect(
    finished.result.citations.some(
      (citation) => citation.id === 'claim:comment_1:C1',
    ),
  ).toBe(true);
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
    path: test.info().outputPath('paste-real-http.png'),
    fullPage: true,
  });
  // Reject six sources at the actual API even if a client bypasses the UI limit.
  const tooMany = structuredClone(created.request);
  tooMany.comments.push({
    id: 'extra',
    author: 'Extra',
    text: 'No silent truncation.',
    reply_to: null,
  });
  const rejected = await request.post('/api/v1/discussions', {
    data: tooMany,
    headers: { 'Idempotency-Key': `overflow-${Date.now()}` },
  });
  expect(rejected.status()).toBe(422);
});
