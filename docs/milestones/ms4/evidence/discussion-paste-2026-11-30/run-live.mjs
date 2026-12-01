// Explicit one-job, local provider check. Not part of default tests or the app.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { access, readFile, mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

if (!process.argv.includes('--allow-live')) throw new Error('Use --allow-live to authorize one provider-backed job.');
const root = fileURLToPath(new URL('../../../../../', import.meta.url));
const { chromium } = createRequire(import.meta.url)(path.join(root, 'apps/web/node_modules/@playwright/test'));
const outputIndex = process.argv.indexOf('--output');
const output = outputIndex >= 0
  ? path.resolve(process.argv[outputIndex + 1])
  : fileURLToPath(new URL('./live/', import.meta.url));
let recorded = false;
try { await access(path.join(output, 'manifest.json')); recorded = true; } catch (error) { if (error.code !== 'ENOENT') throw error; }
if (recorded) throw new Error('An accepted job is already recorded here. Choose a new --output directory; do not overwrite evidence or duplicate the paid run.');
await mkdir(output, { recursive: true });
const save = (name, data) => writeFile(path.join(output, name), JSON.stringify(data, null, 2) + '\n', 'utf8');
const example = JSON.parse(await readFile(path.join(root, 'apps/web/features/input/discussion-example.json'), 'utf8'));
const expected = structuredClone(example);
expected.comments.forEach((source) => { source.reply_to = null; });
const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, timezoneId: 'UTC' });
const page = await context.newPage();
let posts = 0;
page.on('request', (request) => {
  if (request.method() === 'POST' && request.url().endsWith('/api/v1/discussions')) posts++;
});
const started = new Date().toISOString();
try {
  await page.goto('http://127.0.0.1:5175/');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  await page.getByText('Live discussion service enabled', { exact: true }).waitFor();
  const form = page.locator('.discussion-import');
  await form.getByRole('button', { name: 'Load example', exact: true }).click();
  await page.screenshot({ path: path.join(output, 'paste-input.png'), fullPage: true });
  await form.getByRole('button', { name: 'Review comments', exact: true }).click();
  assert.equal(await form.getByRole('region', { name: /^Contribution / }).count(), 5);
  const sources = [expected.main_post, ...expected.comments];
  for (const [index, source] of sources.entries()) {
    assert.equal(await form.getByLabel(`Contribution ${index + 1} text`, { exact: true }).inputValue(), source.text);
    assert.equal(await form.getByLabel(`Contribution ${index + 1} author`, { exact: true }).inputValue(), source.author);
  }
  assert.equal(posts, 0);
  await form.getByRole('checkbox', { name: 'I reviewed the main post, authors and comment boundaries.' }).check();
  await page.screenshot({ path: path.join(output, 'paste-review.png'), fullPage: true });
  const submission = page.waitForResponse((response) => response.request().method() === 'POST' && response.url().endsWith('/api/v1/discussions'));
  await form.getByRole('button', { name: 'Analyze live discussion', exact: true }).click();
  const response = await submission;
  await save('submission.json', { status: response.status(), request: response.request().postDataJSON(), body: await response.json() });
  assert.equal(response.status(), 202);
  assert.deepEqual(response.request().postDataJSON(), expected);
  let job = await response.json();
  const manifest = { started, job_id: job.job_id, source_count: 5, provider_mode: 'Existing local live Jev/RAG/FRED/Vertex configuration; no provider mocks', expected_request: expected };
  await save('manifest.json', manifest);
  console.log(`Created one job ${job.job_id}; all five authors and texts match the reviewed paste.`);
  const terminal = new Set(['completed', 'partial', 'failed', 'cancelled', 'expired']);
  const deadline = Date.now() + 20 * 60 * 1000;
  let previous = '';
  while (!terminal.has(job.status)) {
    if (Date.now() > deadline) throw new Error('Observation deadline reached; job was not retried or cancelled.');
    await new Promise((resolve) => setTimeout(resolve, 2500));
    const polled = await context.request.get(`http://127.0.0.1:5175/api/v1/discussions/${job.job_id}`);
    assert.equal(polled.status(), 200);
    job = await polled.json();
    await save('latest-job.json', job);
    const progress = `${job.status}: ${job.stages.filter((stage) => stage.status === 'completed').length}/${job.stages.length} stages completed`;
    if (progress !== previous) { console.log(progress); previous = progress; }
  }
  await save('latest-job.json', job);
  const received = job.result?.sources.map((record) => record.source);
  assert.deepEqual(received, sources);
  assert.equal(posts, 1);
  await page.screenshot({ path: path.join(output, 'live-result.png'), fullPage: true });
  const summary = { ...manifest, finished: new Date().toISOString(), status: job.status, posts, exact_source_roundtrip: true, sources: job.result.sources.map((record) => ({ id: record.source.id, status: record.status, classification: record.classification, error_code: record.error_code, verifications: record.analysis?.verifications, mentions: record.mentions })), roles: Object.fromEntries(Object.entries(job.result.roles).map(([key, role]) => [key, { status: role.status, error_code: role.error_code, model: role.model }])), usage: job.usage, warnings: job.result.warnings };
  await save('summary.json', summary);
  console.log(JSON.stringify({ status: job.status, posts, exact_source_roundtrip: true, sources: summary.sources.map((source) => ({ id: source.id, status: source.status })), roles: summary.roles }));
} finally { await browser.close(); }
