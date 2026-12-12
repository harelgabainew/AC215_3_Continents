import assert from 'node:assert/strict';
import test from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  isDiscussionCapabilities,
  isDiscussionRequest,
  isDiscussionJob,
  acceptDiscussionRevision,
} from '../api/discussion-contracts.ts';
import {
  getDiscussion,
  submitDiscussion,
  cancelDiscussion,
  getDiscussionCapabilities,
} from '../api/discussion-client.ts';
import { configureApiSession, resetApiSession } from '../api/session.ts';
import { initialWorkflow, workflowReducer } from '../state/workflow.ts';
import {
  capabilities,
  discussionJob,
  discussionRequest,
  completedDiscussion,
} from './discussion-fixtures.mjs';
import { loadComponent } from './render-component.mjs';
import { ereReceipt } from './ere-fixtures.mjs';
const View = await loadComponent(
  new URL('../features/discussion/DiscussionResultView.tsx', import.meta.url),
);
const Details = await loadComponent(
  new URL('../features/discussion/DiscussionResultView.tsx', import.meta.url),
  'SourceDetails',
);
const render = (job) =>
  [
    renderToStaticMarkup(createElement(View, { job, view: 'evidence' })),
    renderToStaticMarkup(createElement(View, { job, view: 'perspectives' })),
    ...(job.result?.sources ?? []).map((record) =>
      renderToStaticMarkup(
        createElement(Details, { record, onClaim: () => {} }),
      ),
    ),
  ].join('');

test('discussion contracts preserve complete sources and accept partial facts or complete role receipts', () => {
  assert.ok(isDiscussionCapabilities(capabilities));
  assert.ok(isDiscussionRequest(discussionRequest()));
  assert.ok(isDiscussionJob(discussionJob()));
  assert.ok(isDiscussionJob(completedDiscussion()));
});
test('request validation rejects reply graph defects, excessive input, unknown fields and invalid calendars', () => {
  const mutations = [
    (r) => r.comments.push({ ...r.comments[0] }),
    (r) => (r.main_post.reply_to = 'comment_1'),
    (r) => (r.comments[0].reply_to = 'future'),
    (r) => (r.reference_date = '2026-02-30'),
    (r) => (r.time_zone = 'not/a/zone'),
    (r) => (r.main_post.text = 'a'.repeat(8001)),
    (r) => (r.owner = 'attacker'),
    (r) => (r.comments[0].author = ' '),
    (r) => (r.main_post.text = ' padded '),
  ];
  for (const mutate of mutations) {
    const r = discussionRequest();
    mutate(r);
    assert.equal(isDiscussionRequest(r), false);
  }
});
test('browser guard rejects wrong ownership, spans, factual receipts, role provenance and citation claims', () => {
  const mutations = [
    (j) => j.result.sources.pop(),
    (j) => j.result.sources.reverse(),
    (j) => (j.result.target.text = 'Changed target'),
    (j) => (j.result.sources[0].analysis.submitted_text = 'Different source'),
    (j) => j.result.sources[0].mentions[0].start++,
    (j) => (j.result.sources[0].mentions[0].attribution = 'quoted_other'),
    (j) => (j.result.sources[0].mentions[0].attributed_source_id = 'comment_1'),
    (j) => (j.result.citations[0].analysis_id = 'invented'),
    (j) =>
      (j.result.citations.find((c) => c.kind === 'claim').source_id =
        'comment_1'),
    (j) => (j.result.roles.support.evidence_revision = 'wrong'),
    (j) => j.result.roles.support.contributions.pop(),
    (j) =>
      (j.result.roles.support.contributions[1].summary.citation_ids = [
        'source:post',
      ]),
    (j) => (j.result.roles.support.summary[0].citation_ids = ['invented']),
    (j) => (j.result.roles.support.status = 'rejected'),
    (j) => (j.result.roles.arbiter.semantic_status = 'approved'),
    (j) => (j.status_url = 'https://attacker.invalid/steal'),
    (j) => (j.stages[0].id = 'unknown'),
    (j) => (j.revision = NaN),
  ];
  for (const [i, mutate] of mutations.entries()) {
    const j = completedDiscussion();
    mutate(j);
    assert.equal(isDiscussionJob(j), false, `mutation ${i}`);
  }
});

test('job receipts require all ordered stages and truthful completion and time context', () => {
  const mutations = [
    (job) => {
      job.stages = [];
    },
    (job) => {
      job.stages.pop();
    },
    (job) => {
      job.stages.reverse();
    },
    (job) => {
      job.stages.push({ ...job.stages[0] });
    },
    (job) => {
      job.stages[0].status = 'pending';
    },
    (job) => {
      job.result.sources[0].status = 'partial';
    },
    (job) => {
      job.result.sources[0].status = 'error';
    },
    (job) => {
      job.time_context.reference_date = '2026-10-19';
    },
    (job) => {
      job.time_context.time_zone = 'Asia/Jerusalem';
    },
    (job) => {
      job.time_context.reference_source = 'submission';
    },
    (job) => {
      job.time_context.week_starts_on = 'Sunday';
    },
    (job) => {
      job.time_context.observation_policy = 'nearest_period';
    },
    (job) => {
      job.time_context.analyzed_at = '2026-11-21T10:00:01Z';
    },
  ];
  for (const [index, mutate] of mutations.entries()) {
    const job = completedDiscussion();
    mutate(job);
    assert.equal(
      isDiscussionJob(job),
      false,
      `invalid completion/context ${index}`,
    );
  }
  const partial = discussionJob();
  partial.result.sources[0].status = 'partial';
  assert.ok(isDiscussionJob(partial));
  const progressive = discussionJob({ status: 'running' });
  progressive.stages.forEach((stage) => {
    stage.status = 'pending';
  });
  progressive.result.sources.forEach((source) => {
    source.status = 'pending';
  });
  assert.ok(isDiscussionJob(progressive));
  const submittedTime = discussionJob();
  submittedTime.request.reference_date = null;
  submittedTime.time_context.reference_source = 'submission';
  submittedTime.time_context.reference_date = '2026-11-21';
  assert.ok(isDiscussionJob(submittedTime));
  submittedTime.request.time_zone = 'America/Los_Angeles';
  submittedTime.time_context.time_zone = 'America/Los_Angeles';
  submittedTime.created_at = '2026-11-21T00:30:00.123456Z';
  submittedTime.time_context.analyzed_at = '2026-11-21T00:30:00.123456Z';
  assert.equal(isDiscussionJob(submittedTime), false);
  submittedTime.time_context.reference_date = '2026-11-20';
  assert.ok(isDiscussionJob(submittedTime));
  submittedTime.time_context.analyzed_at = '2026-11-20T16:30:00.123456-08:00';
  assert.ok(isDiscussionJob(submittedTime));
  submittedTime.time_context.analyzed_at = '2026-11-20T16:30:00.123457-08:00';
  assert.equal(isDiscussionJob(submittedTime), false);
  submittedTime.time_context.analyzed_at = submittedTime.created_at;
  submittedTime.time_context.reference_source = 'user_supplied';
  assert.equal(isDiscussionJob(submittedTime), false);
});
test('Unicode mention offsets are code points and unbound relationships cannot acquire attributed citations', () => {
  const j = discussionJob();
  const source = j.result.sources[1];
  source.mentions = [
    {
      id: 'comment_1:M1',
      source_id: 'comment_1',
      text: '😊',
      start: 11,
      end: 12,
      attribution: 'self',
      attributed_source_id: 'comment_1',
      endorsement: 'asserted',
      stance: 'neutral',
      binding_status: 'unmatched',
      statement_id: null,
    },
  ];
  assert.ok(isDiscussionJob(j));
  source.mentions[0].end = 13;
  assert.equal(isDiscussionJob(j), false);
  const unbound = discussionJob();
  unbound.result.sources[0].mentions[0].binding_status = 'unmatched';
  unbound.result.sources[0].mentions[0].statement_id = null;
  unbound.result.citations = unbound.result.citations.filter(
    (c) => c.kind !== 'claim',
  );
  assert.equal(isDiscussionJob(unbound), false);
  unbound.result.citations = unbound.result.citations.filter(
    (c) => c.kind !== 'relationship',
  );
  assert.ok(isDiscussionJob(unbound));
  assert.match(render(unbound), /Withheld from discussion/);
});
test('monotonic revision guard cannot install stale, changed-input or cross-job polls', () => {
  const current = discussionJob({ status: 'running', revision: 4 });
  const newer = discussionJob({ revision: 5 });
  assert.equal(acceptDiscussionRevision(current, newer), newer);
  for (const stale of [
    discussionJob({ revision: 3 }),
    discussionJob({ revision: 5, job_id: 'f'.repeat(32) }),
    discussionJob({ revision: 5, input_revision: 'f'.repeat(64) }),
  ])
    assert.equal(acceptDiscussionRevision(current, stale), current);
  assert.equal(
    acceptDiscussionRevision(
      newer,
      discussionJob({ status: 'running', revision: 6 }),
    ),
    newer,
  );
});

test('progressive source evidence advances until assembly then freezes for role generation', () => {
  const progressive = discussionJob({ status: 'running', revision: 2 });
  progressive.stages.find((stage) => stage.id === 'assemble').status =
    'pending';
  const assembled = discussionJob({ status: 'running', revision: 3 });
  assembled.result.evidence_revision = 'f'.repeat(64);
  assert.equal(acceptDiscussionRevision(progressive, assembled), assembled);
  const changedAfterAssembly = structuredClone(assembled);
  changedAfterAssembly.revision++;
  changedAfterAssembly.result.evidence_revision = 'a'.repeat(64);
  assert.equal(
    acceptDiscussionRevision(assembled, changedAfterAssembly),
    assembled,
  );
});

test('eligible ERE remains source-local context and malformed nested statistical evidence is rejected', () => {
  const job = discussionJob();
  const analysis = ereReceipt();
  const source = job.result.sources[0];
  source.source.text = analysis.submitted_text;
  job.result.target.text = analysis.submitted_text;
  source.analysis = analysis;
  source.mentions = analysis.argument.statements.map((s) => ({
    id: `post:${s.id}`,
    source_id: 'post',
    text: s.text,
    start: s.start,
    end: s.end,
    attribution: 'self',
    attributed_source_id: 'post',
    endorsement: 'asserted',
    stance: 'neutral',
    binding_status: 'bound',
    statement_id: s.id,
  }));
  for (const c of job.result.citations)
    if (c.source_id === 'post' && c.kind !== 'source')
      c.analysis_id = analysis.analysis_id;
  assert.ok(isDiscussionJob(job));
  const html = render(job);
  assert.match(html, /Predictor not retained/);
  assert.match(html, /in-sample/);
  assert.match(html, /Causation is not established/);
  analysis.relationships[0].ere_request.analysis_id = 'foreign';
  assert.equal(isDiscussionJob(job), false);
});
test('live discussion cannot use demo edit state or accept single-claim receipts', () => {
  const live = workflowReducer(initialWorkflow, {
    type: 'mode',
    mode: 'discussion_live',
  });
  assert.equal(
    workflowReducer(live, {
      type: 'demo-edit',
      analysis: { mode: 'illustrative-demo' },
    }),
    live,
  );
  assert.equal(
    workflowReducer(live, { type: 'live-result', response: {} }),
    live,
  );
  assert.equal(workflowReducer(live, { type: 'navigate', step: 2 }), live);
});
test('render retains every source, distinct facts, all relationships, unavailable synthesis and inert text', () => {
  const j = discussionJob();
  const html = render(j);
  for (const expected of [
    'The post under debate',
    'Comment author',
    'I disagree',
    'No extracted proposition',
    'Supporting case',
    'Opposing case',
    'Arbiter assessment',
    'post / L1',
    'Supported',
    'Refuted',
    'case generation is turned off',
  ])
    assert.ok(html.includes(expected), expected);
  const attack = completedDiscussion();
  attack.request.comments[0].text = '<img src=x onerror=alert(3)>';
  attack.result.roles.support.summary[0].text =
    '<script>alert(1)</script><img src=x onerror=alert(2)>';
  // The card shows the conclusion; the summary opens with the full report.
  attack.result.roles.support.conclusion[0].text =
    '<script>alert(4)</script><img src=x onerror=alert(5)>';
  const safe = render(attack);
  assert.ok(safe.includes('&lt;script&gt;'));
  assert.ok(!safe.includes('<script>'));
  assert.ok(!safe.includes('<img src=x'));
  assert.ok(
    safe.includes('AI-generated interpretation') &&
      safe.includes('not evaluated'),
  );
});
test('completed processing retains nested extraction uncertainty without changing factual verdicts', () => {
  const job = completedDiscussion();
  const source = job.result.sources[0];
  source.analysis.argument.status = 'partial';
  source.analysis.argument.uncertainties = [
    'groups:coverage',
    'model flagged incomplete/uncertain clause coverage',
  ];
  const before = structuredClone(job);
  assert.ok(isDiscussionJob(job));
  const html = render(job);
  // Every extracted claim got a check, so the card does not ask for review;
  // the uncertainty stays visible in the contribution's details.
  assert.doesNotMatch(html, /Review extraction uncertainty/);
  assert.match(html, /Verification extraction: partial/);
  assert.match(html, /model flagged incomplete\/uncertain clause coverage/);
  assert.match(html, /Source processing: completed/);
  assert.match(html, /Supported/);
  assert.match(html, /Refuted/);
  assert.deepEqual(job, before);
});
test('discussion transport uses authorized job endpoints and preserves source payloads', async (t) => {
  const j = discussionJob();
  const seen = [];
  configureApiSession({
    baseUrl: 'https://api.example.test',
    getToken: async () => 'private-test-token',
  });
  t.after(resetApiSession);
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    seen.push({ url, options });
    return new Response(
      JSON.stringify(String(url).endsWith('/capabilities') ? capabilities : j),
      { headers: { 'Content-Type': 'application/json' } },
    );
  });
  const signal = new AbortController().signal;
  await getDiscussionCapabilities(signal);
  await submitDiscussion(j.request, 'once-only', signal);
  await getDiscussion(j.job_id, signal);
  await cancelDiscussion(j.job_id, signal);
  assert.equal(seen.length, 4);
  for (const item of seen)
    assert.equal(
      item.options.headers.Authorization,
      'Bearer private-test-token',
    );
  assert.equal(seen[1].options.headers['Idempotency-Key'], 'once-only');
  assert.deepEqual(JSON.parse(seen[1].options.body), j.request);
  assert.ok(seen[3].url.endsWith(`/${j.job_id}/cancel`));
});
test('discussion client rejects a foreign job or input and never falls back after HTTP failure', async (t) => {
  const j = discussionJob();
  t.mock.method(
    globalThis,
    'fetch',
    async () => new Response(JSON.stringify(j)),
  );
  await assert.rejects(
    getDiscussion('f'.repeat(32), new AbortController().signal),
    /unexpected discussion/,
  );
  const other = discussionRequest();
  other.main_post.text = 'Another main post';
  await assert.rejects(
    submitDiscussion(other, 'other', new AbortController().signal),
    /does not match/,
  );
  t.mock.method(
    globalThis,
    'fetch',
    async () =>
      new Response('{}', { status: 429, headers: { 'Retry-After': '3' } }),
  );
  await assert.rejects(
    getDiscussion(j.job_id, new AbortController().signal),
    (e) => e.status === 429 && e.retryAfterMs === 3000,
  );
});
