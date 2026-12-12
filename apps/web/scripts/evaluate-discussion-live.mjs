/** Explicit local, real-provider browser evaluation. Never imported by the app or default tests. */
import { chromium } from '@playwright/test';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const repository = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  '../../..',
);
const terminal = new Set([
  'completed',
  'partial',
  'failed',
  'cancelled',
  'expired',
]);
const sha256 = (value) =>
  createHash('sha256').update(JSON.stringify(value)).digest('hex');
const save = (destination, value) =>
  writeFile(destination, `${JSON.stringify(value, null, 2)}\n`, 'utf8');

export function selectCaseInput(document, id) {
  if (!Array.isArray(document.cases))
    throw new Error('Expected a cases array.');
  const matches = document.cases.filter((item) => item.id === id);
  if (matches.length !== 1)
    throw new Error('Select exactly one existing, unique case ID.');
  // Deliberate whitelist: expectations, labels, reference outputs and prior results are never used.
  const input = matches[0].input;
  if (!input || !input.main_post || !Array.isArray(input.comments))
    throw new Error('Selected case has no discussion input.');
  const source = (item) => {
    if (
      !item ||
      !['id', 'author', 'text'].every((key) => typeof item[key] === 'string')
    )
      throw new Error('Every input source needs an ID, author and text.');
    return {
      id: item.id,
      author: item.author,
      text: item.text,
      reply_to: item.reply_to ?? null,
    };
  };
  const main_post = source(input.main_post);
  const comments = input.comments.map(source);
  const ids = new Set([main_post.id]);
  if (main_post.reply_to !== null || comments.length > 4)
    throw new Error('Invalid main post or source count.');
  for (const item of comments) {
    if (ids.has(item.id) || (item.reply_to !== null && !ids.has(item.reply_to)))
      throw new Error(
        'Source IDs must be unique and reply targets must precede the source.',
      );
    ids.add(item.id);
  }
  if (
    typeof input.time_zone !== 'string' ||
    (input.reference_date !== null &&
      input.reference_date !== undefined &&
      typeof input.reference_date !== 'string')
  )
    throw new Error('Invalid input time context.');
  return {
    main_post,
    comments,
    reference_date: input.reference_date ?? null,
    time_zone: input.time_zone,
  };
}

export function uiRequest(input) {
  const ids = Object.fromEntries([
    [input.main_post.id, 'post'],
    ...input.comments.map((source, index) => [
      source.id,
      `comment_${index + 1}`,
    ]),
  ]);
  const canonical = (source) => ({
    id: ids[source.id],
    author: source.author.trim(),
    text: source.text.trim(),
    reply_to: source.reply_to === null ? null : ids[source.reply_to],
  });
  return {
    source_id_mapping: ids,
    request: {
      schema_version: 'discussion-1.0',
      main_post: canonical(input.main_post),
      comments: input.comments.map(canonical),
      reference_date: input.reference_date,
      time_zone: input.time_zone,
    },
  };
}

export async function main(argv = process.argv.slice(2)) {
  const { values } = parseArgs({
    args: argv,
    options: {
      'allow-live': { type: 'boolean', default: false },
      help: { type: 'boolean', default: false },
      'validate-only': { type: 'boolean', default: false },
      'load-example': { type: 'boolean', default: false },
      headed: { type: 'boolean', default: false },
      case: { type: 'string' },
      'inspect-job': { type: 'string' },
      output: { type: 'string' },
      cases: {
        type: 'string',
        default: path.join(
          repository,
          'experiments/harel/ms4-discussion-synthesis-2026-11-19/inputs-v2/cases.json',
        ),
      },
      'base-url': { type: 'string', default: 'http://localhost:5176' },
      'timeout-seconds': { type: 'string', default: '1200' },
    },
  });
  if (values.help) {
    console.log(
      'Usage: node scripts/evaluate-discussion-live.mjs --allow-live --case SYNTH-001 --output NEW_DIRECTORY [--cases INPUT_JSON] [--base-url http://localhost:5176] [--timeout-seconds 1200] [--headed] [--load-example]\nUse --validate-only with --case to inspect input mapping without launching a browser or making network calls. Exactly one UI submission; no retries or intercepted responses. The separate evaluation worker must enforce the shared provider budget.',
    );
    return;
  }
  if (!values.case)
    throw new Error('--case must explicitly select one case ID.');
  if (!values['allow-live'] && !values['validate-only'])
    throw new Error('Real provider evaluation requires --allow-live.');
  const base = new URL(values['base-url']);
  if (
    !['http:', 'https:'].includes(base.protocol) ||
    !['localhost', '127.0.0.1', 'host.docker.internal'].includes(
      base.hostname,
    ) ||
    base.username ||
    base.password
  )
    throw new Error('This driver accepts local evaluation origins only.');
  const timeout = Number(values['timeout-seconds']);
  if (!Number.isInteger(timeout) || timeout < 1 || timeout > 1200)
    throw new Error('Deadline must be 1–1200 seconds.');
  const inspectJob = values['inspect-job'];
  if (inspectJob && values['load-example'])
    throw new Error('--load-example cannot inspect an existing job.');
  if (inspectJob && !/^[a-f0-9]{32}$/.test(inspectJob))
    throw new Error('--inspect-job must be an existing opaque job ID.');
  const input = selectCaseInput(
    JSON.parse(await readFile(values.cases, 'utf8')),
    values.case,
  );
  const mapped = uiRequest(input);
  if (values['validate-only']) {
    console.log(
      JSON.stringify({ case_id: values.case, input, ...mapped }, null, 2),
    );
    return;
  }
  if (!values.output)
    throw new Error('--output must name a new evidence directory.');
  const output = path.resolve(values.output);
  await mkdir(path.dirname(output), { recursive: true });
  await mkdir(output); // Refuse reuse: evidence from separate paid attempts must not be overwritten.
  const started = Date.now();
  const deadline = started + timeout * 1000;
  const manifest = {
    case_id: values.case,
    started_at: new Date(started).toISOString(),
    evidence_class: 'real-provider local browser/API/worker',
    independent_acceptance: false,
    input_path: path.resolve(values.cases),
    input_sha256: sha256(input),
    base_url: base.origin,
    deadline_seconds: timeout,
    source_id_mapping: mapped.source_id_mapping,
    submitted_count: 0,
    run_mode: inspectJob
      ? 'read-only existing job'
      : values['load-example']
        ? 'Load example then single UI submission'
        : 'single UI submission',
    job_id: inspectJob ?? null,
    final_status: null,
    budget_enforcement:
      'External evaluation worker and shared ledger; not enforced by browser driver.',
  };
  await save(path.join(output, 'input.json'), input);
  await save(path.join(output, 'manifest.json'), manifest);
  const browser = await chromium.launch({ headless: !values.headed });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    reducedMotion: 'reduce',
    locale: 'en-US',
    // The paste box submits the browser's time zone.
    timezoneId: input.time_zone,
  });
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  const pending = new Set();
  const events = [];
  let latest = null;
  let fatal = null;
  let sequence = 0;
  const deadlineTimer = setTimeout(
    () => {
      fatal = new Error(
        'Evaluation deadline reached; server work is not implicitly cancelled.',
      );
      void context.close().catch(() => {});
    },
    Math.max(1, deadline - Date.now()),
  );
  const record = (promise) => {
    pending.add(promise);
    void promise
      .catch((error) => {
        fatal = error;
      })
      .finally(() => pending.delete(promise));
  };
  page.on('pageerror', (error) => {
    fatal = new Error(`Browser error: ${error.message}`);
  });
  page.on('request', (request) => {
    const pathname = new URL(request.url()).pathname;
    if (request.method() !== 'POST' || pathname !== '/api/v1/discussions')
      return;
    manifest.submitted_count++;
    const body = request.postDataJSON();
    record(
      save(
        path.join(output, `submitted-${manifest.submitted_count}.json`),
        body,
      ),
    );
    if (inspectJob || manifest.submitted_count !== 1)
      fatal = new Error(
        'More than one submission observed; driver will not retry.',
      );
    if (sha256(body) !== sha256(mapped.request))
      fatal = new Error(
        'Actual UI request does not match the selected input mapping.',
      );
  });
  page.on('response', (response) => {
    const pathname = new URL(response.url()).pathname;
    if (!pathname.startsWith('/api/v1/discussions')) return;
    const number = ++sequence;
    record(
      (async () => {
        const body = await response.json();
        events.push({
          sequence: number,
          at: new Date().toISOString(),
          method: response.request().method(),
          path: pathname,
          status: response.status(),
        });
        await save(
          path.join(output, `response-${String(number).padStart(4, '0')}.json`),
          { status: response.status(), path: pathname, body },
        );
        if (!response.ok())
          throw new Error(
            `Discussion HTTP ${response.status()} at ${pathname}; no retry.`,
          );
        if (pathname.endsWith('/capabilities')) return;
        if (!body || !/^[a-f0-9]{32}$/.test(body.job_id))
          throw new Error('Job response has no valid job ID.');
        if (manifest.job_id && manifest.job_id !== body.job_id)
          throw new Error('Foreign job appeared in browser responses.');
        manifest.job_id = body.job_id;
        if (!latest || body.revision > latest.revision) latest = body;
        await save(path.join(output, 'latest-job.json'), latest);
        await save(path.join(output, 'manifest.json'), manifest);
      })(),
    );
  });
  try {
    // An existing job opens through its link; a new run starts at the app.
    const start = inspectJob
      ? new URL(`/app?discussion=${inspectJob}`, base)
      : base;
    await page.goto(start.href, { waitUntil: 'domcontentloaded' });
    const openApp = page.getByRole('link', { name: 'Open app', exact: true });
    if (await openApp.isVisible()) await openApp.click();
    if (!inspectJob) {
      await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
      await page
        .getByText('Discussion service enabled', { exact: true })
        .waitFor();
      // The UI has one paste box: "Name: text" per contribution, the first
      // being the main post. It cannot set reply targets or a reference date.
      const box = page.getByLabel('Paste the post and comments');
      const text = [mapped.request.main_post, ...mapped.request.comments]
        .map((source) => `${source.author}: ${source.text}`)
        .join('\n\n');
      if (values['load-example']) {
        await page
          .getByRole('button', { name: 'Load example', exact: true })
          .click();
        const actual = await box.inputValue();
        await save(path.join(output, 'loaded-example.json'), { text: actual });
        if (actual !== text)
          throw new Error(
            'Loaded example does not exactly match the selected input; nothing submitted.',
          );
      } else {
        if (
          input.reference_date !== null ||
          input.comments.some((source) => source.reply_to !== null)
        )
          throw new Error(
            'The paste box cannot set reply targets or a reference date; nothing submitted. Use --load-example or an input without them.',
          );
        await box.fill(text);
      }
      await page.screenshot({
        path: path.join(output, 'input.png'),
        fullPage: true,
        animations: 'disabled',
      });
      if (fatal) throw fatal;
      await page
        .getByRole('button', { name: 'Analyze discussion', exact: true })
        .click();
    }
    while (!latest || !terminal.has(latest.status)) {
      if (fatal) throw fatal;
      if (Date.now() >= deadline)
        throw new Error(
          '20-minute-or-shorter deadline reached; job is not retried or implicitly cancelled.',
        );
      if (await page.getByRole('alert').count())
        throw new Error(
          `UI reported: ${(await page.getByRole('alert').allTextContents()).join(' | ')}`,
        );
      await new Promise((resolve) => setTimeout(resolve, 1000));
    }
    if (fatal) throw fatal;
    if (manifest.submitted_count !== (inspectJob ? 0 : 1))
      throw new Error('Unexpected observed UI submission count.');
    await save(path.join(output, 'result.json'), latest);
    manifest.final_status = latest.status;
    // The UI shows a plain-language heading; the section records the raw status.
    await page.locator(`[data-discussion-status="${latest.status}"]`).waitFor();
    await page.screenshot({
      path: path.join(output, 'result-desktop.png'),
      fullPage: true,
      animations: 'disabled',
    });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({
      path: path.join(output, 'result-mobile.png'),
      fullPage: true,
      animations: 'disabled',
    });
    if (latest.result) {
      await page.setViewportSize({ width: 1280, height: 900 });
      await page
        .getByRole('navigation', { name: 'Discussion workflow' })
        .getByRole('button', { name: 'Perspectives', exact: true })
        .click();
      await page
        .getByRole('heading', { name: 'Compare the cases', exact: true })
        .waitFor();
      await page.screenshot({
        path: path.join(output, 'perspectives-desktop.png'),
        fullPage: true,
        animations: 'disabled',
      });
      await page.setViewportSize({ width: 390, height: 844 });
      await page.screenshot({
        path: path.join(output, 'perspectives-mobile.png'),
        fullPage: true,
        animations: 'disabled',
      });
    }
    console.log(
      JSON.stringify({
        case_id: values.case,
        job_id: latest.job_id,
        status: latest.status,
        output,
      }),
    );
  } catch (error) {
    manifest.error = error instanceof Error ? error.message : String(error);
    await page
      .screenshot({
        path: path.join(output, 'stopped.png'),
        fullPage: true,
        animations: 'disabled',
      })
      .catch(() => {});
    throw error;
  } finally {
    clearTimeout(deadlineTimer);
    await context.close();
    await Promise.allSettled(pending);
    manifest.finished_at = new Date().toISOString();
    manifest.elapsed_seconds = (Date.now() - started) / 1000;
    manifest.job_id = latest?.job_id ?? manifest.job_id;
    manifest.final_status = latest?.status ?? manifest.final_status;
    await save(
      path.join(output, 'requests.json'),
      events.sort((a, b) => a.sequence - b.sequence),
    );
    await save(path.join(output, 'manifest.json'), manifest);
    await browser.close();
  }
}

if (
  process.argv[1] &&
  import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href
)
  main().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
