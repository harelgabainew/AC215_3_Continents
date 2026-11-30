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
const pills = (html) => html.match(/>(No pattern|Pattern) found</g) ?? [];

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
    'No pattern found',
    'Past values of CPIAUCSL added no clear explanatory value for UNRATE.',
    'in-sample',
    'does not establish causation',
    'Final model',
    'UNRATE(t) = 0.1 + 0.5 UNRATE(t-1) - 0.1 UNRATE(t-2) + 0.4 FEDFUNDS(t-1) - 0.35 FEDFUNDS(t-2)',
    'Fitted on demand',
    '302 monthly observations',
  ])
    assert.ok(html.includes(label), label);
  assert.ok(!html.includes('Long-run effect'));
  assert.ok(!html.includes('Argument refuted'));
});

test('a relevant series shows its long-run direction and its terms in the final model', () => {
  const body = ereReceipt('completed', { relevant: ['CPIAUCSL'] });
  assert.ok(isLiveAnalysis(body));
  const html = render(body);
  for (const label of [
    'Pattern found',
    'Past values of CPIAUCSL helped explain UNRATE, with a negative long-run relationship.',
    '- 0.3 CPIAUCSL % change(t-2)',
    'Long-run effect',
    'CPIAUCSL: -0.167',
  ])
    assert.ok(html.includes(label), label);
});

test('service failure and unsupported outcomes keep factual results available', () => {
  for (const status of ['unavailable', 'error', 'unsupported']) {
    const body = ereReceipt(status);
    assert.ok(isLiveAnalysis(body), status);
    const html = render(body);
    assert.ok(html.includes('Each claim keeps its own factual result'));
    assert.deepEqual(pills(html), []);
  }
});

test('reject unsafe or mismatched diagnostic records without accepting causal claims', () => {
  const mutations = [
    (b, a) => {
      a.gate = 'failed';
    },
    (b, a) => {
      a.assessment_status = 'assessed';
    },
    (b, a) => {
      a.ere_live.request.analysis_id = 'other-analysis';
    },
    (b, a) => {
      a.ere_live.request.link_id = 'L2';
    },
    (b, a) => {
      a.ere_live.request.conclusion_statement_id = 'C1';
    },
    (b, a) => {
      a.ere_live.request.target = 'PAYEMS';
    },
    (b, a) => {
      [a.ere_live.request.target, a.ere_live.request.predictors] = [
        a.ere_live.request.predictors[0],
        [a.ere_live.request.target],
      ];
    },
    (b, a) => {
      a.ere_live.request.profile_id = 'martin-monthly-cpi-unrate-diagnostic-v1';
    },
    (b, a) => {
      a.ere_message = 'Different';
    },
    (b, a) => {
      a.ere_code = null;
    },
    (b, a) => {
      a.ere_live.response.status = 'error';
    },
    (b, a) => {
      a.ere_live.response.result = null;
    },
    (b, a) => {
      a.ere_live = null;
    },
    (b, a) => {
      a.ere_status = 'blocked';
    },
    (b) => {
      b.claim_results[0].verdict = 'REFUTED';
    },
    (b) => {
      b.claim_results[0].claim.verification_check.left.series.push('CPIAUCNS');
    },
    (b) => {
      b.claim_results[0].claim.series_id = 'CPIAUCNS';
    },
    (b) => {
      b.claim_results[0].claim.unresolved_fields = ['metric'];
    },
    (b) => {
      b.argument.links[0].inference_kind = 'predictive';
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

test('validate the sample, equation and explanatory results', () => {
  const mutations = [
    (r) => {
      r.sample.observations = 301;
    },
    (r) => {
      r.sample.start = '1999-12-01';
      r.sample.observations = 310;
    },
    (r) => {
      r.sample.start = '2000-08-02';
    },
    (r) => {
      r.sample.frequency = 'QS';
    },
    (r) => {
      r.data_vintage = '2024-01-01';
    },
    (r) => {
      r.data_vintage = '2026-02-30';
    },
    (r) => {
      r.equation.target.series_id = 'PAYEMS';
    },
    (r) => {
      r.equation.terms.reverse();
    },
    (r) => {
      r.equation.terms[0].transform = 'yoy';
    },
    (r) => {
      r.equation.terms[1].coefficients.pop();
    },
    (r) => {
      r.equation.terms.push({ ...r.equation.terms[1] });
    },
    (r) => {
      r.equation.constant = 'NaN';
    },
    (r) => {
      r.equation.text = '';
    },
    (r) => {
      r.explanatory[0].series_id = 'PAYEMS';
    },
    (r) => {
      r.explanatory[0].relevant = true;
    },
    (r) => {
      r.explanatory[0].direction = 'negative';
    },
    (r) => {
      r.explanatory.push({ ...r.explanatory[0], series_id: 'PCE' });
    },
    (r) => {
      r.causal_status = 'established';
    },
    (r) => {
      r.extra_truth_probability = 1;
    },
  ];
  for (const mutation of mutations) {
    const body = ereReceipt();
    mutation(body.relationships[0].ere_live.response.result);
    assert.equal(isLiveAnalysis(body), false, mutation.toString());
  }
});

test('direction must follow the sign of a relevant series long-run effect', () => {
  const mutations = [
    (item) => {
      item.direction = 'positive';
    },
    (item) => {
      item.direction = null;
    },
    (item) => {
      item.long_run_effect = 0;
    },
    (item) => {
      item.long_run_effect = Number.POSITIVE_INFINITY;
    },
    (item) => {
      item.relevant = false;
    },
  ];
  for (const mutation of mutations) {
    const body = ereReceipt('completed', { relevant: ['CPIAUCSL'] });
    mutation(body.relationships[0].ere_live.response.result.explanatory[0]);
    assert.equal(isLiveAnalysis(body), false, mutation.toString());
  }
  const unstable = ereReceipt('completed', { relevant: ['CPIAUCSL'] });
  Object.assign(
    unstable.relationships[0].ere_live.response.result.explanatory[0],
    {
      direction: null,
      long_run_effect: null,
    },
  );
  assert.ok(isLiveAnalysis(unstable));
  assert.ok(
    render(unstable).includes('no long-run direction could be determined'),
  );
});

test('jointly asserted premises are judged together and reported one by one', () => {
  const body = ereReceipt('completed', {
    premises: ['CPIAUCSL', 'INDPRO'],
    relevant: ['INDPRO'],
  });
  assert.ok(isLiveAnalysis(body));
  const html = render(body);
  for (const label of [
    'Past values of CPIAUCSL added no clear explanatory value for UNRATE.',
    'Past values of INDPRO helped explain UNRATE, with a negative long-run relationship.',
    'CPIAUCSL and INDPRO entered one model of UNRATE together',
    'INDPRO: -0.167',
  ])
    assert.ok(html.includes(label), label);
  assert.equal(pills(html).length, 2);
});

test('premises checking the same series enter the fit once', () => {
  const body = ereReceipt('completed', { premises: ['CPIAUCSL', 'CPIAUCSL'] });
  assert.deepEqual(body.relationships[0].ere_live.request.predictors, [
    'CPIAUCSL',
  ]);
  assert.ok(isLiveAnalysis(body));
});

test('reject joint records that drop, reorder or add explanatory series', () => {
  const joint = () =>
    ereReceipt('completed', {
      premises: ['CPIAUCSL', 'INDPRO'],
      relevant: ['CPIAUCSL', 'INDPRO'],
    });
  const mutations = [
    (b, a) => a.ere_live.request.predictors.reverse(),
    (b, a) => a.ere_live.request.predictors.pop(),
    (b, a) => a.ere_live.request.predictors.push('PCE'),
    (b, a) => {
      a.ere_live.request.premise_statement_ids = ['C1'];
    },
    (b) => {
      b.argument.links[0].premise_combination = 'any_of';
    },
    (b, a) => a.ere_live.response.result.explanatory.reverse(),
    (b, a) => {
      const terms = a.ere_live.response.result.equation.terms;
      [terms[0], terms[1]] = [terms[1], terms[0]];
    },
  ];
  for (const mutation of mutations) {
    const body = joint();
    mutation(body, body.relationships[0]);
    assert.equal(isLiveAnalysis(body), false, mutation.toString());
  }
});

test('stated direction and transform do not change the mapped series', () => {
  const body = ereReceipt();
  body.claim_results[1].claim.verification_check.direction = -1;
  body.claim_results[0].claim.verification_check.direction = -1;
  body.claim_results[0].claim.verification_check.left.transform = 'yoy';
  assert.ok(isLiveAnalysis(body));
});

test('local blocked, unsupported and unavailable assessments need no record', () => {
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
      ere_live: null,
      ere_code: 'not_available',
      ere_message: 'No applicable diagnostic.',
    });
    assert.ok(isLiveAnalysis(body), `${gate}/${status}`);
    assert.deepEqual(pills(render(body)), []);
  }
});
