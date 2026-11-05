import { receipt, observation } from './live-fixtures.mjs';

export const ERE_ARGUMENT =
  'CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.';

/** Entirely synthetic transport/evidence fixture; never a provider evaluation. */
export function ereReceipt(status = 'completed') {
  const texts = ERE_ARGUMENT.slice(0, -1).split('; therefore, ');
  const body = receipt({}, ERE_ARGUMENT);
  body.warnings = ['Synthetic ERE browser test only.'];
  body.argument = {
    schema_version: 'argument-1.0',
    submitted_text: ERE_ARGUMENT,
    status: 'complete',
    statements: texts.map((text, index) => ({
      id: `C${index + 1}`,
      text,
      start: ERE_ARGUMENT.indexOf(text),
      end: ERE_ARGUMENT.indexOf(text) + text.length,
      assertion_mode: 'asserted',
      statement_type: 'historical_numeric',
      negated: false,
      date_context: 'self',
      subject_context: 'self',
    })),
    links: [
      {
        id: 'L1',
        premise_ids: ['C1'],
        conclusion_id: 'C2',
        premise_combination: 'all_of',
        relation: 'asserted_inference',
        inference_kind: 'unspecified',
        polarity: 'positive',
        connective: {
          text: 'therefore',
          start: ERE_ARGUMENT.indexOf('therefore'),
          end: ERE_ARGUMENT.indexOf('therefore') + 9,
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
  body.claim_results = texts.map((text, index) => {
    const result = receipt({}, text).claim_results[0];
    const series = index === 0 ? 'CPIAUCSL' : 'UNRATE';
    const values = index === 0 ? ['100', '100.5'] : ['13.2', '11'];
    result.claim = {
      ...result.claim,
      claim_id: `C${index + 1}`,
      series_id: series,
      metric: index === 0 ? 'Consumer Price Index' : 'Unemployment Rate',
      period_a: '2020-05-01',
      period_b: '2020-06-01',
      operator: index === 0 ? 'more' : 'lower',
      transformation:
        index === 0 ? 'relative_percent_change' : 'absolute_change',
      claimed_quantity: index === 0 ? '0.4' : null,
      unit: index === 0 ? 'Index' : 'Percent',
      claimed_quantity_unit: index === 0 ? 'Percent' : null,
      verification_check: {
        kind: index === 0 ? 'change' : 'compare',
        left: {
          series: [series],
          transform: 'level',
          magnitude: false,
          daily: null,
        },
        right: null,
        periods: ['2020-05', '2020-06'],
        operator: index === 0 ? 'more' : 'lower',
        quantity: index === 0 ? '0.4' : null,
        measure: index === 0 ? 'percent' : 'absolute',
        scale: '1',
        direction: 1,
      },
    };
    result.observations = values.map((value, month) =>
      observation({
        observation_id: `${series}:2020-0${month + 5}-01`,
        series_id: series,
        date: `2020-0${month + 5}-01`,
        value,
        units: result.claim.unit,
        source: 'Synthetic browser fixture',
        source_url: `https://fred.stlouisfed.org/series/${series}`,
      }),
    );
    result.calculation = {
      operation: index === 0 ? '0.5 > 0.4' : '11 < 13.2',
      expression: index === 0 ? '100 * (100.5 - 100) / 100' : '11 - 13.2',
      result: index === 0 ? '0.5' : '-2.2',
      unit: index === 0 ? 'percent' : 'percentage points',
      evidence_ids: result.observations.map((o) => o.observation_id),
      interpretation: 'Synthetic supported claim.',
    };
    result.explanation =
      'The synthetic observations support this individual claim.';
    result.selected_series = {
      ...result.selected_series,
      series_id: series,
      title: result.claim.metric,
      units: result.claim.unit,
    };
    result.grounding = {
      implementation: 'fixture',
      version: 'ere-browser-fixture',
    };
    return result;
  });
  body.executions = texts.map((text, index) => ({
    statement_id: `C${index + 1}`,
    status: 'verified',
    reason: 'Synthetic supported claim.',
    resolved_text: text,
    source_context: {},
    result_id: `C${index + 1}`,
  }));
  const target = { series_id: 'UNRATE', transform: 'level' };
  const predictor = {
    series_id: 'CPIAUCSL',
    transform: 'monthly_percentage_change',
  };
  const profile_id = 'martin-monthly-cpi-unrate-diagnostic-v1';
  const request = {
    schema_version: 'ere-service-1.0',
    operation: 'predictor_selection',
    analysis_id: body.analysis_id,
    link_id: 'L1',
    premise_statement_id: 'C1',
    conclusion_statement_id: 'C2',
    profile_id,
    target,
    predictor,
    claim_window: { start: '2020-05-01', end: '2020-06-01' },
  };
  const response = {
    schema_version: 'ere-service-1.0',
    analysis_id: body.analysis_id,
    link_id: 'L1',
    premise_statement_id: 'C1',
    conclusion_statement_id: 'C2',
    profile_id,
    status,
    code: status === 'completed' ? 'diagnostic_completed' : 'test_unavailable',
    message:
      status === 'completed'
        ? 'Synthetic diagnostic completed.'
        : 'The synthetic statistical service is unavailable.',
    result:
      status === 'completed'
        ? {
            profile_id,
            run_id: 'a'.repeat(64),
            snapshot_id: 'b'.repeat(64),
            report_sha256: 'c'.repeat(64),
            data_vintage: '2026-11-06',
            method_version: 'synthetic-bic-v1',
            target,
            predictor,
            target_variable: 'unemployment',
            predictor_variable: 'inflation',
            sample: { start: '2000-08-01', end: '2025-09-01', nobs: 302 },
            selected_lags: 3,
            predictor_retained: false,
            controls: [
              {
                variable: 'policy_rate',
                metric: { series_id: 'FEDFUNDS', transform: 'level' },
              },
            ],
            retained_predictors: ['policy_rate'],
            selection_history: [
              { removed: 'start', bic: '102.123456789123456789', nobs: 302 },
              {
                removed: 'inflation',
                bic: '100.123456789123456789',
                nobs: 302,
              },
            ],
            bic: '100.123456789123456789',
            evaluation_mode: 'in_sample',
            causal_status: 'not_established',
            direction_status: 'not_assessed',
            uncertainty_status: 'not_evaluated',
            context_only: true,
            limitations: [
              'Synthetic model selection for UI validation only.',
              'No held-out forecast evaluation or causal identification.',
            ],
          }
        : null,
  };
  body.relationships = [
    {
      link_id: 'L1',
      required_statement_ids: ['C1', 'C2'],
      gate: 'passed',
      reason:
        'Both required factual claims are supported. The inference is not established.',
      assessment_status: 'not_assessed',
      ere_status: status,
      ere_code: response.code,
      ere_message: response.message,
      ere_request: request,
      ere_response: response,
    },
  ];
  return body;
}
