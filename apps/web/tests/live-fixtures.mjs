export const REFERENCE_CLAIM =
  'The U.S. unemployment rate increased from May 2024 to June 2024.';

/** Synthetic API-shaped test data only; never imported by the app. */
export const observation = (overrides = {}) => ({
  observation_id: 'UNRATE:2024-05-01',
  series_id: 'UNRATE',
  date: '2024-05-01',
  value: '3.9',
  units: 'Percent',
  source: 'FRED series/observations API',
  provider: 'FRED / Test provider',
  acquired_at: '2026-10-17T12:00:00Z',
  realtime_start: '2026-10-16',
  realtime_end: '2026-10-16',
  frequency: 'Monthly',
  seasonal_adjustment: 'Seasonally Adjusted',
  geography: 'United States',
  source_url: 'https://fred.stlouisfed.org/series/UNRATE',
  ...overrides,
});

export const receipt = (overrides = {}, text = REFERENCE_CLAIM) => ({
  schema_version: '0.10.0',
  analysis_id: 'test-analysis',
  execution_mode: 'live',
  submitted_text: text,
  warnings: ['Synthetic test response.'],
  verifier_version: 'test-verifier',
  catalog_version: 'test-catalog',
  claim_results: [
    {
      claim: {
        claim_id: 'claim-1',
        claim_text: text,
        metric: 'Unemployment rate',
        series_id: 'UNRATE',
        geography: 'United States',
        period_a: '2024-05-01',
        period_b: '2024-06-01',
        aggregation: 'Exact observations',
        transformation: 'absolute_change',
        comparison_basis: 'point',
        operator: 'higher',
        claimed_quantity: null,
        claimed_quantity_unit: null,
        unit: 'Percent',
        unresolved_fields: [],
        resolved_periods: [],
        temporal_issue: null,
        parser_version: 'test-parser',
      },
      eligibility: 'in_scope',
      verdict: 'SUPPORTED',
      reasons: [],
      observations: [
        observation(),
        observation({
          observation_id: 'UNRATE:2024-06-01',
          date: '2024-06-01',
          value: '4.1',
        }),
      ],
      calculation: {
        operation: '4.1 > 3.9',
        expression: '4.1 - 3.9',
        result: '0.2',
        unit: 'percentage points',
        evidence_ids: ['UNRATE:2024-05-01', 'UNRATE:2024-06-01'],
        interpretation: 'The observed change is 0.2 percentage points.',
      },
      explanation: 'The observed rate rose from 3.9 to 4.1 Percent.',
      selected_series: {
        series_id: 'UNRATE',
        title: 'Unemployment rate',
        units: 'Percent',
        frequency: 'Monthly',
        seasonal_adjustment: 'Seasonally Adjusted',
        provider: 'FRED / Test provider',
        chunk_id: 'test-chunk',
        score: 0.95,
        score_type: 'test ranking',
        embedding_revision: 'test-embedding',
        source_url: 'https://fred.stlouisfed.org/series/UNRATE',
      },
      grounding: { implementation: 'rule_baseline', version: 'test-parser' },
      ...overrides,
    },
  ],
});

export function annualReceipt() {
  const observations = Array.from({ length: 24 }, (_, index) => {
    const date = `${index < 12 ? 2023 : 2024}-${String((index % 12) + 1).padStart(2, '0')}-01`;
    return observation({
      observation_id: `UNRATE:${date}`,
      date,
      value: index < 12 ? '3.000000' : '4.000000',
    });
  });
  const response = receipt({ observations });
  const result = response.claim_results[0];
  response.submitted_text =
    'UNRATE annual average increased from 2023 to 2024.';
  result.claim = {
    ...result.claim,
    claim_text: response.submitted_text,
    aggregation: 'Calendar-year means',
    period_a: '2023-01-01',
    period_b: '2024-01-01',
  };
  result.calculation = {
    operation: '(48 / 12) > (36 / 12)',
    expression: '(48 / 12) - (36 / 12)',
    result: '1.000000',
    unit: 'percentage points',
    evidence_ids: observations.map((o) => o.observation_id),
    interpretation: 'Twelve months per annual mean.',
  };
  return response;
}
