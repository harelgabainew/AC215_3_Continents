import schema from './generated/ere-model-assessment-schema.ts';
import type { EREModelAssessment } from './generated/ere_model_assessment.ts';
import { matchesSchema } from './schema-validation.ts';

type Row = Record<string, unknown>;
const same = (a: unknown, b: unknown) =>
  JSON.stringify(a) === JSON.stringify(b);
const close = (a: number, b: number) =>
  Math.abs(a - b) <= Math.max(1e-12, 1e-9 * Math.max(Math.abs(a), Math.abs(b)));

/** Shape comes from Python; source ownership and cross-field invariants stay explicit. */
export function validModelAssessment(
  assessment: Row,
  link: Row,
  analysisId: unknown,
  mapped: (statementId: string) => unknown,
): boolean {
  const value = assessment.ere_model;
  if (!matchesSchema(value, schema)) return false;
  const { request, response } = value as EREModelAssessment;
  if (
    assessment.gate !== 'passed' ||
    assessment.ere_live != null ||
    assessment.ere_request != null ||
    assessment.ere_response != null ||
    request.analysis_id !== analysisId ||
    request.link_id !== link.id ||
    !same(request.premise_statement_ids, link.premise_ids) ||
    request.conclusion_statement_id !== link.conclusion_id ||
    link.premise_combination !== 'all_of' ||
    link.relation !== 'asserted_inference' ||
    link.polarity !== 'positive' ||
    link.inference_kind === 'predictive' ||
    new Set([...request.premise_statement_ids, request.conclusion_statement_id])
      .size !==
      request.premise_statement_ids.length + 1 ||
    request.target !== mapped(request.conclusion_statement_id) ||
    !same(request.predictors, [
      ...new Set(request.premise_statement_ids.map(mapped)),
    ]) ||
    request.predictors.includes(request.target) ||
    response.status !== assessment.ere_status ||
    response.code !== assessment.ere_code ||
    response.message !== assessment.ere_message
  )
    return false;
  const fit = response.result;
  if (response.status !== 'completed') return fit == null;
  if (
    !fit ||
    fit.equation.target.series_id !== request.target ||
    !same(
      fit.explanatory.map((x) => x.series_id),
      request.predictors,
    )
  )
    return false;
  const { sample, diagnostics: d, equation: e } = fit;
  const step = { MS: 1, QS: 3, YS: 12 }[sample.frequency];
  const month = (date: string) =>
    Number(date.slice(0, 4)) * 12 + Number(date.slice(5, 7)) - 1;
  if (
    !sample.start.endsWith('-01') ||
    !sample.end.endsWith('-01') ||
    sample.start < '2000-01-01' ||
    sample.start > sample.end ||
    month(sample.start) % step ||
    month(sample.end) % step ||
    (month(sample.end) - month(sample.start)) / step + 1 !==
      sample.observations ||
    fit.data_vintage < sample.end
  )
    return false;
  const own = e.terms[0];
  if (
    own.series_id !== e.target.series_id ||
    own.transform !== e.target.transform ||
    new Set(e.terms.map((x) => x.series_id)).size !== e.terms.length ||
    e.terms.some((x) => x.coefficients.length !== d.selected_lags) ||
    d.ar_stable !== d.ar_spectral_radius < 1 - 1e-8 ||
    !close(
      1 - own.coefficients.reduce((a, b) => a + b, 0),
      d.effect_denominator,
    )
  )
    return false;
  try {
    const report = JSON.parse(d.report_json);
    const variables = fit.variables;
    if (
      !same(
        variables.map((x) => x.variable),
        report.variables,
      ) ||
      new Set(variables.map((x) => x.series_id)).size !== variables.length ||
      report.method_version !== fit.method_version ||
      report.selected_lags !== d.selected_lags ||
      report.bic !== d.bic ||
      report.residual_df !== d.residual_df ||
      report.sample.start !== sample.start ||
      report.sample.end !== sample.end ||
      report.sample.nobs !== sample.observations ||
      report.coefficients.const !== e.constant
    )
      return false;
    const terms = variables.filter(
      (x) =>
        x.variable === 'target' ||
        report.retained_predictors.includes(x.variable),
    );
    if (
      terms.length !== e.terms.length ||
      terms.some(
        (x, i) =>
          x.series_id !== e.terms[i].series_id ||
          x.transform !== e.terms[i].transform ||
          x.series_id !== report.series[x.variable].series_id ||
          x.transform !==
            report.adf.find((r: Row) => r.variable === x.variable)
              ?.transformation ||
          e.terms[i].coefficients.some(
            (c, j) => c !== report.coefficients[`${x.variable}_lag${j + 1}`],
          ),
      )
    )
      return false;
  } catch {
    return false;
  }
  return fit.explanatory.every((x) => {
    const term = e.terms.slice(1).find((t) => t.series_id === x.series_id);
    if (x.relevant !== !!term) return false;
    const reason = !term
      ? 'not_retained'
      : !d.ar_stable
        ? 'unstable_dynamics'
        : d.effect_denominator <= 1e-6
          ? 'near_zero_denominator'
          : null;
    if (reason)
      return (
        x.direction_reason === reason &&
        x.direction == null &&
        x.long_run_effect == null
      );
    const expected =
      term!.coefficients.reduce((a, b) => a + b, 0) / d.effect_denominator;
    return (
      x.long_run_effect != null &&
      close(x.long_run_effect, expected) &&
      x.direction_reason === (expected === 0 ? 'zero_effect' : 'estimated') &&
      x.direction ===
        (expected === 0 ? null : expected > 0 ? 'positive' : 'negative')
    );
  });
}
