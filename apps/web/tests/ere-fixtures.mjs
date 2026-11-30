import { receipt, observation } from './live-fixtures.mjs';

const CONCLUSION = 'UNRATE fell from May 2020 to June 2020';
const TITLES = {
  CPIAUCSL: 'Consumer Price Index',
  INDPRO: 'Industrial Production',
  UNRATE: 'Unemployment Rate',
};
const premiseText = (series) =>
  `${series} increased by more than 0.4 percent from May 2020 to June 2020`;
const argumentText = (premises) =>
  `${premises.map(premiseText).join(' and ')}; therefore, ${CONCLUSION}.`;

export const ERE_ARGUMENT = argumentText(['CPIAUCSL']);
export const ERE_JOINT_ARGUMENT = argumentText(['CPIAUCSL', 'INDPRO']);

/**
 * Entirely synthetic transport/evidence fixture; never a provider evaluation.
 * `premises` become jointly asserted premises ("A and B; therefore, UNRATE ...");
 * the series in `relevant` stay in the final model with a negative long-run effect.
 */
export function ereReceipt(
  status = 'completed',
  { premises = ['CPIAUCSL'], relevant = [] } = {},
) {
  const text = argumentText(premises);
  const texts = [...premises.map(premiseText), CONCLUSION];
  const series = [...premises, 'UNRATE'];
  const ids = texts.map((_, index) => `C${index + 1}`);
  const isPremise = (index) => index < premises.length;
  const body = receipt({}, text);
  body.warnings = ['Synthetic ERE browser test only.'];
  let cursor = 0;
  const statements = texts.map((statement, index) => {
    const start = text.indexOf(statement, cursor);
    cursor = start + statement.length;
    return {
      id: ids[index],
      text: statement,
      start,
      end: start + statement.length,
      assertion_mode: 'asserted',
      statement_type: 'historical_numeric',
      negated: false,
      date_context: 'self',
      subject_context: 'self',
    };
  });
  body.argument = {
    schema_version: 'argument-1.0',
    submitted_text: text,
    status: 'complete',
    statements,
    links: [
      {
        id: 'L1',
        premise_ids: ids.slice(0, -1),
        conclusion_id: ids.at(-1),
        premise_combination: 'all_of',
        relation: 'asserted_inference',
        inference_kind: 'unspecified',
        polarity: 'positive',
        connective: {
          text: 'therefore',
          start: text.indexOf('therefore'),
          end: text.indexOf('therefore') + 9,
        },
        assessment_status: 'not_assessed',
        matched_rule_id: null,
      },
    ],
    disjunction: [],
    uncertainties: [],
    coverage: {
      model_assessment: 'complete',
      outside_statement_spans: [],
      completeness_certified: false,
      reason: 'Synthetic fixture.',
    },
    provenance: {
      model: 'fixture',
      adapter: 'fixture',
      mode: 'fixture',
      prompt_version: 'fixture',
      compiler_version: 'fixture',
    },
  };
  body.claim_results = texts.map((statement, index) => {
    const result = receipt({}, statement).claim_results[0];
    const sid = series[index];
    const premise = isPremise(index);
    const values = premise ? ['100', '100.5'] : ['13.2', '11'];
    result.claim = {
      ...result.claim,
      claim_id: ids[index],
      series_id: sid,
      metric: TITLES[sid],
      period_a: '2020-05-01',
      period_b: '2020-06-01',
      operator: premise ? 'more' : 'lower',
      transformation: premise ? 'relative_percent_change' : 'absolute_change',
      claimed_quantity: premise ? '0.4' : null,
      unit: premise ? 'Index' : 'Percent',
      claimed_quantity_unit: premise ? 'Percent' : null,
      verification_check: {
        kind: premise ? 'change' : 'compare',
        left: {
          series: [sid],
          transform: 'level',
          magnitude: false,
          daily: null,
        },
        right: null,
        periods: ['2020-05', '2020-06'],
        operator: premise ? 'more' : 'lower',
        quantity: premise ? '0.4' : null,
        measure: premise ? 'percent' : 'absolute',
        scale: '1',
        direction: 1,
      },
    };
    result.observations = values.map((value, month) =>
      observation({
        observation_id: `${sid}:2020-0${month + 5}-01`,
        series_id: sid,
        date: `2020-0${month + 5}-01`,
        value,
        units: result.claim.unit,
        source: 'Synthetic browser fixture',
        source_url: `https://fred.stlouisfed.org/series/${sid}`,
      }),
    );
    result.calculation = {
      operation: premise ? '0.5 > 0.4' : '11 < 13.2',
      expression: premise ? '100 * (100.5 - 100) / 100' : '11 - 13.2',
      result: premise ? '0.5' : '-2.2',
      unit: premise ? 'percent' : 'percentage points',
      evidence_ids: result.observations.map((o) => o.observation_id),
      interpretation: 'Synthetic supported claim.',
    };
    result.explanation =
      'The synthetic observations support this individual claim.';
    result.selected_series = {
      ...result.selected_series,
      series_id: sid,
      title: result.claim.metric,
      units: result.claim.unit,
    };
    result.grounding = {
      implementation: 'fixture',
      version: 'ere-browser-fixture',
    };
    return result;
  });
  body.executions = texts.map((statement, index) => ({
    statement_id: ids[index],
    status: 'verified',
    reason: 'Synthetic supported claim.',
    resolved_text: statement,
    source_context: {},
    result_id: ids[index],
  }));
  const predictors = [...new Set(premises)];
  const request = {
    analysis_id: body.analysis_id,
    link_id: 'L1',
    premise_statement_ids: ids.slice(0, -1),
    conclusion_statement_id: ids.at(-1),
    target: 'UNRATE',
    predictors,
  };
  // Relevant series: lags 0.2 and -0.3 against target lags 0.5 and -0.1, so
  // the long-run effect is (0.2 - 0.3) / (1 - 0.4) = -1/6.
  const terms = [
    { series_id: 'UNRATE', transform: 'level', coefficients: [0.5, -0.1] },
    ...predictors
      .filter((sid) => relevant.includes(sid))
      .map((sid) => ({
        series_id: sid,
        transform: 'monthly_percentage_change',
        coefficients: [0.2, -0.3],
      })),
    { series_id: 'FEDFUNDS', transform: 'level', coefficients: [0.4, -0.35] },
  ];
  const label = (term) =>
    term.transform === 'level' ? term.series_id : `${term.series_id} % change`;
  const response = {
    status,
    code: status === 'completed' ? 'diagnostic_completed' : 'test_unavailable',
    message:
      status === 'completed'
        ? 'Synthetic diagnostic completed.'
        : 'The synthetic statistical service is unavailable.',
    result:
      status === 'completed'
        ? {
            explanatory: predictors.map((sid) => ({
              series_id: sid,
              relevant: relevant.includes(sid),
              direction: relevant.includes(sid) ? 'negative' : null,
              long_run_effect: relevant.includes(sid) ? -1 / 6 : null,
            })),
            equation: {
              target: { series_id: 'UNRATE', transform: 'level' },
              constant: 0.1,
              terms,
              text: `UNRATE(t) = 0.1 ${terms
                .flatMap((term) =>
                  term.coefficients.map(
                    (value, lag) =>
                      `${value < 0 ? '-' : '+'} ${Math.abs(value)} ${label(term)}(t-${lag + 1})`,
                  ),
                )
                .join(' ')}`,
            },
            sample: {
              start: '2000-08-01',
              end: '2025-09-01',
              frequency: 'MS',
              observations: 302,
            },
            data_vintage: '2026-11-06',
          }
        : null,
  };
  body.relationships = [
    {
      link_id: 'L1',
      required_statement_ids: ids,
      gate: 'passed',
      reason:
        'All required factual claims are supported. The inference is not established.',
      assessment_status: 'not_assessed',
      ere_status: status,
      ere_code: response.code,
      ere_message: response.message,
      ere_live: { request, response },
    },
  ];
  return body;
}
