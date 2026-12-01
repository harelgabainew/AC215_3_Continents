import { isPreparationResult } from './preparation.ts';
import { matchesSchema } from './schema-validation.ts';
import jobSchema from './generated/discussion-job-schema.ts';
import requestSchema from './generated/discussion-request-schema.ts';
import { isLiveAnalysis, type LiveAnalysis } from './contracts.ts';
import type { DiscussionRequest as WireRequest } from './generated/discussion_request.ts';
import type { DiscussionCapabilities as WireCapabilities } from './generated/discussion_capabilities.ts';
import type {
  DiscussionJob as WireJob,
  DiscussionResult as WireResult,
  DiscussionSourceRecord,
  DiscussionRole as WireRole,
  DiscussionNarrative,
  DiscussionCitation,
} from './generated/discussion_job.ts';

export type { DiscussionNarrative, DiscussionCitation };
export type DiscussionSource = Required<NonNullable<WireRequest['main_post']>>;
export type DiscussionRequest = Omit<
  Required<WireRequest>,
  | 'main_post'
  | 'comments'
  | 'focus'
  | 'facts_only'
  | 'context'
  | 'suggest_focus'
  | 'evidence_first'
> &
  Pick<
    WireRequest,
    'focus' | 'facts_only' | 'context' | 'suggest_focus' | 'evidence_first'
  > & {
    main_post: DiscussionSource | null;
    comments: DiscussionSource[];
  };
export type DiscussionCapabilities = Omit<
  Required<WireCapabilities>,
  'limits' | 'preparation_enabled'
> &
  Pick<WireCapabilities, 'preparation_enabled'> & {
    limits: Required<NonNullable<WireCapabilities['limits']>>;
  };
export type DiscussionRole = Omit<
  Required<WireRole>,
  'report_version' | 'headline'
> &
  Pick<WireRole, 'report_version' | 'headline'>;
export type SourceRecord = Omit<
  Required<DiscussionSourceRecord>,
  | 'analysis'
  | 'source'
  | 'classification'
  | 'mentions'
  | 'preparation'
  | 'reused_statement_ids'
> &
  Pick<DiscussionSourceRecord, 'preparation' | 'reused_statement_ids'> & {
    analysis: LiveAnalysis | null;
    source: DiscussionSource;
    classification: Required<
      NonNullable<DiscussionSourceRecord['classification']>
    >;
    mentions: Required<
      NonNullable<DiscussionSourceRecord['mentions']>[number]
    >[];
  };
export type DiscussionResult = Omit<
  Required<WireResult>,
  'sources' | 'roles' | 'case_coverage'
> &
  Pick<WireResult, 'case_coverage'> & {
    sources: SourceRecord[];
    roles: {
      support: DiscussionRole;
      oppose: DiscussionRole;
      arbiter: DiscussionRole;
    };
  };
export type DiscussionJob = Omit<
  Required<WireJob>,
  | 'request'
  | 'result'
  | 'evidence_revision'
  | 'preparation_approved'
  | 'suggested_focus'
  | 'recovery_review'
  | 'recovery_attempted'
> &
  Pick<
    WireJob,
    | 'evidence_revision'
    | 'preparation_approved'
    | 'suggested_focus'
    | 'recovery_review'
    | 'recovery_attempted'
  > & {
    request: DiscussionRequest;
    result: DiscussionResult | null;
  };
type Obj = Record<string, unknown>;
const object = (v: unknown): v is Obj =>
  typeof v === 'object' && v !== null && !Array.isArray(v);
const str = (v: unknown, min = 0, max = 16000): v is string =>
  typeof v === 'string' &&
  Array.from(v).length >= min &&
  Array.from(v).length <= max;
const strings = (v: unknown, max = 50): v is string[] =>
  Array.isArray(v) && v.length <= max && v.every((x) => str(x));
const one = (v: unknown, choices: string[]) =>
  typeof v === 'string' && choices.includes(v);
const integer = (
  v: unknown,
  min = 0,
  max = Number.MAX_SAFE_INTEGER,
): v is number =>
  typeof v === 'number' && Number.isSafeInteger(v) && v >= min && v <= max;
const nullable = (v: unknown) => v === null || str(v, 1, 300);
const keys = (v: Obj, allowed: string[], optional: string[] = []) =>
  Object.keys(v).every((k) => allowed.includes(k) || optional.includes(k)) &&
  allowed.every((k) => k in v);
const id = (v: unknown): v is string =>
  str(v) && /^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(v);
const stance = (v: unknown) =>
  one(v, ['supports', 'refutes', 'mixed', 'neutral', 'unclear']);
const kind = (v: unknown) =>
  one(v, ['descriptive', 'mixed', 'normative', 'unclear']);
const date = (v: unknown): v is string =>
  str(v) &&
  /^\d{4}-\d{2}-\d{2}$/.test(v) &&
  !v.startsWith('0000-') &&
  Number.isFinite(Date.parse(`${v}T00:00:00Z`)) &&
  new Date(`${v}T00:00:00Z`).toISOString().slice(0, 10) === v;
const instant = (v: unknown) =>
  str(v) && /(?:Z|[+-]\d{2}:\d{2})$/.test(v) && Number.isFinite(Date.parse(v));
// Date.parse retains milliseconds; preserve the serialized microseconds as well.
const instantKey = (v: string) =>
  `${Date.parse(v)}:${(v.match(/\.(\d+)(?=Z|[+-]\d{2}:\d{2}$)/)?.[1] ?? '').padEnd(6, '0').slice(3)}`;
const localDate = (value: string, timeZone: string) => {
  const parts = new Intl.DateTimeFormat('en-US-u-ca-gregory-nu-latn', {
    timeZone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(new Date(value));
  const field = (name: string) =>
    parts.find((part) => part.type === name)!.value;
  return `${field('year').padStart(4, '0')}-${field('month')}-${field('day')}`;
};
const zone = (v: unknown) => {
  try {
    if (!str(v, 1, 100)) return false;
    new Intl.DateTimeFormat('en', { timeZone: v });
    return true;
  } catch {
    return false;
  }
};

export const terminalDiscussion = (status: string) =>
  ['completed', 'partial', 'failed', 'cancelled', 'expired'].includes(status);

const sameSource = (a: DiscussionSource, b: DiscussionSource) =>
  a.id === b.id &&
  a.author === b.author &&
  a.text === b.text &&
  a.reply_to === b.reply_to;
export const sameDiscussionRequest = (
  a: DiscussionRequest,
  b: DiscussionRequest,
) =>
  a.schema_version === b.schema_version &&
  a.reference_date === b.reference_date &&
  a.time_zone === b.time_zone &&
  (a.main_post && b.main_post
    ? sameSource(a.main_post, b.main_post)
    : a.main_post === b.main_post) &&
  JSON.stringify(a.focus ?? null) === JSON.stringify(b.focus ?? null) &&
  !!a.suggest_focus === !!b.suggest_focus &&
  !!a.evidence_first === !!b.evidence_first &&
  !!a.facts_only === !!b.facts_only &&
  JSON.stringify(a.context ?? []) === JSON.stringify(b.context ?? []) &&
  a.comments.length === b.comments.length &&
  a.comments.every((source, index) => sameSource(source, b.comments[index]));

export function isDiscussionRequest(v: unknown): v is DiscussionRequest {
  if (!matchesSchema(v, requestSchema)) return false;
  if (
    !object(v) ||
    !keys(
      v,
      [
        'schema_version',
        'main_post',
        'comments',
        'reference_date',
        'time_zone',
      ],
      ['focus', 'facts_only', 'context', 'suggest_focus', 'evidence_first'],
    ) ||
    !one(v.schema_version, ['discussion-1.0', 'discussion-2.0']) ||
    !Array.isArray(v.comments) ||
    v.comments.length + (v.main_post ? 1 : 0) > 5 ||
    !(v.reference_date === null || date(v.reference_date)) ||
    !zone(v.time_zone)
  )
    return false;
  if (
    v.schema_version === 'discussion-1.0' &&
    (!v.main_post ||
      v.focus ||
      v.facts_only ||
      v.suggest_focus ||
      v.evidence_first ||
      (Array.isArray(v.context) && v.context.length))
  )
    return false;
  if (v.schema_version === 'discussion-2.0') {
    if (
      typeof v.facts_only !== 'boolean' ||
      (v.facts_only
        ? v.focus != null || v.suggest_focus
        : !v.suggest_focus && !object(v.focus))
    )
      return false;
    if (v.suggest_focus && v.focus != null) return false;
    if (
      v.focus != null &&
      (!object(v.focus) ||
        !keys(v.focus, ['text', 'source_id', 'kind']) ||
        !str(v.focus.text, 1, 8000) ||
        !kind(v.focus.kind))
    )
      return false;
  }
  const seen = new Set<string>();
  let total = 0;
  for (const [index, source] of [
    ...(v.main_post ? [v.main_post] : []),
    ...v.comments,
  ].entries()) {
    if (
      !object(source) ||
      !keys(source, ['id', 'author', 'text', 'reply_to']) ||
      !id(source.id) ||
      seen.has(source.id) ||
      !str(source.author, 1, 100) ||
      source.author !== source.author.trim() ||
      !str(source.text, 1, 8000) ||
      source.text !== source.text.trim() ||
      !(
        source.reply_to === null ||
        (index > 0 && id(source.reply_to) && seen.has(source.reply_to))
      )
    )
      return false;
    total += Array.from(source.text).length;
    seen.add(source.id);
  }
  if (!seen.size) return false;
  if (object(v.focus) && v.focus.source_id !== null) {
    const selected = [v.main_post, ...v.comments].find(
      (s) => object(s) && s.id === (v.focus as Obj).source_id,
    );
    if (!object(selected) || selected.text !== v.focus.text) return false;
  }
  if (
    v.context !== undefined &&
    (!Array.isArray(v.context) ||
      v.context.length > 40 ||
      !v.context.every(
        (c) =>
          object(c) && seen.has(String(c.source_id)) && str(c.text, 1, 8000),
      ))
  )
    return false;
  return total <= 16000;
}

export function isDiscussionCapabilities(
  v: unknown,
): v is DiscussionCapabilities {
  return (
    object(v) &&
    keys(
      v,
      ['schema_version', 'enabled', 'synthesis_enabled', 'limits', 'reason'],
      ['preparation_enabled'],
    ) &&
    v.schema_version === 'discussion-1.0' &&
    typeof v.enabled === 'boolean' &&
    typeof v.synthesis_enabled === 'boolean' &&
    (v.preparation_enabled === undefined ||
      typeof v.preparation_enabled === 'boolean') &&
    nullable(v.reason) &&
    object(v.limits) &&
    keys(v.limits, [
      'max_sources',
      'max_source_characters',
      'max_total_characters',
      'max_source_tokens',
      'max_total_tokens',
    ]) &&
    integer(v.limits.max_sources, 1, 5) &&
    integer(v.limits.max_source_characters, 1, 8000) &&
    integer(v.limits.max_total_characters, 1, 16000) &&
    integer(v.limits.max_source_tokens, 1, 240) &&
    integer(v.limits.max_total_tokens, 1, 600)
  );
}

function sourceRecord(v: unknown, sources: Set<string>): v is SourceRecord {
  if (
    !object(v) ||
    !keys(
      v,
      [
        'source',
        'classification',
        'mentions',
        'analysis',
        'status',
        'error_code',
      ],
      ['preparation', 'reused_statement_ids'],
    ) ||
    !object(v.source) ||
    !id(v.source.id) ||
    !str(v.source.text) ||
    !one(v.status, ['pending', 'completed', 'partial', 'error']) ||
    !nullable(v.error_code) ||
    !object(v.classification)
  )
    return false;
  if (
    v.preparation != null &&
    (!isPreparationResult(v.preparation) ||
      v.preparation.request.source.id !== v.source.id ||
      v.preparation.request.source.text !== v.source.text)
  )
    return false;
  if (
    v.reused_statement_ids !== undefined &&
    !strings(v.reused_statement_ids, 6)
  )
    return false;
  const c = v.classification;
  if (
    !keys(c, [
      'status',
      'stance',
      'relevance',
      'content_types',
      'inflammatory_present',
      'target_kind',
      'uncertainties',
    ]) ||
    !one(c.status, ['complete', 'partial', 'unavailable']) ||
    !stance(c.stance) ||
    !one(c.relevance, ['relevant', 'irrelevant', 'unclear']) ||
    !Array.isArray(c.content_types) ||
    c.content_types.length > 5 ||
    !c.content_types.every((x) =>
      one(x, [
        'argument',
        'factual_assertion',
        'opinion',
        'question',
        'reaction',
      ]),
    ) ||
    !(
      c.inflammatory_present === null ||
      typeof c.inflammatory_present === 'boolean'
    ) ||
    !kind(c.target_kind) ||
    !strings(c.uncertainties, 30)
  )
    return false;
  if (
    v.analysis !== null &&
    (!isLiveAnalysis(v.analysis) || v.analysis.submitted_text !== v.source.text)
  )
    return false;
  if (!Array.isArray(v.mentions) || v.mentions.length > 36) return false;
  const analysis = v.analysis as LiveAnalysis | null;
  for (const m of v.mentions) {
    if (
      !object(m) ||
      !keys(m, [
        'id',
        'source_id',
        'text',
        'start',
        'end',
        'attribution',
        'attributed_source_id',
        'endorsement',
        'stance',
        'binding_status',
        'statement_id',
      ]) ||
      !str(m.id, 1, 100) ||
      m.source_id !== v.source.id ||
      !str(m.text, 1, 8000) ||
      !integer(m.start) ||
      !integer(m.end, m.start + 1, Array.from(v.source.text).length) ||
      Array.from(v.source.text).slice(m.start, m.end).join('') !== m.text ||
      !one(m.attribution, ['self', 'quoted_other', 'unclear']) ||
      !(
        m.attributed_source_id === null ||
        (id(m.attributed_source_id) && sources.has(m.attributed_source_id))
      ) ||
      !one(m.endorsement, ['asserted', 'rejected', 'reported', 'unclear']) ||
      !stance(m.stance) ||
      !one(m.binding_status, [
        'bound',
        'unmatched',
        'withheld',
        'not_attempted',
      ]) ||
      !nullable(m.statement_id) ||
      (m.binding_status === 'bound') !== (m.statement_id !== null)
    )
      return false;
    if (m.binding_status === 'bound') {
      const node = analysis?.argument?.statements.find(
        (s) => s.id === m.statement_id,
      );
      if (
        !node ||
        node.text !== m.text ||
        node.start !== m.start ||
        node.end !== m.end ||
        m.attribution !== 'self' ||
        m.attributed_source_id !== v.source.id ||
        m.endorsement !== 'asserted'
      )
        return false;
    }
  }
  return true;
}

function result(v: unknown, request: DiscussionRequest): v is DiscussionResult {
  if (
    !object(v) ||
    !keys(
      v,
      [
        'schema_version',
        'target',
        'sources',
        'citations',
        'roles',
        'evidence_revision',
        'warnings',
      ],
      ['facts_only', 'case_coverage'],
    ) ||
    v.schema_version !== request.schema_version ||
    !str(v.evidence_revision, 1, 100) ||
    !strings(v.warnings) ||
    !Array.isArray(v.sources) ||
    v.sources.length !==
      request.comments!.length + (request.main_post ? 1 : 0) ||
    !object(v.target) ||
    !keys(v.target, ['source_id', 'author', 'text', 'kind']) ||
    (request.schema_version === 'discussion-1.0' &&
      (v.target.source_id !== request.main_post?.id ||
        v.target.author !== request.main_post?.author ||
        v.target.text !== request.main_post?.text)) ||
    (request.schema_version === 'discussion-2.0' &&
      (v.facts_only !== request.facts_only ||
        v.target.source_id !== (request.focus?.source_id ?? null) ||
        v.target.author !==
          ([
            ...(request.main_post ? [request.main_post] : []),
            ...request.comments!,
          ].find((s) => s.id === request.focus?.source_id)?.author ?? null) ||
        v.target.text !==
          (request.focus?.text ??
            'Factual review of the supplied conversation'))) ||
    !kind(v.target.kind)
  )
    return false;
  const originals = [
    ...(request.main_post ? [request.main_post] : []),
    ...request.comments!,
  ];
  const sources = new Set(originals.map((s) => s.id));
  const by = new Map<string, SourceRecord>();
  const mentions = new Set<string>();
  for (const [i, s] of v.sources.entries()) {
    if (!sourceRecord(s, sources) || !sameSource(s.source, originals[i]))
      return false;
    by.set(s.source.id, s);
    for (const m of s.mentions ?? []) {
      if (mentions.has(m.id)) return false;
      mentions.add(m.id);
    }
  }
  if (!Array.isArray(v.citations) || v.citations.length > 100) return false;
  const registry = new Map<string, Obj>();
  for (const c of v.citations) {
    if (
      !object(c) ||
      !keys(c, [
        'id',
        'kind',
        'source_id',
        'analysis_id',
        'statement_id',
        'relationship_id',
        'label',
      ]) ||
      !str(c.id, 1, 160) ||
      registry.has(c.id) ||
      !id(c.source_id) ||
      !by.has(c.source_id) ||
      !one(c.kind, ['source', 'claim', 'relationship']) ||
      !str(c.label, 1, 300) ||
      !nullable(c.analysis_id) ||
      !nullable(c.statement_id) ||
      !nullable(c.relationship_id)
    )
      return false;
    const s = by.get(c.source_id)!;
    const a = s.analysis;
    if (c.kind === 'source') {
      if (
        c.analysis_id !== null ||
        c.statement_id !== null ||
        c.relationship_id !== null
      )
        return false;
    } else if (!a || c.analysis_id !== a.analysis_id) return false;
    else if (c.kind === 'claim') {
      if (
        c.relationship_id !== null ||
        !(s.mentions ?? []).some(
          (m) =>
            m.binding_status === 'bound' && m.statement_id === c.statement_id,
        )
      )
        return false;
    } else if (
      c.statement_id !== null ||
      !(a.relationships ?? []).some(
        (r) =>
          r.link_id === c.relationship_id &&
          r.required_statement_ids.every((id) =>
            s.mentions.some(
              (m) => m.binding_status === 'bound' && m.statement_id === id,
            ),
          ),
      )
    )
      return false;
    registry.set(c.id, c);
  }
  if (v.case_coverage != null) {
    const coverage = v.case_coverage;
    if (
      !object(coverage) ||
      coverage.evidence_revision !== v.evidence_revision ||
      !Array.isArray(coverage.memberships) ||
      coverage.memberships.length !== sources.size ||
      new Set(coverage.memberships.map((m) => (object(m) ? m.source_id : null)))
        .size !== sources.size ||
      !coverage.memberships.every(
        (m) => object(m) && sources.has(m.source_id as string),
      ) ||
      !Array.isArray(coverage.metrics) ||
      !coverage.metrics.every(
        (m) =>
          object(m) &&
          Array.isArray(m.member_ids) &&
          Array.isArray(m.population_ids) &&
          new Set(m.member_ids).size === m.member_ids.length &&
          new Set(m.population_ids).size === m.population_ids.length &&
          m.numerator === m.member_ids.length &&
          m.denominator === m.population_ids.length &&
          m.member_ids.every((id) =>
            (m.population_ids as unknown[]).includes(id),
          ),
      )
    )
      return false;
  }
  if (!object(v.roles) || !keys(v.roles, ['support', 'oppose', 'arbiter']))
    return false;
  const narrative = (n: unknown, owner?: string) =>
    object(n) &&
    keys(n, ['text', 'citation_ids']) &&
    str(n.text, 1, 2400) &&
    strings(n.citation_ids, 64) &&
    n.citation_ids.length > 0 &&
    new Set(n.citation_ids).size === n.citation_ids.length &&
    n.citation_ids.every(
      (cid) =>
        registry.has(cid) && (!owner || registry.get(cid)!.source_id === owner),
    );
  for (const name of ['support', 'oppose', 'arbiter']) {
    const role = v.roles[name];
    if (
      !object(role) ||
      !keys(
        role,
        [
          'status',
          'role',
          'summary',
          'contributions',
          'conclusion',
          'model',
          'prompt_version',
          'error_code',
          'evidence_revision',
          'input_tokens',
          'output_tokens',
          'semantic_status',
        ],
        ['report_version', 'headline'],
      ) ||
      role.role !== name ||
      !one(role.status, ['pending', 'completed', 'rejected', 'unavailable']) ||
      !Array.isArray(role.summary) ||
      role.summary.length > 12 ||
      !Array.isArray(role.conclusion) ||
      role.conclusion.length > 12 ||
      !Array.isArray(role.contributions) ||
      role.contributions.length > 5 ||
      !nullable(role.model) ||
      !nullable(role.prompt_version) ||
      !nullable(role.error_code) ||
      !nullable(role.evidence_revision) ||
      !integer(role.input_tokens) ||
      !integer(role.output_tokens) ||
      role.semantic_status !== 'not_evaluated'
    )
      return false;
    if (role.status !== 'completed') {
      if (
        role.summary.length ||
        role.conclusion.length ||
        role.contributions.length ||
        role.headline != null
      )
        return false;
      continue;
    }
    if (
      !role.model ||
      !role.prompt_version ||
      role.error_code !== null ||
      role.evidence_revision !== v.evidence_revision ||
      !role.summary.length ||
      !role.conclusion.length ||
      !role.summary.every((n) => narrative(n)) ||
      !role.conclusion.every((n) => narrative(n)) ||
      (role.headline != null && !narrative(role.headline)) ||
      (role.report_version === 'case-3' && !role.headline) ||
      (role.report_version === 'case-2' || role.report_version === 'case-3'
        ? !v.case_coverage ||
          role.summary.length !== 1 ||
          role.conclusion.length !== 1 ||
          role.contributions.length !== 0
        : role.contributions.length !== sources.size)
    )
      return false;
    const contributionIds = new Set<string>();
    for (const c of role.contributions) {
      if (
        !object(c) ||
        !keys(c, ['source_id', 'summary', 'assessment']) ||
        !id(c.source_id) ||
        !sources.has(c.source_id) ||
        contributionIds.has(c.source_id) ||
        !narrative(c.summary, c.source_id) ||
        !narrative(c.assessment, c.source_id)
      )
        return false;
      contributionIds.add(c.source_id);
    }
  }
  return true;
}

export function isDiscussionJob(v: unknown): v is DiscussionJob {
  if (!matchesSchema(v, jobSchema)) return false;
  if (
    !object(v) ||
    !keys(
      v,
      [
        'schema_version',
        'job_id',
        'input_revision',
        'revision',
        'status',
        'created_at',
        'updated_at',
        'expires_at',
        'deadline_at',
        'time_context',
        'request',
        'stages',
        'result',
        'error_code',
        'warnings',
        'status_url',
      ],
      [
        'evidence_revision',
        'preparation_approved',
        'suggested_focus',
        'recovery_review',
        'recovery_attempted',
      ],
    ) ||
    !one(v.schema_version, ['discussion-1.0', 'discussion-2.0']) ||
    !str(v.job_id) ||
    !/^[a-f0-9]{32}$/.test(v.job_id) ||
    !str(v.input_revision) ||
    !/^[a-f0-9]{64}$/.test(v.input_revision) ||
    !integer(v.revision, 1) ||
    !one(v.status, [
      'queued',
      'running',
      'waiting',
      'completed',
      'partial',
      'failed',
      'cancel_requested',
      'cancelled',
      'expired',
    ]) ||
    ![v.created_at, v.updated_at, v.expires_at, v.deadline_at].every(instant) ||
    !nullable(v.error_code) ||
    !strings(v.warnings) ||
    v.status_url !== `/api/v1/discussions/${v.job_id}` ||
    !isDiscussionRequest(v.request) ||
    !object(v.time_context)
  )
    return false;
  const t = v.time_context;
  if (
    !keys(t, [
      'analyzed_at',
      'reference_date',
      'time_zone',
      'reference_source',
      'week_starts_on',
      'observation_policy',
    ]) ||
    !instant(t.analyzed_at) ||
    instantKey(t.analyzed_at as string) !==
      instantKey(v.created_at as string) ||
    !date(t.reference_date) ||
    t.time_zone !== v.request.time_zone ||
    t.reference_source !==
      (v.request.reference_date === null ? 'submission' : 'user_supplied') ||
    t.week_starts_on !== 'Monday' ||
    t.observation_policy !== 'exact_periods' ||
    (v.request.reference_date !== null &&
      t.reference_date !== v.request.reference_date) ||
    (v.request.reference_date === null &&
      t.reference_date !==
        localDate(t.analyzed_at as string, v.request.time_zone))
  )
    return false;
  const items = [
    ...(v.request.main_post ? [v.request.main_post] : []),
    ...v.request.comments,
  ];
  const modern = v.schema_version === 'discussion-2.0';
  if (
    v.schema_version !== v.request.schema_version ||
    (modern &&
      (!integer(v.evidence_revision) ||
        typeof v.preparation_approved !== 'boolean'))
  )
    return false;
  const evidenceFirst = !!v.request.evidence_first;
  const expectedStages = [
    ...(modern && v.request.suggest_focus ? ['focus'] : []),
    ...items.flatMap((s) => [
      `classify:${s.id}`,
      `${modern && !evidenceFirst ? 'prepare' : 'verify'}:${s.id}`,
    ]),
    ...(modern && !v.request.evidence_first
      ? items.map((s) => `verify:${s.id}`)
      : []),
    'assemble',
    ...(modern && v.request.facts_only ? [] : ['support', 'oppose', 'arbiter']),
  ];
  if (!Array.isArray(v.stages) || v.stages.length !== expectedStages.length)
    return false;
  for (const [index, s] of v.stages.entries()) {
    if (
      !object(s) ||
      !keys(s, ['id', 'status', 'attempts', 'error_code']) ||
      s.id !== expectedStages[index] ||
      !one(s.status, [
        'pending',
        'running',
        'completed',
        'failed',
        'skipped',
        'uncertain',
      ]) ||
      !integer(s.attempts) ||
      !nullable(s.error_code)
    )
      return false;
  }
  const resultRequest =
    v.request.evidence_first &&
    v.request.suggest_focus &&
    object(v.suggested_focus)
      ? {
          ...v.request,
          suggest_focus: false,
          focus: v.suggested_focus as unknown as NonNullable<
            DiscussionRequest['focus']
          >,
        }
      : v.request;
  if (v.result !== null && !result(v.result, resultRequest)) return false;
  if (object(v.result) && Array.isArray(v.result.sources)) {
    for (const s of v.result.sources) {
      const p = s.preparation;
      if (
        p &&
        (p.id !== `discussion:${v.job_id}:${v.input_revision}:${s.source.id}` ||
          p.request.reference_date !== t.reference_date ||
          p.request.time_zone !== t.time_zone)
      )
        return false;
      if (
        (s.reused_statement_ids ?? []).some(
          (id: string) =>
            !s.analysis?.claim_results.some(
              (r: { claim: { claim_id: string } }) => r.claim.claim_id === id,
            ),
        )
      )
        return false;
    }
    if (v.result.target?.source_id === null && v.result.target?.author !== null)
      return false;
  }
  if (
    v.status === 'completed' &&
    (!object(v.result) ||
      !v.stages.every((stage) => stage.status === 'completed') ||
      !Array.isArray(v.result.sources) ||
      !v.result.sources.every(
        (source) => object(source) && source.status === 'completed',
      ) ||
      !object(v.result.roles) ||
      (!v.request.facts_only &&
        !Object.values(v.result.roles).every(
          (r) => object(r) && r.status === 'completed',
        )))
  )
    return false;
  return true;
}

/** A delayed poll cannot overwrite a newer receipt, another submission or frozen input. */
export function acceptDiscussionRevision(
  current: DiscussionJob | null,
  next: DiscussionJob,
): DiscussionJob {
  if (!current) return next;
  if (
    current.job_id !== next.job_id ||
    current.input_revision !== next.input_revision ||
    next.revision <= current.revision ||
    current.time_context.reference_date !== next.time_context.reference_date ||
    current.time_context.time_zone !== next.time_context.time_zone ||
    ((current.evidence_revision ?? 0) === (next.evidence_revision ?? 0) &&
      current.stages.some(
        (stage) => stage.id === 'assemble' && stage.status === 'completed',
      ) &&
      current.result !== null &&
      next.result !== null &&
      current.result.evidence_revision !== next.result.evidence_revision) ||
    !sameDiscussionRequest(current.request, next.request)
  )
    return current;
  if (
    (next.evidence_revision ?? 0) <= (current.evidence_revision ?? 0) &&
    terminalDiscussion(current.status) &&
    !terminalDiscussion(next.status)
  )
    return current;
  return next;
}
