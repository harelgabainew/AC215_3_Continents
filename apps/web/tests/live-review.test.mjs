import assert from 'node:assert/strict';
import test from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { isLiveAnalysis, sourceUrl, verdictDisplay } from '../api/contracts.ts';
import { annualReceipt, observation, receipt } from './live-fixtures.mjs';
import { loadComponent } from './render-component.mjs';

const LiveClaimReview = await loadComponent(
  new URL('../features/evidence/LiveClaimReview.tsx', import.meta.url),
);
const render = (response) => {
  assert.ok(
    isLiveAnalysis(response),
    'Test response must satisfy the live contract',
  );
  return renderToStaticMarkup(createElement(LiveClaimReview, { response }));
};

test('resolved dates disclose the clock and do not imply historical vintage data', () => {
  const response = receipt();
  response.time_context = {
    analyzed_at: '2026-10-17T12:00:00Z',
    reference_date: '2024-07-15',
    time_zone: 'Asia/Jerusalem',
    reference_source: 'user_supplied',
    week_starts_on: 'Monday',
    observation_policy: 'exact_periods',
  };
  response.claim_results[0].claim.resolved_periods = [
    {
      expression: 'last month',
      start: '2024-06-01',
      end: '2024-06-30',
      granularity: 'month',
    },
  ];
  const html = render(response);
  assert.match(html, /Asia\/Jerusalem/);
  assert.match(html, /2024-07-15/);
  assert.match(html, /last month: 2024-06-01 to 2024-06-30/);
  assert.match(html, /including revisions/);
  response.time_context.time_zone = 3;
  assert.equal(isLiveAnalysis(response), false);
});

test('authoritative outcomes and non-decisions have distinct labels', () => {
  for (const [eligibility, verdict, expected] of [
    ['in_scope', 'SUPPORTED', 'Supported'],
    ['in_scope', 'REFUTED', 'Refuted'],
    ['in_scope', 'INSUFFICIENT_EVIDENCE', 'Insufficient evidence'],
    ['in_scope', null, 'No verdict'],
    ['ambiguous', null, 'Needs clarification'],
    ['out_of_scope', null, 'Out of scope'],
    ['not_verifiable', null, 'Not verifiable'],
  ])
    assert.equal(verdictDisplay({ eligibility, verdict }).label, expected);
});

test('renders deterministic evidence and separate candidate reranking provenance', () => {
  const response = receipt();
  response.claim_results[0].selected_series.reranking = {
    status: 'applied',
    model_version: 'cross-encoder-test',
    policy_version: 'policy-test',
    score: 2.5,
    original_rank: 3,
    rank: 1,
  };
  const html = render(response);
  assert.match(html, /class="verdict supported"/);
  assert.match(html, /The observed rate rose from 3.9 to 4.1 Percent/);
  assert.match(html, /4.1 - 3.9 = 0.2 percentage points/);
  assert.match(html, /cross-encoder-test/);
  assert.match(html, /relevance logit, not confidence/);
  assert.doesNotMatch(
    html,
    /class="verdict refuted"|Bundled demo fixture|Nominal household income/,
  );
});

test('rejects malformed reranking provenance while accepting explicit fallback', () => {
  const response = receipt();
  const series = response.claim_results[0].selected_series;
  const valid = {
    status: 'applied',
    model_version: 'cross-encoder-test',
    policy_version: 'policy-v2',
    score: 1.5,
    original_rank: 3,
    rank: 1,
  };
  for (const invalid of [
    { score: NaN },
    { score: null },
    { rank: 0 },
    { rank: 21 },
    { model_version: null },
    { status: 'unknown' },
  ]) {
    series.reranking = { ...valid, ...invalid };
    assert.equal(isLiveAnalysis(response), false);
  }
  series.reranking = { ...valid, status: 'failed', score: null, rank: 3 };
  assert.equal(isLiveAnalysis(response), true);
  series.reranking.rank = 1;
  assert.equal(isLiveAnalysis(response), false);
});

test('ambiguous claims show clarification without a fabricated interpretation, evidence or calculation', () => {
  const response = receipt({
    eligibility: 'ambiguous',
    verdict: null,
    observations: [],
    calculation: null,
    selected_series: null,
  });
  response.claim_results[0].claim = {
    ...response.claim_results[0].claim,
    series_id: null,
    unresolved_fields: ['period_a', 'period_b'],
  };
  response.claim_results[0].explanation = 'Specify two exact dates.';
  const html = render(response);
  assert.match(html, /Needs clarification/);
  assert.match(html, /starting date, ending date/);
  assert.match(html, /No observations were returned/);
  assert.match(html, /No calculation was returned/);
  assert.doesNotMatch(
    html,
    /Context-dependent|Opinion|Point comparison|Absolute change/,
  );
});

test('opinion wording remains an unresolved backend result instead of becoming an opinion classification', () => {
  const response = receipt(
    {
      eligibility: 'ambiguous',
      verdict: null,
      observations: [],
      calculation: null,
    },
    'This policy is unfair.',
  );
  const html = render(response);
  assert.match(html, /This policy is unfair/);
  assert.match(html, /Needs clarification/);
  assert.doesNotMatch(html, /class="verdict opinion"|>Opinion</);
});

test('missing values, zero and decimal precision are preserved without recomputing', () => {
  const response = receipt({
    verdict: 'INSUFFICIENT_EVIDENCE',
    calculation: null,
    observations: [
      observation({ value: null }),
      observation({
        observation_id: 'zero',
        date: '2024-06-01',
        value: '0.000000',
      }),
    ],
  });
  const html = render(response);
  assert.match(html, /Missing observation/);
  assert.match(html, /0\.000000/);
  assert.doesNotMatch(html, /NaN|Infinity/);
  const precise = receipt();
  precise.claim_results[0].observations[0].value =
    '12345678901234567890.123456789';
  precise.claim_results[0].calculation.result = '0.200000';
  const rendered = render(precise);
  assert.match(rendered, /12345678901234567890\.123456789/);
  assert.match(rendered, /4.1 - 3.9 = 0.200000 percentage points/);
});

test('annual means show all 24 observations and link every calculation input', () => {
  const response = annualReceipt();
  const html = render(response);
  assert.equal((html.match(/<tr id="live-observation-/g) || []).length, 24);
  for (const observation of response.claim_results[0].observations) {
    assert.ok(
      html.includes(
        `href="#live-observation-${encodeURIComponent(observation.observation_id)}"`,
      ),
    );
  }
  assert.match(
    html,
    /\(48 \/ 12\) - \(36 \/ 12\) = 1.000000 percentage points/,
  );
});

test('provenance keeps per-observation acquisition and revision metadata', () => {
  const response = receipt();
  response.claim_results[0].observations[1].acquired_at =
    '2026-10-17T12:30:00Z';
  response.claim_results[0].observations[1].realtime_end = '2026-10-17';
  const html = render(response);
  for (const text of [
    '2026-10-17T12:00:00Z',
    '2026-10-17T12:30:00Z',
    '2026-10-16',
    '2026-10-17',
    'test-verifier',
    'test-catalog',
    'test-parser',
    'test-analysis',
    'ranking score, not confidence',
  ])
    assert.ok(html.includes(text));
  assert.ok(html.includes('href="https://fred.stlouisfed.org/series/UNRATE"'));
  assert.match(html, /not endorsed or certified/);
});

test('source links allow only web URLs and submitted markup is escaped', () => {
  for (const value of [
    'javascript:alert(1)',
    'data:text/html,unsafe',
    '/relative-path',
    null,
  ])
    assert.equal(sourceUrl(value), null);
  assert.equal(
    sourceUrl('https://fred.stlouisfed.org/series/UNRATE'),
    'https://fred.stlouisfed.org/series/UNRATE',
  );
  const response = receipt({}, '<script>alert(1)</script>');
  response.claim_results[0].selected_series.source_url = 'javascript:alert(1)';
  response.claim_results[0].observations.forEach((o) => {
    o.source_url = 'javascript:alert(1)';
  });
  const html = render(response);
  assert.doesNotMatch(html, /<script>|href="javascript:/);
  assert.match(html, /&lt;script&gt;/);
});

test('extended thresholds disclose their interpretation and reject malformed checks', () => {
  const response = receipt();
  const claim = response.claim_results[0].claim;
  claim.verification_check = {
    kind: 'value',
    left: {
      series: ['UNRATE'],
      transform: 'level',
      magnitude: false,
      daily: null,
    },
    right: null,
    periods: ['2024-06'],
    operator: 'above',
    quantity: '4',
    measure: 'percent',
    scale: '1',
    direction: 1,
  };
  assert.match(render(response), /Observation against threshold/);
  assert.match(render(response), /Reviewed series/);
  claim.verification_check.quantity = { invalid: true };
  assert.equal(isLiveAnalysis(response), false);
});

test('two-series evidence identifies both series beside their dates', () => {
  const response = receipt();
  response.claim_results[0].observations[1].series_id = 'DGS2';
  const html = render(response);
  assert.match(html, /UNRATE.*2024-05-01/);
  assert.match(html, /DGS2.*2024-06-01/);
});
