import type {
  AnalysisResponse,
  ClaimResult as WireClaimResult,
  ClaimSpec as WireClaimSpec,
} from './generated/analysis_response.ts';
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
export type LiveAnalysis = AnalysisResponse & {
  schema_version: '0.8.0';
  execution_mode: 'live';
  claim_results: [ClaimResult];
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
    !oneOf(value.kind, ['compare', 'cross', 'value', 'change'])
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
    (value.direction === 1 || value.direction === -1)
  );
}

/** Check every field read by the view before accepting a successful HTTP response. */
export function isLiveAnalysis(value: unknown): value is LiveAnalysis {
  if (
    !record(value) ||
    value.schema_version !== '0.8.0' ||
    value.execution_mode !== 'live' ||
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
    value.claim_results.length !== 1
  )
    return false;
  const result = value.claim_results[0];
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
      !oneOf(grounding.implementation, ['rule_baseline', 'fixture']))
  )
    return false;
  return validReranking(series == null ? null : series.reranking);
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
