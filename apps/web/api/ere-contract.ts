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
const integer = (v: unknown, min: number, max: number): v is number =>
  typeof v === 'number' && Number.isInteger(v) && v >= min && v <= max;
const message = (v: unknown): v is string =>
  text(v) && v.length > 0 && v.length <= 2000;
const keys = (v: RecordValue, names: string[]) =>
  Object.keys(v).every((key) => names.includes(key));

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

const MAX_PREDICTORS = 3;
const sameList = (a: unknown[], b: unknown[]) =>
  a.length === b.length && a.every((value, index) => value === b[index]);

function references(v: RecordValue) {
  if (
    !identifier(v.analysis_id) ||
    !identifier(v.link_id) ||
    !identifier(v.conclusion_statement_id) ||
    !Array.isArray(v.premise_statement_ids) ||
    v.premise_statement_ids.length < 1 ||
    v.premise_statement_ids.length > 6 ||
    !v.premise_statement_ids.every(identifier)
  )
    return false;
  const ids = [...v.premise_statement_ids, v.conclusion_statement_id];
  return new Set(ids).size === ids.length;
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

const TRANSFORMS = [
  'level',
  'monthly_percentage_change',
  'period_percentage_change',
];
const finite = (v: unknown): v is number =>
  typeof v === 'number' && Number.isFinite(v);
const series = (v: unknown): v is RecordValue =>
  record(v) &&
  seriesId(v.series_id) &&
  TRANSFORMS.includes(String(v.transform));

/** The final equation: the target's own lags first, one shared lag order. */
function validEquation(v: unknown, target: string): v is RecordValue {
  if (
    !record(v) ||
    !keys(v, ['target', 'constant', 'terms', 'text']) ||
    !series(v.target) ||
    !keys(v.target, ['series_id', 'transform']) ||
    v.target.series_id !== target ||
    !finite(v.constant) ||
    !text(v.text) ||
    v.text.length < 1 ||
    v.text.length > 4000 ||
    !Array.isArray(v.terms) ||
    v.terms.length < 1 ||
    v.terms.length > 9
  )
    return false;
  const seen = new Set<unknown>();
  let lags = 0;
  for (const [index, term] of v.terms.entries()) {
    if (
      !series(term) ||
      !keys(term, ['series_id', 'transform', 'coefficients']) ||
      seen.has(term.series_id) ||
      !Array.isArray(term.coefficients) ||
      term.coefficients.length < 1 ||
      term.coefficients.length > 6 ||
      !term.coefficients.every(finite) ||
      (index === 0
        ? term.series_id !== v.target.series_id ||
          term.transform !== v.target.transform
        : term.coefficients.length !== lags)
    )
      return false;
    seen.add(term.series_id);
    lags = term.coefficients.length;
  }
  return true;
}

function validHistoricalFit(
  fit: unknown,
  predictors: string[],
  target: string,
) {
  if (
    !record(fit) ||
    !keys(fit, ['explanatory', 'equation', 'sample', 'data_vintage']) ||
    !validEquation(fit.equation, target) ||
    !window(fit.sample) ||
    !keys(fit.sample, ['start', 'end', 'frequency', 'observations']) ||
    fit.sample.start < '2000-01-01' ||
    !date(fit.data_vintage) ||
    fit.data_vintage < fit.sample.end ||
    !integer(fit.sample.observations, 1, 10000) ||
    !Array.isArray(fit.explanatory) ||
    fit.explanatory.length !== predictors.length
  )
    return false;
  const step = { MS: 1, QS: 3, YS: 12 }[String(fit.sample.frequency)];
  const start = monthNumber(fit.sample.start);
  const end = monthNumber(fit.sample.end);
  if (
    !step ||
    (start - 1) % step ||
    (end - 1) % step ||
    (end - start) / step + 1 !== fit.sample.observations
  )
    return false;
  const inModel = new Set(
    (fit.equation.terms as RecordValue[]).slice(1).map((t) => t.series_id),
  );
  // In request order: relevant exactly when in the equation; direction follows the effect's sign.
  return fit.explanatory.every((item, index) => {
    if (
      !record(item) ||
      !keys(item, ['series_id', 'relevant', 'direction', 'long_run_effect']) ||
      item.series_id !== predictors[index] ||
      item.relevant !== inModel.has(item.series_id)
    )
      return false;
    const effect = item.long_run_effect ?? null;
    if (effect !== null && (!finite(effect) || !item.relevant)) return false;
    const expected = !effect ? null : effect > 0 ? 'positive' : 'negative';
    return (item.direction ?? null) === expected;
  });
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
    !record(request) ||
    !keys(request, [
      'analysis_id',
      'link_id',
      'premise_statement_ids',
      'conclusion_statement_id',
      'target',
      'predictors',
    ]) ||
    !references(request) ||
    !Array.isArray(request.premise_statement_ids) ||
    !Array.isArray(link.premise_ids)
  )
    return false;
  // Premise series in premise order, each counted once (as the backend maps them).
  const premiseSeries = request.premise_statement_ids.map((id) =>
    mappedHistoricalSeries(results.get(String(id)), id),
  );
  const predictors = [...new Set(premiseSeries)];
  const target = mappedHistoricalSeries(
    results.get(String(request.conclusion_statement_id)),
    request.conclusion_statement_id,
  );
  if (
    assessment.gate !== 'passed' ||
    request.analysis_id !== analysisId ||
    request.link_id !== link.id ||
    !sameList(request.premise_statement_ids, link.premise_ids) ||
    link.premise_combination !== 'all_of' ||
    request.conclusion_statement_id !== link.conclusion_id ||
    link.inference_kind === 'predictive' ||
    target === null ||
    request.target !== target ||
    predictors.includes(null) ||
    predictors.includes(target) ||
    predictors.length > MAX_PREDICTORS ||
    !Array.isArray(request.predictors) ||
    !sameList(request.predictors, predictors) ||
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
    ? validHistoricalFit(response.result, predictors as string[], target)
    : response.result == null;
}

/** Reject diagnostic records that disagree with factual gates or mapped checks. */
export function validEREAssessment(
  assessment: RecordValue,
  link: RecordValue,
  analysisId: unknown,
  results: Map<string, RecordValue>,
): boolean {
  const status = assessment.ere_status;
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
  if (assessment.ere_live != null)
    return validHistoricalAssessment(assessment, link, analysisId, results);
  if (assessment.gate !== 'passed')
    return (
      status === (assessment.gate === 'unsupported' ? 'unsupported' : 'blocked')
    );
  return ['unsupported', 'unavailable'].includes(String(status));
}
