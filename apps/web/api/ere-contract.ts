import { validModelAssessment } from './ere-model-contract.ts';
// Runtime checks for contextual diagnostics. No statistics or verdicts are computed here.
type RecordValue = Record<string, unknown>;
const record = (v: unknown): v is RecordValue =>
  typeof v === 'object' && v !== null && !Array.isArray(v);
const text = (v: unknown): v is string => typeof v === 'string';
const match = (v: unknown, pattern: RegExp): v is string =>
  text(v) && pattern.test(v);
const identifier = (v: unknown) =>
  match(v, /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$/);
const variable = (v: unknown) => match(v, /^[a-z][a-z0-9_]{0,63}$/);
const seriesId = (v: unknown) => match(v, /^[A-Za-z0-9_]{1,80}$/);
const digest = (v: unknown) => match(v, /^[0-9a-f]{64}$/);
const estimate = (v: unknown): v is string =>
  match(v, /^-?\d+(\.\d+)?$/) && v.length <= 128;
const integer = (v: unknown, min: number, max: number): v is number =>
  typeof v === 'number' && Number.isInteger(v) && v >= min && v <= max;
const message = (v: unknown): v is string =>
  text(v) && v.length > 0 && v.length <= 2000;
const keys = (v: RecordValue, names: string[]) =>
  Object.keys(v).every((key) => names.includes(key));
const metric = (v: unknown): v is RecordValue =>
  record(v) &&
  keys(v, ['series_id', 'transform']) &&
  seriesId(v.series_id) &&
  ['level', 'monthly_percentage_change', 'yoy'].includes(String(v.transform));
const sameMetric = (a: RecordValue, b: RecordValue) =>
  a.series_id === b.series_id && a.transform === b.transform;
const metricKey = (v: RecordValue) =>
  `${String(v.series_id)}:${String(v.transform)}`;

function date(v: unknown): v is string {
  if (!match(v, /^\d{4}-\d{2}-\d{2}$/) || v.slice(0, 4) === '0000')
    return false;
  const parsed = new Date(`${v}T00:00:00Z`);
  return (
    Number.isFinite(parsed.valueOf()) && parsed.toISOString().slice(0, 10) === v
  );
}
function window(v: unknown): v is RecordValue & { start: string; end: string } {
  return (
    record(v) &&
    date(v.start) &&
    date(v.end) &&
    v.start.endsWith('-01') &&
    v.end.endsWith('-01') &&
    v.start <= v.end
  );
}
const monthNumber = (v: string) =>
  Number(v.slice(0, 4)) * 12 + Number(v.slice(5, 7));

/** Compare validated decimal strings exactly, including beyond Number precision. */
function compareDecimal(a: string, b: string): number {
  const places = Math.max(
    a.split('.')[1]?.length ?? 0,
    b.split('.')[1]?.length ?? 0,
  );
  const scaled = (v: string) => {
    const [whole, fraction = ''] = v.split('.');
    return BigInt(`${whole}${fraction.padEnd(places, '0')}`);
  };
  const left = scaled(a);
  const right = scaled(b);
  return left < right ? -1 : left > right ? 1 : 0;
}

function selection(v: unknown): v is RecordValue {
  if (
    !record(v) ||
    !keys(v, [
      'profile_id',
      'run_id',
      'snapshot_id',
      'report_sha256',
      'data_vintage',
      'method_version',
      'target',
      'predictor',
      'target_variable',
      'predictor_variable',
      'sample',
      'selected_lags',
      'predictor_retained',
      'controls',
      'retained_predictors',
      'selection_history',
      'bic',
      'evaluation_mode',
      'causal_status',
      'direction_status',
      'uncertainty_status',
      'context_only',
      'limitations',
    ]) ||
    !identifier(v.profile_id) ||
    !identifier(v.method_version) ||
    ![v.run_id, v.snapshot_id, v.report_sha256].every(digest) ||
    !date(v.data_vintage) ||
    !metric(v.target) ||
    !metric(v.predictor) ||
    !variable(v.target_variable) ||
    !variable(v.predictor_variable) ||
    !window(v.sample) ||
    !keys(v.sample, ['start', 'end', 'nobs']) ||
    !integer(v.sample.nobs, 1, 10000) ||
    monthNumber(v.sample.end) - monthNumber(v.sample.start) + 1 !==
      v.sample.nobs ||
    v.data_vintage < v.sample.end ||
    !integer(v.selected_lags, 1, 6) ||
    typeof v.predictor_retained !== 'boolean' ||
    !estimate(v.bic) ||
    !Array.isArray(v.controls) ||
    v.controls.length > 30 ||
    !Array.isArray(v.retained_predictors) ||
    v.retained_predictors.length > 31 ||
    !v.retained_predictors.every(variable) ||
    !Array.isArray(v.selection_history) ||
    v.selection_history.length < 1 ||
    v.selection_history.length > 32 ||
    v.evaluation_mode !== 'in_sample' ||
    v.causal_status !== 'not_established' ||
    v.direction_status !== 'not_assessed' ||
    v.uncertainty_status !== 'not_evaluated' ||
    v.context_only !== true ||
    !Array.isArray(v.limitations) ||
    v.limitations.length < 1 ||
    v.limitations.length > 20 ||
    !v.limitations.every(message)
  )
    return false;
  const names = [v.target_variable, v.predictor_variable];
  const metrics = [metricKey(v.target), metricKey(v.predictor)];
  for (const control of v.controls) {
    if (
      !record(control) ||
      !keys(control, ['variable', 'metric']) ||
      !variable(control.variable) ||
      !metric(control.metric)
    )
      return false;
    names.push(control.variable);
    metrics.push(metricKey(control.metric));
  }
  if (
    new Set(names).size !== names.length ||
    new Set(metrics).size !== metrics.length
  )
    return false;
  const candidates = new Set(names.slice(1));
  const retained = new Set(v.retained_predictors);
  if (
    retained.size !== v.retained_predictors.length ||
    [...retained].some((name) => !candidates.has(name)) ||
    v.predictor_retained !== retained.has(v.predictor_variable)
  )
    return false;
  const removed = new Set();
  let previous: string | null = null;
  for (const [index, step] of v.selection_history.entries()) {
    if (
      !record(step) ||
      !keys(step, ['removed', 'bic', 'nobs']) ||
      !variable(step.removed) ||
      !estimate(step.bic) ||
      step.nobs !== v.sample.nobs
    )
      return false;
    if (index === 0) {
      if (step.removed !== 'start') return false;
    } else {
      if (
        !candidates.has(step.removed) ||
        retained.has(step.removed) ||
        removed.has(step.removed) ||
        compareDecimal(step.bic, previous!) >= 0
      )
        return false;
      removed.add(step.removed);
    }
    previous = step.bic;
  }
  return (
    removed.size === candidates.size - retained.size &&
    compareDecimal(previous!, v.bic) === 0
  );
}

const refs = [
  'analysis_id',
  'link_id',
  'premise_statement_id',
  'conclusion_statement_id',
];
function references(v: RecordValue) {
  return (
    refs.every((key) => identifier(v[key])) &&
    v.premise_statement_id !== v.conclusion_statement_id
  );
}

function mappedWindow(
  premise: unknown,
  conclusion: unknown,
): { start: string; end: string } | null {
  if (
    !record(premise) ||
    !record(conclusion) ||
    !record(premise.claim) ||
    !record(conclusion.claim)
  )
    return null;
  for (const [claim, series] of [
    [premise.claim, 'CPIAUCSL'],
    [conclusion.claim, 'UNRATE'],
  ] as const)
    if (
      (claim.series_id != null && claim.series_id !== series) ||
      !Array.isArray(claim.unresolved_fields) ||
      claim.unresolved_fields.length ||
      claim.temporal_issue != null
    )
      return null;
  const p = premise.claim.verification_check;
  const c = conclusion.claim.verification_check;
  const check = (v: unknown, series: string) => {
    if (!record(v) || !record(v.left)) return false;
    return (
      Array.isArray(v.left.series) &&
      v.left.series.length === 1 &&
      v.left.series[0] === series &&
      v.left.transform === 'level' &&
      v.left.magnitude === false &&
      v.left.daily === null &&
      v.right === null &&
      estimate(v.scale) &&
      compareDecimal(v.scale, '1') === 0 &&
      Array.isArray(v.periods) &&
      v.periods.length === 2 &&
      v.periods.every((period) => text(period) && date(`${period}-01`)) &&
      v.periods[0] < v.periods[1]
    );
  };
  if (
    !check(p, 'CPIAUCSL') ||
    !check(c, 'UNRATE') ||
    !record(p) ||
    !record(c) ||
    p.kind !== 'change' ||
    p.measure !== 'percent' ||
    c.kind !== 'compare' ||
    !Array.isArray(p.periods) ||
    !Array.isArray(c.periods) ||
    monthNumber(p.periods[1]) - monthNumber(p.periods[0]) !== 1
  )
    return null;
  const months = [...p.periods, ...c.periods].sort((a, b) =>
    String(a).localeCompare(String(b)),
  );
  return { start: `${months[0]}-01`, end: `${months.at(-1)}-01` };
}

function mappedHistoricalSeries(result: unknown, id: unknown) {
  if (!record(result) || !record(result.claim)) return null;
  const claim = result.claim;
  const check = claim.verification_check;
  if (
    claim.claim_id !== id ||
    claim.temporal_issue != null ||
    !Array.isArray(claim.unresolved_fields) ||
    claim.unresolved_fields.length ||
    !record(check) ||
    check.right != null ||
    !record(check.left) ||
    !Array.isArray(check.left.series) ||
    check.left.series.length !== 1
  )
    return null;
  const [series] = check.left.series;
  return seriesId(series) &&
    (claim.series_id == null || claim.series_id === series)
    ? series
    : null;
}

function validHistoricalFit(fit: unknown, request: RecordValue) {
  if (
    !record(fit) ||
    !keys(fit, [
      'method_version',
      'sample',
      'frequency',
      'data_vintage',
      'selected_lags',
      'claim_predictor_retained',
      'retained_predictors',
      'variables',
      'adf',
      'evaluation_mode',
      'causal_status',
    ]) ||
    !identifier(fit.method_version) ||
    fit.evaluation_mode !== 'in_sample' ||
    fit.causal_status !== 'not_established' ||
    !window(fit.sample) ||
    !keys(fit.sample, ['start', 'end', 'nobs']) ||
    fit.sample.start < '2000-01-01' ||
    !date(fit.data_vintage) ||
    fit.data_vintage < fit.sample.end ||
    !integer(fit.sample.nobs, 1, 10000) ||
    !integer(fit.selected_lags, 1, 6) ||
    typeof fit.claim_predictor_retained !== 'boolean' ||
    !Array.isArray(fit.variables) ||
    fit.variables.length < 2 ||
    fit.variables.length > 7 ||
    !Array.isArray(fit.adf) ||
    fit.adf.length !== fit.variables.length ||
    !Array.isArray(fit.retained_predictors)
  )
    return false;
  const step =
    fit.frequency === 'MS'
      ? 1
      : fit.frequency === 'QS'
        ? 3
        : fit.frequency === 'YS'
          ? 12
          : 0;
  const start = monthNumber(fit.sample.start);
  const end = monthNumber(fit.sample.end);
  if (
    !step ||
    (start - 1) % step ||
    (end - 1) % step ||
    (end - start) / step + 1 !== fit.sample.nobs
  )
    return false;
  const names = new Set<string>();
  const series = new Set<string>();
  for (const [index, row] of fit.variables.entries()) {
    const adf = fit.adf[index];
    if (
      !record(row) ||
      !keys(row, ['variable', 'series_id', 'native_frequency', 'stock_flow']) ||
      !variable(row.variable) ||
      !seriesId(row.series_id) ||
      !['D', 'W', 'BW', 'M', 'Q', 'SA', 'A'].includes(
        String(row.native_frequency),
      ) ||
      (row.stock_flow !== 'stock' && row.stock_flow !== 'flow') ||
      names.has(row.variable) ||
      series.has(row.series_id) ||
      (index === 0 &&
        (row.variable !== 'target' || row.series_id !== request.target)) ||
      (index === 1 &&
        (row.variable !== 'predictor' ||
          row.series_id !== request.predictor)) ||
      !record(adf) ||
      !keys(adf, ['variable', 'transformation']) ||
      adf.variable !== row.variable ||
      ![
        'level',
        'monthly_percentage_change',
        'period_percentage_change',
      ].includes(String(adf.transformation))
    )
      return false;
    names.add(row.variable);
    series.add(row.series_id);
  }
  const retained = new Set(fit.retained_predictors);
  return (
    retained.size === fit.retained_predictors.length &&
    fit.retained_predictors.every(
      (name) => name !== 'target' && names.has(name),
    ) &&
    retained.has('predictor') === fit.claim_predictor_retained
  );
}

function validHistoricalAssessment(
  assessment: RecordValue,
  link: RecordValue,
  analysisId: unknown,
  results: Map<string, RecordValue>,
): boolean {
  const live = assessment.ere_live;
  if (!record(live) || !keys(live, ['request', 'response'])) return false;
  const { request, response } = live;
  if (
    assessment.gate !== 'passed' ||
    assessment.ere_request != null ||
    assessment.ere_response != null ||
    !record(request) ||
    !keys(request, [...refs, 'target', 'predictor']) ||
    !references(request) ||
    request.analysis_id !== analysisId ||
    request.link_id !== link.id ||
    !Array.isArray(link.premise_ids) ||
    link.premise_ids.length !== 1 ||
    request.premise_statement_id !== link.premise_ids[0] ||
    request.conclusion_statement_id !== link.conclusion_id ||
    link.inference_kind === 'predictive' ||
    !seriesId(request.target) ||
    !seriesId(request.predictor) ||
    request.target === request.predictor ||
    request.target !==
      mappedHistoricalSeries(
        results.get(String(request.conclusion_statement_id)),
        request.conclusion_statement_id,
      ) ||
    request.predictor !==
      mappedHistoricalSeries(
        results.get(String(request.premise_statement_id)),
        request.premise_statement_id,
      ) ||
    !record(response) ||
    !keys(response, ['status', 'code', 'message', 'result']) ||
    !['unsupported', 'unavailable', 'completed', 'error'].includes(
      String(response.status),
    ) ||
    response.status !== assessment.ere_status ||
    !variable(response.code) ||
    response.code !== assessment.ere_code ||
    !message(response.message) ||
    response.message !== assessment.ere_message
  )
    return false;
  return response.status === 'completed'
    ? validHistoricalFit(response.result, request)
    : response.result == null;
}

/** Reject diagnostic envelopes that disagree with factual gates or mapped checks. */
export function validEREAssessment(
  assessment: RecordValue,
  link: RecordValue,
  analysisId: unknown,
  results: Map<string, RecordValue>,
): boolean {
  const {
    ere_status: status,
    ere_request: request,
    ere_response: response,
  } = assessment;
  if (
    !['blocked', 'unsupported', 'unavailable', 'completed', 'error'].includes(
      String(status),
    )
  )
    return false;
  if (assessment.ere_code != null && !variable(assessment.ere_code))
    return false;
  if (assessment.ere_message != null && !message(assessment.ere_message))
    return false;
  if ((assessment.ere_code == null) !== (assessment.ere_message == null))
    return false;
  if (assessment.ere_model != null)
    return validModelAssessment(assessment, link, analysisId, (sid) =>
      mappedHistoricalSeries(results.get(sid), sid),
    );
  if (assessment.ere_live != null)
    return validHistoricalAssessment(assessment, link, analysisId, results);
  if (assessment.gate !== 'passed')
    return (
      status ===
        (assessment.gate === 'unsupported' ? 'unsupported' : 'blocked') &&
      request == null &&
      response == null
    );
  if (status === 'blocked') return false;
  if (request == null || response == null)
    return (
      request == null &&
      response == null &&
      ['unsupported', 'unavailable'].includes(String(status))
    );
  if (
    !record(request) ||
    !record(response) ||
    !keys(request, [
      ...refs,
      'schema_version',
      'operation',
      'profile_id',
      'target',
      'predictor',
      'claim_window',
    ]) ||
    !keys(response, [
      ...refs,
      'schema_version',
      'profile_id',
      'status',
      'code',
      'message',
      'result',
    ]) ||
    request.schema_version !== 'ere-service-1.0' ||
    response.schema_version !== 'ere-service-1.0' ||
    request.operation !== 'predictor_selection' ||
    !references(request) ||
    !references(response) ||
    !identifier(request.profile_id) ||
    refs.some((key) => request[key] !== response[key]) ||
    request.analysis_id !== analysisId ||
    request.link_id !== link.id ||
    !Array.isArray(link.premise_ids) ||
    link.premise_ids.length !== 1 ||
    request.premise_statement_id !== link.premise_ids[0] ||
    request.conclusion_statement_id !== link.conclusion_id ||
    response.profile_id !== request.profile_id ||
    status !== response.status ||
    !['unsupported', 'unavailable', 'completed', 'error'].includes(
      String(response.status),
    ) ||
    !variable(response.code) ||
    !message(response.message) ||
    assessment.ere_code !== response.code ||
    assessment.ere_message !== response.message ||
    !metric(request.target) ||
    !metric(request.predictor) ||
    sameMetric(request.target, request.predictor) ||
    !window(request.claim_window) ||
    !keys(request.claim_window, ['start', 'end'])
  )
    return false;
  const mapped = mappedWindow(
    results.get(String(request.premise_statement_id)),
    results.get(String(request.conclusion_statement_id)),
  );
  if (
    !mapped ||
    request.profile_id !== 'martin-monthly-cpi-unrate-diagnostic-v1' ||
    request.predictor.series_id !== 'CPIAUCSL' ||
    request.predictor.transform !== 'monthly_percentage_change' ||
    request.target.series_id !== 'UNRATE' ||
    request.target.transform !== 'level' ||
    mapped.start !== request.claim_window.start ||
    mapped.end !== request.claim_window.end
  )
    return false;
  if (status !== 'completed') return response.result === null;
  const result = response.result;
  return (
    selection(result) &&
    result.profile_id === request.profile_id &&
    record(result.target) &&
    sameMetric(result.target, request.target) &&
    record(result.predictor) &&
    sameMetric(result.predictor, request.predictor) &&
    window(result.sample) &&
    result.sample.start <= request.claim_window.start &&
    result.sample.end >= request.claim_window.end
  );
}
