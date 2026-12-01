import assert from 'node:assert/strict';
import test from 'node:test';
import { readFile } from 'node:fs/promises';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { isLiveAnalysis } from '../api/contracts.ts';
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
    createElement(Evidence, { assessment: body.relationships[0] }),
  );
  for (const text of [
    'Model fitted',
    'Retained in model',
    'negative long-run estimate',
    'not a correlation coefficient',
    'Inputs and transformations',
    'Report SHA-256',
  ])
    assert.ok(html.includes(text), text);
  assert.deepEqual(
    body.claim_results.map((x) => x.verdict),
    ['SUPPORTED', 'SUPPORTED'],
  );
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
