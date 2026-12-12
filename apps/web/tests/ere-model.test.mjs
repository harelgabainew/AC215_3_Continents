import assert from 'node:assert/strict';
import test from 'node:test';
import { readFile } from 'node:fs/promises';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { isLiveAnalysis } from '../api/contracts.ts';
import { compareClaimWithModel } from '../features/workspace/ere-claim-comparison.ts';
import { loadComponent } from './render-component.mjs';
const fixture = JSON.parse(
  await readFile(
    new URL('../../../tests/fixtures/ere-model-analysis.json', import.meta.url),
    'utf8',
  ),
);
const Evidence = await loadComponent(
  new URL('../features/workspace/ERERelationshipEvidence.tsx', import.meta.url),
);
const fresh = () => structuredClone(fixture);

test('versioned model receipt renders meaning and retains independent factual checks', () => {
  const body = fresh();
  assert.ok(isLiveAnalysis(body));
  const html = renderToStaticMarkup(
    createElement(Evidence, {
      assessment: body.relationships[0],
      claimResults: body.claim_results,
    }),
  );
  for (const text of [
    'Historical model flow',
    'Different measures',
    'Helped explain',
    'opposite direction',
    'Claimed level fell',
    'monthly growth (%)',
    '4 other inputs held fixed',
    'Data and transformations',
    'When it grew faster',
    'it tended to grow more slowly',
    'over the following months, on balance',
    'association, not causation',
    'Report SHA-256',
  ])
    assert.ok(html.includes(text), text);
  assert.deepEqual(
    body.claim_results.map((x) => x.verdict),
    ['SUPPORTED', 'SUPPORTED'],
  );
});

test('direction comparison uses the verified quantity and dates', () => {
  const body = fresh();
  const {
    request,
    response: { result: fit },
  } = body.relationships[0].ere_model;
  const compare = () => compareClaimWithModel(fit, request, body.claim_results);
  assert.equal(compare().comparison.state, 'different-measures');
  assert.equal(compare().outcome.direction, 'lower');

  // Exercise level-based comparisons without altering the saved API fixture.
  for (const variable of fit.variables) variable.transform = 'level';
  const input = fit.explanatory[0];
  assert.equal(compare().comparison.state, 'different');
  input.direction = 'positive';
  assert.equal(compare().comparison.state, 'aligned');

  const outcome = body.claim_results[1].claim.verification_check;
  outcome.periods.reverse();
  outcome.operator = 'higher';
  assert.equal(compare().comparison.state, 'aligned');
  outcome.periods[0] = '2020-05';
  assert.equal(compare().comparison.state, 'different-periods');
  outcome.operator = 'same';
  assert.equal(compare().comparison.state, 'unclear-movement');

  input.direction = null;
  assert.equal(compare().comparison.state, 'no-estimate');
  input.relevant = false;
  assert.equal(compare().comparison.state, 'left-out');
});

test('partially comparable joint inputs never get an overall directional match', () => {
  const body = fresh();
  const {
    request,
    response: { result: fit },
  } = body.relationships[0].ere_model;
  for (const variable of fit.variables) variable.transform = 'level';
  fit.explanatory[0].direction = 'positive';
  const reply = structuredClone(body.claim_results[0]);
  reply.claim.claim_id = 'C3';
  reply.claim.verification_check.left.series = ['RSAFS'];
  request.premise_statement_ids.push('C3');
  request.predictors.push('RSAFS');
  body.claim_results.push(reply);
  fit.explanatory.push({ series_id: 'RSAFS', relevant: false });
  const compare = () =>
    compareClaimWithModel(fit, request, body.claim_results).comparison;
  assert.deepEqual(compare(), { state: 'partial', aligned: 1, different: 0 });
  Object.assign(fit.explanatory[1], { relevant: true, direction: 'negative' });
  assert.deepEqual(compare(), { state: 'mixed', aligned: 1, different: 1 });
});

test('new model guard rejects changed source identities, mixed versions and impossible summaries', () => {
  const mutations = [
    (b, a) => {
      a.ere_model.request.analysis_id = 'another';
    },
    (b, a) => {
      a.ere_model.request.predictors = ['UNRATE'];
    },
    (b, a) => {
      a.ere_model.request.premise_statement_ids = ['C2'];
    },
    (b, a) => {
      a.ere_model.response.schema_version = 'ere-service-4.0';
    },
    (b, a) => {
      a.gate = 'failed';
    },
    (b, a) => {
      a.ere_live = {};
    },
    (b, a) => {
      a.ere_model.response.result.explanatory[0].direction = 'positive';
    },
    (b, a) => {
      a.ere_model.response.result.explanatory[0].long_run_effect = 100;
    },
    (b, a) => {
      a.ere_model.response.result.sample.observations = 2;
    },
    (b, a) => {
      a.ere_model.response.result.diagnostics.ar_stable = false;
    },
    (b, a) => {
      a.ere_model.response.result.equation.terms[0].coefficients[0] += 1;
    },
    (b, a) => {
      a.ere_model.response.result.variables[0].series_id = 'UNRATE';
    },
  ];
  for (const change of mutations) {
    const b = fresh();
    change(b, b.relationships[0]);
    assert.equal(isLiveAnalysis(b), false, change.toString());
  }
});

test('typed service failure keeps original factual evidence readable', () => {
  const b = fresh();
  const a = b.relationships[0];
  Object.assign(a, {
    ere_status: 'error',
    ere_code: 'timeout',
    ere_message: 'Model time budget exceeded.',
  });
  a.ere_model.response = {
    schema_version: 'ere-service-3.0',
    status: 'error',
    code: 'timeout',
    message: a.ere_message,
    result: null,
  };
  assert.ok(isLiveAnalysis(b));
  const html = renderToStaticMarkup(createElement(Evidence, { assessment: a }));
  assert.ok(html.includes('Each claim keeps its own factual result'));
});
