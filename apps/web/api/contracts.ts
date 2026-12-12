import type {
  AnalysisResponse,
  ClaimResult as WireClaimResult,
  ClaimSpec as WireClaimSpec,
} from './generated/analysis_response.ts';
import { validEREAssessment } from './ere-contract.ts';
import { isOfflineSession } from './session.ts';
export type {
  Calculation,
  Observation,
  Eligibility,
  SeriesCandidate as Series,
} from './generated/analysis_response.ts';

// The view accepts the fully populated, live, single-claim subset checked below.
export type ClaimSpec = Required<WireClaimSpec>;
export type ClaimResult = WireClaimResult & {
  claim: ClaimSpec;
  reasons: NonNullable<WireClaimResult['reasons']>;
  observations: NonNullable<WireClaimResult['observations']>;
  calculation: NonNullable<WireClaimResult['calculation']> | null;
};
export type Verdict = NonNullable<ClaimResult['verdict']>;
export type LiveAnalysis = Omit<
  AnalysisResponse,
  'claim_results' | 'schema_version' | 'execution_mode' | 'warnings'
> & {
  schema_version: '0.10.0';
  execution_mode: 'live' | 'fixture';
  claim_results: ClaimResult[];
  warnings: string[];
};

const record = (v: unknown): v is Record<string, unknown> =>
  typeof v === 'object' && v !== null && !Array.isArray(v);
const string = (v: unknown): v is string => typeof v === 'string';
const strings = (v: unknown): v is string[] =>
  Array.isArray(v) && v.every(string);
const decimal = (v: unknown) => string(v) && /^-?\d+(\.\d+)?$/.test(v);
const nullableString = (v: unknown) => v === null || string(v);
const oneOf = (v: unknown, values: string[]) => string(v) && values.includes(v);
const textFields = (v: Record<string, unknown>, fields: string[]) =>
  fields.every((field) => string(v[field]));
const optionalText = (v: Record<string, unknown>, fields: string[]) =>
  fields.every((field) => v[field] === undefined || nullableString(v[field]));

function validReranking(value: unknown): boolean {
  if (value == null) return true;
  if (
    !record(value) ||
    !oneOf(value.status, [
      'applied',
      'skipped',
      'unavailable',
      'busy',
      'failed',
    ]) ||
    !string(value.policy_version) ||
    !value.policy_version.trim() ||
    !optionalText(value, ['model_version'])
  )
    return false;
  for (const key of ['original_rank', 'rank']) {
    const rank = value[key];
    if (
      typeof rank !== 'number' ||
      !Number.isInteger(rank) ||
      rank < 1 ||
      rank > 20
    )
      return false;
  }
  if (value.status === 'applied')
    return (
      string(value.model_version) &&
      value.model_version.length > 0 &&
      typeof value.score === 'number' &&
      Number.isFinite(value.score)
    );
  return value.score == null && value.rank === value.original_rank;
}

function validVerificationCheck(value: unknown): boolean {
  if (value == null) return true;
  if (
    !record(value) ||
    !oneOf(value.kind, [
      'compare',
      'cross',
      'value',
      'change',
      'range_high',
      'range_low',
    ])
  )
    return false;
  const metric = (m: unknown) =>
    record(m) &&
    strings(m.series) &&
    m.series.length > 0 &&
    m.series.length <= 4 &&
    oneOf(m.transform, ['level', 'yoy']) &&
    typeof m.magnitude === 'boolean' &&
    nullableString(m.daily);
  return (
    metric(value.left) &&
    (value.right === null || metric(value.right)) &&
    strings(value.periods) &&
    value.periods.length >= 1 &&
    value.periods.length <= 2 &&
    oneOf(value.operator, [
      'higher',
      'lower',
      'same',
      'above',
      'below',
      'equal',
      'about',
      'more',
      'less',
    ]) &&
    (value.quantity === null || decimal(value.quantity)) &&
    decimal(value.scale) &&
    oneOf(value.measure, ['absolute', 'percent', 'pp', 'percent_or_pp']) &&
    (value.direction === 1 || value.direction === -1) &&
    (value.range_ties == null || oneOf(value.range_ties, ['allowed', 'strict']))
  );
}

/** Check every field read by the view before accepting a successful HTTP response. */
export function isLiveAnalysis(value: unknown): value is LiveAnalysis {
  if (
    !record(value) ||
    value.schema_version !== '0.10.0' ||
    !(
      value.execution_mode === 'live' ||
      (isOfflineSession() && value.execution_mode === 'fixture')
    ) ||
    !string(value.analysis_id) ||
    !value.analysis_id.trim() ||
    !string(value.submitted_text) ||
    !strings(value.warnings) ||
    !optionalText(value, [
      'model_version',
      'verifier_version',
      'catalog_version',
      'snapshot_id',
    ]) ||
    !Array.isArray(value.claim_results) ||
    value.claim_results.length > 6
  )
    return false;
  const context = value.time_context;
  if (
    context != null &&
    (!record(context) ||
      !textFields(context, ['analyzed_at', 'reference_date', 'time_zone']) ||
      !/^\d{4}-\d{2}-\d{2}$/.test(String(context.reference_date)) ||
      !Number.isFinite(Date.parse(String(context.analyzed_at))) ||
      !oneOf(context.reference_source, ['submission', 'user_supplied']) ||
      context.week_starts_on !== 'Monday' ||
      context.observation_policy !== 'exact_periods')
  )
    return false;
  if (!value.claim_results.every(validClaimResult)) return false;
  if (value.argument == null)
    return (
      value.claim_results.length === 1 &&
      (value.executions == null ||
        (Array.isArray(value.executions) && value.executions.length === 0)) &&
      (value.relationships == null ||
        (Array.isArray(value.relationships) &&
          value.relationships.length === 0))
    );
  return validArgumentRecords(value);
}

function validClaimResult(result: unknown): boolean {
  if (
    !record(result) ||
    !record(result.claim) ||
    !string(result.explanation) ||
    !oneOf(result.eligibility, [
      'in_scope',
      'ambiguous',
      'out_of_scope',
      'not_verifiable',
    ]) ||
    !(
      result.verdict === null ||
      oneOf(result.verdict, ['SUPPORTED', 'REFUTED', 'INSUFFICIENT_EVIDENCE'])
    ) ||
    !Array.isArray(result.reasons) ||
    !result.reasons.every(
      (reason) => record(reason) && textFields(reason, ['code', 'message']),
    ) ||
    !Array.isArray(result.observations)
  )
    return false;
  const claim = result.claim;
  if (
    !textFields(claim, ['claim_id', 'claim_text', 'parser_version']) ||
    ![
      'metric',
      'series_id',
      'geography',
      'period_a',
      'period_b',
      'aggregation',
      'operator',
      'claimed_quantity_unit',
      'unit',
    ].every((key) => nullableString(claim[key])) ||
    !(claim.claimed_quantity === null || decimal(claim.claimed_quantity)) ||
    !strings(claim.unresolved_fields) ||
    !nullableString(claim.temporal_issue) ||
    !validVerificationCheck(claim.verification_check) ||
    !Array.isArray(claim.resolved_periods) ||
    !claim.resolved_periods.every(
      (period) =>
        record(period) &&
        textFields(period, ['expression', 'start', 'end']) &&
        /^\d{4}-\d{2}-\d{2}$/.test(String(period.start)) &&
        /^\d{4}-\d{2}-\d{2}$/.test(String(period.end)) &&
        String(period.start) <= String(period.end) &&
        oneOf(period.granularity, [
          'day',
          'month',
          'year',
          'week',
          'rolling_days',
        ]),
    ) ||
    !oneOf(claim.transformation, [
      'absolute_change',
      'relative_percent_change',
    ]) ||
    !oneOf(claim.comparison_basis, ['point', 'year_over_year'])
  )
    return false;
  for (const observation of result.observations) {
    if (
      !record(observation) ||
      !textFields(observation, [
        'observation_id',
        'series_id',
        'date',
        'units',
        'source',
        'provider',
        'acquired_at',
      ]) ||
      !(observation.value === null || decimal(observation.value)) ||
      !optionalText(observation, [
        'realtime_start',
        'realtime_end',
        'frequency',
        'seasonal_adjustment',
        'geography',
        'source_url',
        'snapshot_id',
        'vintage_date',
      ])
    )
      return false;
  }
  const ids = new Set(
    result.observations.map((observation) => observation.observation_id),
  );
  if (ids.size !== result.observations.length) return false;
  const calculation = result.calculation;
  if (
    calculation !== null &&
    (!record(calculation) ||
      !textFields(calculation, [
        'operation',
        'expression',
        'unit',
        'interpretation',
      ]) ||
      !decimal(calculation.result) ||
      !strings(calculation.evidence_ids) ||
      !calculation.evidence_ids.every((id) => ids.has(id)))
  )
    return false;
  const series = result.selected_series;
  if (
    series != null &&
    (!record(series) ||
      !textFields(series, [
        'series_id',
        'title',
        'units',
        'frequency',
        'seasonal_adjustment',
        'provider',
        'chunk_id',
        'score_type',
        'embedding_revision',
      ]) ||
      typeof series.score !== 'number' ||
      !Number.isFinite(series.score) ||
      !optionalText(series, ['source_url']))
  )
    return false;
  const grounding = result.grounding;
  if (
    grounding != null &&
    (!record(grounding) ||
      !string(grounding.version) ||
      !oneOf(grounding.implementation, ['rule_baseline', 'fixture', 'jev']))
  )
    return false;
  return validReranking(series == null ? null : series.reranking);
}

/** Validate source offsets and graph/result identity before rendering selections. */
function validArgumentRecords(value: Record<string, unknown>): boolean {
  const graph = value.argument;
  if (
    !record(graph) ||
    !oneOf(graph.schema_version, ['argument-1.0', 'argument-1.1']) ||
    graph.submitted_text !== value.submitted_text ||
    !oneOf(graph.status, [
      'complete',
      'partial',
      'no_claims',
      'overflow',
      'error',
    ]) ||
    !Array.isArray(graph.statements) ||
    graph.statements.length > 6 ||
    !Array.isArray(graph.links) ||
    graph.links.length > 12 ||
    !strings(graph.disjunction) ||
    !strings(graph.uncertainties) ||
    !record(graph.coverage) ||
    !record(graph.provenance) ||
    !Array.isArray(value.executions) ||
    !Array.isArray(value.relationships) ||
    !Array.isArray(value.claim_results)
  )
    return false;
  if (
    ['no_claims', 'overflow', 'error'].includes(String(graph.status)) &&
    (graph.statements.length || graph.links.length)
  )
    return false;
  const source = Array.from(String(value.submitted_text));
  const span = (s: unknown) =>
    record(s) &&
    string(s.text) &&
    typeof s.start === 'number' &&
    Number.isInteger(s.start) &&
    s.start >= 0 &&
    typeof s.end === 'number' &&
    Number.isInteger(s.end) &&
    s.end > s.start &&
    s.end <= source.length &&
    source.slice(s.start, s.end).join('') === s.text;
  const ids = new Set<string>();
  let previous = 0;
  for (const s of graph.statements) {
    if (
      !record(s) ||
      !span(s) ||
      !string(s.id) ||
      ids.has(s.id) ||
      (graph.schema_version === 'argument-1.0' && Number(s.start) < previous) ||
      (graph.schema_version === 'argument-1.1' &&
        (!string(s.interpretation_key) ||
          !/^[a-f0-9]{64}$/.test(s.interpretation_key))) ||
      !oneOf(s.assertion_mode, [
        'asserted',
        'hypothetical',
        'alternative',
        'uncertain',
      ]) ||
      !oneOf(s.statement_type, [
        'historical_numeric',
        'forecast',
        'non_quantitative',
        'unknown',
      ]) ||
      typeof s.negated !== 'boolean' ||
      !string(s.date_context) ||
      !string(s.subject_context)
    )
      return false;
    previous = Number(s.end);
    ids.add(s.id);
  }
  if (
    graph.schema_version === 'argument-1.1' &&
    new Set(graph.statements.map((s) => s.interpretation_key)).size !==
      graph.statements.length
  )
    return false;
  for (const s of graph.statements) {
    for (const ref of [s.date_context, s.subject_context])
      if (
        ref === s.id ||
        (!ids.has(ref) &&
          !['self', 'none', 'argument', 'unresolved'].includes(ref))
      )
        return false;
  }
  if (
    new Set(graph.disjunction).size !== graph.disjunction.length ||
    graph.disjunction.length === 1 ||
    graph.disjunction.some((id) => !ids.has(id))
  )
    return false;
  const results = new Map(
    value.claim_results.map((r) => [r.claim.claim_id, r]),
  );
  if (
    results.size !== value.claim_results.length ||
    [...results.keys()].some((id) => !ids.has(id))
  )
    return false;
  const seen = new Set<string>();
  const linked = new Set<string>();
  for (const e of value.executions) {
    if (
      !record(e) ||
      !string(e.statement_id) ||
      !ids.has(e.statement_id) ||
      seen.has(e.statement_id) ||
      !oneOf(e.status, [
        'verified',
        'needs_clarification',
        'skipped',
        'provider_error',
      ]) ||
      !string(e.reason) ||
      !nullableString(e.resolved_text) ||
      !nullableString(e.result_id) ||
      !record(e.source_context)
    )
      return false;
    seen.add(e.statement_id);
    if ((e.status === 'verified') !== (e.result_id !== null)) return false;
    if (e.result_id !== null) {
      const r = results.get(e.result_id);
      if (
        e.result_id !== e.statement_id ||
        !r ||
        r.claim.claim_text !== e.resolved_text
      )
        return false;
      linked.add(e.result_id);
    }
    for (const c of Object.values(e.source_context))
      if (
        !record(c) ||
        !span(c) ||
        !string(c.reference) ||
        (!ids.has(c.reference) && c.reference !== 'argument')
      )
        return false;
  }
  if (seen.size !== ids.size || linked.size !== results.size) return false;
  const links = new Map<string, Record<string, unknown>>();
  for (const l of graph.links) {
    if (
      !record(l) ||
      !string(l.id) ||
      links.has(l.id) ||
      !strings(l.premise_ids) ||
      !l.premise_ids.length ||
      new Set(l.premise_ids).size !== l.premise_ids.length ||
      !string(l.conclusion_id) ||
      !ids.has(l.conclusion_id) ||
      l.premise_ids.some((id) => !ids.has(id) || id === l.conclusion_id) ||
      !oneOf(l.premise_combination, ['all_of', 'any_of']) ||
      !oneOf(l.relation, ['asserted_inference', 'conditional', 'contrast']) ||
      !oneOf(l.inference_kind, ['unspecified', 'causal', 'predictive']) ||
      !oneOf(l.polarity, ['positive', 'negative']) ||
      l.assessment_status !== 'not_assessed' ||
      l.matched_rule_id !== null ||
      (l.connective !== null && !span(l.connective))
    )
      return false;
    links.set(l.id, l);
  }
  const assessed = new Set<string>();
  for (const a of value.relationships) {
    if (
      !record(a) ||
      !string(a.link_id) ||
      assessed.has(a.link_id) ||
      !links.has(a.link_id) ||
      !strings(a.required_statement_ids) ||
      !oneOf(a.gate, ['passed', 'failed', 'unresolved', 'unsupported']) ||
      !string(a.reason) ||
      a.assessment_status !== 'not_assessed' ||
      !oneOf(a.ere_status, [
        'blocked',
        'unsupported',
        'unavailable',
        'completed',
        'error',
      ])
    )
      return false;
    const l = links.get(a.link_id)!;
    const required = new Set([
      ...(l.premise_ids as string[]),
      l.conclusion_id as string,
    ]);
    if (
      a.required_statement_ids.length !== required.size ||
      new Set(a.required_statement_ids).size !== required.size ||
      a.required_statement_ids.some((id) => !required.has(id))
    )
      return false;
    if (
      a.gate === 'passed' &&
      (l.premise_combination !== 'all_of' ||
        l.relation !== 'asserted_inference' ||
        l.polarity !== 'positive' ||
        graph.uncertainties.length ||
        graph.coverage.model_assessment !== 'complete' ||
        graph.disjunction.some((id) => required.has(id)) ||
        graph.statements.some(
          (s) =>
            required.has(s.id) &&
            (s.negated ||
              s.assertion_mode !== 'asserted' ||
              s.statement_type !== 'historical_numeric' ||
              s.date_context === 'unresolved' ||
              s.subject_context === 'unresolved'),
        ))
    )
      return false;
    if (
      a.gate === 'passed' &&
      [...required].some(
        (id) =>
          results.get(id)?.verdict !== 'SUPPORTED' ||
          results.get(id)?.eligibility !== 'in_scope',
      )
    )
      return false;
    if (!validEREAssessment(a, l, value.analysis_id, results)) return false;
    assessed.add(a.link_id);
  }
  return assessed.size === links.size;
}

/** Eligibility is a reason for a non-decision, never an invented factual verdict. */
export function verdictDisplay(
  result: Pick<ClaimResult, 'eligibility' | 'verdict'>,
) {
  if (result.eligibility === 'ambiguous')
    return { label: 'Needs clarification', symbol: '?', tone: 'insufficient' };
  if (result.eligibility === 'out_of_scope')
    return { label: 'Out of scope', symbol: '○', tone: 'insufficient' };
  if (result.eligibility === 'not_verifiable')
    return { label: 'Not verifiable', symbol: '○', tone: 'insufficient' };
  switch (result.verdict) {
    case 'SUPPORTED':
      return { label: 'Supported', symbol: '✓', tone: 'supported' };
    case 'REFUTED':
      return { label: 'Refuted', symbol: '×', tone: 'refuted' };
    case 'INSUFFICIENT_EVIDENCE':
      return {
        label: 'Insufficient evidence',
        symbol: '!',
        tone: 'insufficient',
      };
    default:
      return { label: 'No verdict', symbol: '○', tone: 'insufficient' };
  }
}

export function sourceUrl(value: string | null | undefined): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === 'https:' || url.protocol === 'http:'
      ? url.href
      : null;
  } catch {
    return null;
  }
}
