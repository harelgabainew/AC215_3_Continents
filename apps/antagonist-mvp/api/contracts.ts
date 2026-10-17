/** Live subset of packages/contracts schema 0.5.0. Decimal strings stay strings. */
export type Verdict = 'SUPPORTED' | 'REFUTED' | 'INSUFFICIENT_EVIDENCE';
export type Eligibility =
  | 'in_scope'
  | 'ambiguous'
  | 'out_of_scope'
  | 'not_verifiable';

export interface ClaimSpec {
  claim_id: string;
  claim_text: string;
  metric: string | null;
  series_id: string | null;
  geography: string | null;
  period_a: string | null;
  period_b: string | null;
  aggregation: string | null;
  transformation: 'absolute_change' | 'relative_percent_change';
  comparison_basis: 'point' | 'year_over_year';
  operator: string | null;
  claimed_quantity: string | null;
  claimed_quantity_unit: string | null;
  unit: string | null;
  unresolved_fields: string[];
  parser_version: string;
}

export interface Observation {
  observation_id: string;
  series_id: string;
  date: string;
  value: string | null;
  units: string;
  source: string;
  provider: string;
  acquired_at: string;
  realtime_start?: string | null;
  realtime_end?: string | null;
  frequency?: string | null;
  seasonal_adjustment?: string | null;
  geography?: string | null;
  source_url?: string | null;
  snapshot_id?: string | null;
  vintage_date?: string | null;
}

export interface Calculation {
  operation: string;
  expression: string;
  result: string;
  unit: string;
  evidence_ids: string[];
  interpretation: string;
}

export interface Series {
  series_id: string;
  title: string;
  units: string;
  frequency: string;
  seasonal_adjustment: string;
  provider: string;
  source_url?: string | null;
  chunk_id: string;
  score: number;
  score_type: string;
  embedding_revision: string;
}

export interface ClaimResult {
  claim: ClaimSpec;
  eligibility: Eligibility;
  verdict: Verdict | null;
  reasons: { code: string; message: string }[];
  observations: Observation[];
  calculation: Calculation | null;
  explanation: string;
  selected_series?: Series | null;
  grounding?: {
    implementation: 'rule_baseline' | 'trained_model' | 'fixture';
    version: string;
  } | null;
  verdict_model?: {
    verdict: 'SUPPORTED' | 'REFUTED' | 'NO_CONCLUSION' | 'OUT_OF_SCOPE';
    model_version: string;
    mode: 'shadow';
  } | null;
}

export interface LiveAnalysis {
  schema_version: '0.5.0';
  analysis_id: string;
  execution_mode: 'live';
  submitted_text: string;
  claim_results: [ClaimResult];
  warnings: string[];
  model_version?: string | null;
  verifier_version?: string | null;
  catalog_version?: string | null;
  snapshot_id?: string | null;
}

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

/** Check every field read by the view before accepting a successful HTTP response. */
export function isLiveAnalysis(value: unknown): value is LiveAnalysis {
  if (
    !record(value) ||
    value.schema_version !== '0.5.0' ||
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
      !oneOf(grounding.implementation, [
        'rule_baseline',
        'trained_model',
        'fixture',
      ]))
  )
    return false;
  const shadow = result.verdict_model;
  return (
    shadow == null ||
    (record(shadow) &&
      shadow.mode === 'shadow' &&
      string(shadow.model_version) &&
      oneOf(shadow.verdict, [
        'SUPPORTED',
        'REFUTED',
        'NO_CONCLUSION',
        'OUT_OF_SCOPE',
      ]))
  );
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
