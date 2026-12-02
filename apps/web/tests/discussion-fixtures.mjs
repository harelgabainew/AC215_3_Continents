import { readFileSync } from 'node:fs';
// Frozen ARG-006 receipt copied from tests/fixtures/jev/responses.json for the
// self-contained browser image. The source receipt and provider scope are unchanged.
const recording = JSON.parse(
  readFileSync(new URL('./discussion-recording.json', import.meta.url), 'utf8'),
);
export const capabilities = {
  schema_version: 'discussion-1.0',
  enabled: true,
  synthesis_enabled: false,
  limits: {
    max_sources: 5,
    max_source_characters: 8000,
    max_total_characters: 16000,
    max_source_tokens: 240,
    max_total_tokens: 600,
  },
  reason: null,
};
export function discussionRequest() {
  return {
    schema_version: 'discussion-1.0',
    main_post: {
      id: 'post',
      author: 'Post author',
      text: recording.submitted_text,
      reply_to: null,
    },
    comments: [
      {
        id: 'comment_1',
        author: 'Comment author',
        text: 'I disagree 😊.',
        reply_to: 'post',
      },
    ],
    reference_date: '2026-10-18',
    time_zone: 'UTC',
  };
}
export function role(name, status = 'unavailable') {
  return {
    status,
    role: name,
    summary: [],
    contributions: [],
    conclusion: [],
    model: null,
    prompt_version: null,
    error_code: status === 'unavailable' ? 'synthesis_disabled' : null,
    evidence_revision: null,
    input_tokens: 0,
    output_tokens: 0,
    semantic_status: 'not_evaluated',
  };
}
export function classification() {
  return {
    status: 'complete',
    stance: 'neutral',
    relevance: 'relevant',
    content_types: ['reaction'],
    inflammatory_present: false,
    target_kind: 'descriptive',
    uncertainties: [],
  };
}
export function discussionJob(overrides = {}) {
  const request = discussionRequest();
  const analysis = structuredClone(recording);
  analysis.schema_version = '0.10.0';
  const sources = request.main_post
    ? [request.main_post, ...request.comments]
    : [];
  const records = sources.map((source, index) => ({
    source,
    classification: {
      ...classification(),
      ...(index === 0
        ? { content_types: ['argument', 'factual_assertion'] }
        : {}),
    },
    mentions:
      index === 0
        ? analysis.argument.statements.map((s) => ({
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
          }))
        : [],
    analysis: index === 0 ? analysis : null,
    status: 'completed',
    error_code: null,
  }));
  const citations = sources.map((s) => ({
    id: `source:${s.id}`,
    kind: 'source',
    source_id: s.id,
    analysis_id: null,
    statement_id: null,
    relationship_id: null,
    label: `Original source ${s.id}`,
  }));
  for (const m of records[0].mentions)
    citations.push({
      id: `claim:post:${m.statement_id}`,
      kind: 'claim',
      source_id: 'post',
      analysis_id: analysis.analysis_id,
      statement_id: m.statement_id,
      relationship_id: null,
      label: `post / ${m.statement_id} factual evidence`,
    });
  for (const r of analysis.relationships)
    citations.push({
      id: `relationship:post:${r.link_id}`,
      kind: 'relationship',
      source_id: 'post',
      analysis_id: analysis.analysis_id,
      statement_id: null,
      relationship_id: r.link_id,
      label: `post / ${r.link_id} relationship`,
    });
  return {
    schema_version: 'discussion-1.0',
    job_id: 'a'.repeat(32),
    input_revision: 'b'.repeat(64),
    revision: 3,
    status: 'partial',
    created_at: '2026-11-21T10:00:00Z',
    updated_at: '2026-11-21T10:00:05Z',
    expires_at: '2026-11-22T10:00:00Z',
    deadline_at: '2026-11-21T11:00:00Z',
    time_context: {
      analyzed_at: '2026-11-21T10:00:00Z',
      reference_date: request.reference_date,
      time_zone: request.time_zone,
      reference_source: 'user_supplied',
      week_starts_on: 'Monday',
      observation_policy: 'exact_periods',
    },
    request,
    stages: sources
      .flatMap((s) => [
        {
          id: `classify:${s.id}`,
          status: 'completed',
          attempts: 1,
          error_code: null,
        },
        {
          id: `verify:${s.id}`,
          status: 'completed',
          attempts: 1,
          error_code: null,
        },
      ])
      .concat([
        { id: 'assemble', status: 'completed', attempts: 1, error_code: null },
        {
          id: 'support',
          status: 'skipped',
          attempts: 0,
          error_code: 'synthesis_disabled',
        },
        {
          id: 'oppose',
          status: 'skipped',
          attempts: 0,
          error_code: 'synthesis_disabled',
        },
        {
          id: 'arbiter',
          status: 'skipped',
          attempts: 0,
          error_code: 'synthesis_disabled',
        },
      ]),
    result: {
      schema_version: 'discussion-1.0',
      target: {
        source_id: 'post',
        author: request.main_post.author,
        text: request.main_post.text,
        kind: 'descriptive',
      },
      sources: records,
      citations,
      roles: {
        support: role('support'),
        oppose: role('oppose'),
        arbiter: role('arbiter'),
      },
      evidence_revision: 'e'.repeat(64),
      warnings: [
        'Synthetic recorded-provider fixture; no live provider called.',
      ],
    },
    error_code: null,
    warnings: [],
    status_url: `/api/v1/discussions/${'a'.repeat(32)}`,
    ...overrides,
  };
}
export function completedDiscussion() {
  const job = discussionJob();
  job.status = 'completed';
  job.revision = 4;
  for (const name of ['support', 'oppose', 'arbiter']) {
    const narrative = (sourceId) => ({
      text: `The participant's assertion in ${sourceId} is reported separately from verified evidence.`,
      citation_ids: [`source:${sourceId}`],
    });
    job.result.roles[name] = {
      ...role(name, 'completed'),
      summary: [narrative('post')],
      contributions: job.result.sources.map((s) => ({
        source_id: s.source.id,
        summary: narrative(s.source.id),
        assessment: narrative(s.source.id),
      })),
      conclusion: [
        {
          text: 'Factual results do not establish the asserted inference.',
          citation_ids: ['claim:post:C1'],
        },
      ],
      model: 'synthetic-model',
      prompt_version: 'fixture-v1',
      evidence_revision: job.result.evidence_revision,
      input_tokens: 100,
      output_tokens: 80,
    };
  }
  job.stages = job.stages.map((s) => ({
    ...s,
    status: 'completed',
    attempts: 1,
    error_code: null,
  }));
  return job;
}

/** A discussion as the paste box holds it: "Name: text" per contribution. */
export const asText = (request) =>
  [request.main_post, ...request.comments]
    .map((s) => `${s.author}: ${s.text}`)
    .join('\n\n');
/** What the paste box submits for the fixture: no reply target or date set. */
export function pastedRequest() {
  const request = discussionRequest();
  return {
    ...request,
    comments: request.comments.map((c) => ({ ...c, reply_to: null })),
    reference_date: null,
  };
}
/** A fixture job as the server creates it from the pasted request. */
export function asPasted(job) {
  const copy = structuredClone(job);
  const request = pastedRequest();
  copy.request = request;
  copy.time_context = {
    ...copy.time_context,
    reference_date: copy.time_context.analyzed_at.slice(0, 10),
    reference_source: 'submission',
  };
  const sources = new Map(
    [request.main_post, ...request.comments].map((s) => [s.id, s]),
  );
  for (const record of copy.result?.sources ?? [])
    record.source = sources.get(record.source.id);
  return copy;
}
