import assert from 'node:assert/strict';
import test from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { isLiveAnalysis } from '../api/contracts.ts';
import { ereReceipt } from './ere-fixtures.mjs';
import { loadComponent } from './render-component.mjs';

const Evidence = await loadComponent(
  new URL('../features/workspace/ERERelationshipEvidence.tsx', import.meta.url),
);
const render = (body) =>
  renderToStaticMarkup(
    createElement(Evidence, { assessment: body.relationships[0] }),
  );

test('contextual selection preserves two supported claims and an unassessed inference', () => {
  const body = ereReceipt();
  assert.ok(isLiveAnalysis(body));
  assert.deepEqual(
    body.claim_results.map((r) => r.verdict),
    ['SUPPORTED', 'SUPPORTED'],
  );
  const html = render(body);
  for (const label of [
    'Statistical context',
    'Predictor not retained',
    'in-sample',
    'Causation is not established',
    'CPIAUCSL',
    'UNRATE',
    'FEDFUNDS',
    '302 monthly observations',
    'Data snapshot',
    'Report SHA-256',
  ])
    assert.ok(html.includes(label), label);
  assert.ok(!html.includes('Argument refuted'));
});

test('service failure and unsupported outcomes keep factual results available', () => {
  for (const status of ['unavailable', 'error', 'unsupported']) {
    const body = ereReceipt(status);
    assert.ok(isLiveAnalysis(body), status);
    assert.ok(render(body).includes('Each claim keeps its own factual result'));
    assert.ok(!render(body).includes('Predictor not retained'));
  }
});

test('a joint fit names the outcome and reports each input separately', async () => {
  const Summary = await loadComponent(
    new URL('../features/workspace/EREModelSummary.tsx', import.meta.url),
  );
  const props = {
    outcome: { name: 'Industrial Production', measure: 'monthly growth (%)' },
    frequency: 'monthly',
    sample: { start: '2000-08-01', end: '2026-10-01', observations: 315 },
    inputs: [
      {
        seriesId: 'PCE',
        name: 'Personal Consumption Expenditures',
        retained: true,
        direction: 'positive',
      },
      { seriesId: 'CPIAUCSL', name: 'Consumer Price Index', retained: false },
    ],
  };
  const mixed = renderToStaticMarkup(createElement(Summary, props));
  assert.match(mixed, /aria-label="Historical model flow"/);
  assert.match(
    mixed,
    /data-status="positive"[^]*Personal Consumption Expenditures[^]*Helped explain[^]*same direction/,
  );
  assert.match(
    mixed,
    /data-status="omitted"[^]*Consumer Price Index[^]*Did not help explain/,
  );
  assert.match(mixed, /Industrial Production/);

  const none = renderToStaticMarkup(
    createElement(Summary, {
      ...props,
      inputs: props.inputs.map((input) => ({ ...input, retained: false })),
    }),
  );
  assert.equal(none.match(/data-status="omitted"/g)?.length, 2);
  assert.match(none, /Industrial Production/);
});

test('a series ambiguity shows the clarification alongside the model status', () => {
  const { relationships } = ereReceipt('unsupported');
  const assessment = {
    ...relationships[0],
    ere_code: 'ambiguous_series',
    ere_message: 'Specify one series ID for C2 (CPIAUCSL or CPIAUCNS).',
  };
  const html = renderToStaticMarkup(
    createElement(Evidence, { assessment, compact: true }),
  );
  assert.match(html, /Clarify the data series to run the model/);
  assert.match(html, /Specify one series ID for C2 \(CPIAUCSL or CPIAUCNS\)/);
});

test('reject unsafe or mismatched diagnostic envelopes without accepting causal claims', () => {
  const mutations = [
    (b, a) => {
      a.gate = 'failed';
    },
    (b, a) => {
      a.assessment_status = 'assessed';
    },
    (b, a) => {
      a.ere_response.analysis_id = 'other-analysis';
    },
    (b, a) => {
      a.ere_response.conclusion_statement_id = 'C1';
    },
    (b, a) => {
      a.ere_response.profile_id = 'other-profile';
    },
    (b, a) => {
      a.ere_message = 'Different';
    },
    (b, a) => {
      a.ere_code = null;
    },
    (b, a) => {
      a.ere_request.claim_window.start = '2020-06-01';
    },
    (b, a) => {
      a.ere_request = null;
    },
    (b, a) => {
      a.ere_response = null;
    },
    (b, a) => {
      a.ere_response.result = null;
    },
    (b, a) => {
      a.ere_status = 'blocked';
    },
    (b) => {
      b.claim_results[0].verdict = 'REFUTED';
    },
    (b) => {
      b.claim_results[0].claim.verification_check.left.transform = 'yoy';
    },
    (b) => {
      b.claim_results[0].claim.verification_check.left.series.push('CPIAUCNS');
    },
    (b) => {
      b.claim_results[0].claim.verification_check.periods[0] = '2020-04';
    },
    (b) => {
      b.claim_results[0].claim.verification_check.measure = 'absolute';
    },
    (b) => {
      b.claim_results[0].claim.verification_check.scale = '100';
    },
    (b) => {
      b.claim_results[0].claim.series_id = 'CPIAUCNS';
    },
    (b) => {
      b.claim_results[0].claim.unresolved_fields = ['metric'];
    },
    (b) => {
      b.claim_results[1].claim.verification_check.kind = 'change';
    },
    (b) => {
      b.schema_version = '0.9.0';
    },
  ];
  for (const mutation of mutations) {
    const body = ereReceipt();
    mutation(body, body.relationships[0]);
    assert.equal(isLiveAnalysis(body), false, mutation.toString());
  }
});

test('validate every displayed statistical field and model-selection invariant', () => {
  const mutations = [
    (r) => {
      r.causal_status = 'established';
    },
    (r) => {
      r.direction_status = 'positive';
    },
    (r) => {
      r.uncertainty_status = 'evaluated';
    },
    (r) => {
      r.context_only = false;
    },
    (r) => {
      r.evaluation_mode = 'held_out';
    },
    (r) => {
      r.predictor_retained = true;
    },
    (r) => {
      r.sample.nobs = 301;
    },
    (r) => {
      r.sample.start = '2020-06-01';
      r.sample.nobs = 64;
    },
    (r) => {
      r.sample.start = '2000-08-02';
    },
    (r) => {
      r.selected_lags = 0;
    },
    (r) => {
      r.data_vintage = '2024-01-01';
    },
    (r) => {
      r.data_vintage = '2026-02-30';
    },
    (r) => {
      r.run_id = 'invalid';
    },
    (r) => {
      r.bic = 'NaN';
    },
    (r) => {
      r.bic = '1e30';
    },
    (r) => {
      r.selection_history[1].bic = '103';
    },
    (r) => {
      r.selection_history[1].nobs = 301;
    },
    (r) => {
      r.selection_history[1].removed = 'unknown';
    },
    (r) => {
      r.selection_history[0].removed = 'inflation';
    },
    (r) => {
      r.selection_history.pop();
    },
    (r) => {
      r.selection_history.push(r.selection_history[1]);
    },
    (r) => {
      r.retained_predictors = ['unknown'];
    },
    (r) => {
      r.controls[0].variable = 'inflation';
    },
    (r) => {
      r.controls[0].metric = r.target;
    },
    (r) => {
      r.predictor.transform = 'yoy';
    },
    (r) => {
      r.target_variable = 'inflation';
    },
    (r) => {
      r.limitations = [];
    },
    (r) => {
      r.limitations = [1];
    },
    (r) => {
      r.extra_truth_probability = 1;
    },
  ];
  for (const mutation of mutations) {
    const body = ereReceipt();
    mutation(body.relationships[0].ere_response.result);
    assert.equal(isLiveAnalysis(body), false, mutation.toString());
  }
});

test('compare BIC without rounding away decimal precision', () => {
  const body = ereReceipt();
  const result = body.relationships[0].ere_response.result;
  result.selection_history[0].bic = '100.123456789123456790';
  assert.ok(isLiveAnalysis(body));
  result.selection_history[0].bic = '100.123456789123456788';
  assert.equal(isLiveAnalysis(body), false);
});

test('stated increase or decrease does not change the mapped economic metric', () => {
  const body = ereReceipt();
  body.claim_results[1].claim.verification_check.direction = -1;
  assert.ok(
    isLiveAnalysis(body),
    'a lower UNRATE comparison still measures its level',
  );
  body.claim_results[0].claim.verification_check.direction = -1;
  assert.ok(
    isLiveAnalysis(body),
    'a stated CPI decrease still measures monthly percentage change',
  );
});

test('local blocked, unsupported and unavailable assessments need no envelope', () => {
  for (const [gate, status] of [
    ['passed', 'unsupported'],
    ['passed', 'unavailable'],
    ['failed', 'blocked'],
    ['unsupported', 'unsupported'],
  ]) {
    const body = ereReceipt();
    Object.assign(body.relationships[0], {
      gate,
      ere_status: status,
      ere_request: null,
      ere_response: null,
      ere_code: 'not_available',
      ere_message: 'No applicable diagnostic.',
    });
    assert.ok(isLiveAnalysis(body), `${gate}/${status}`);
    assert.ok(!render(body).includes('Predictor not retained'));
  }
});
