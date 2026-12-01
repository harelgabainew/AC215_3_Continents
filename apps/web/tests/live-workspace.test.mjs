import assert from 'node:assert/strict';
import test from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  evidenceSummary,
  liveGraph,
  matchesReviewFilter,
} from '../features/review/model.ts';
import { annualReceipt, receipt } from './live-fixtures.mjs';
import { loadComponent } from './render-component.mjs';

const contextFor = (response) => ({
  question: 'Did U.S. unemployment increase?',
  sourceUrl: 'https://example.org/comment',
  originalText: response.submitted_text,
});
const noop = () => {};
const url = new URL('../features/workspace/LiveWorkspace.tsx', import.meta.url);
const Workspace = await loadComponent(url);
const EvidenceMap = await loadComponent(url, 'LiveEvidenceMap');
const renderWorkspace = (response) =>
  renderToStaticMarkup(
    createElement(Workspace, {
      response,
      context: contextFor(response),
      onReplace: noop,
      onNavigate: noop,
      onNew: noop,
      onLockChange: noop,
    }),
  );

test('live claim review retains the original controls and compact evidence row', () => {
  const response = receipt();
  const html = renderWorkspace(response);
  for (const label of [
    'What does the evidence say?',
    'Did U.S. unemployment increase?',
    'Claim review',
    'Evidence map',
    'With evidence',
    'Unresolved',
    'Edit C1',
    'Original comment',
    'Edit input',
    'New claim',
  ])
    assert.ok(html.includes(label), label);
  assert.match(html, /class="evidence-summary"/);
  assert.match(html, /3.9 Percent/);
  assert.match(html, /4.1 Percent/);
  assert.match(html, /Change: 0.2 percentage points/);
  assert.doesNotMatch(html, /Bundled demo fixture|Illustrative fixture/);
  assert.doesNotMatch(html, /Compare the cases|Include C1 in perspectives/);
});

test('evidence map renders the original source, claim, evidence/calculation and question layout', () => {
  const response = receipt();
  const context = contextFor(response);
  const html = renderToStaticMarkup(
    createElement(EvidenceMap, {
      response,
      context,
      onClaim: noop,
      onEvidence: noop,
    }),
  );
  for (const text of [
    'From source to conclusion',
    'ORIGINAL DISCUSSION',
    'CANONICAL CLAIM',
    'EVIDENCE &amp; CALCULATION',
    'CENTRAL QUESTION',
    'Includes calculation K-E1',
    '5 nodes',
    '4 relations',
  ])
    assert.ok(html.includes(text), text);
  assert.match(html, /submitted as/);
  assert.doesNotMatch(html, /extracted from/);
});

test('graph references actual observations, has no dangling edges and does not invent missing evidence', () => {
  for (const response of [
    receipt(),
    annualReceipt(),
    receipt({
      eligibility: 'ambiguous',
      verdict: null,
      observations: [],
      calculation: null,
    }),
  ]) {
    const graph = liveGraph(response, contextFor(response));
    const ids = new Set(graph.nodes.map((node) => node.id));
    assert.equal(ids.size, graph.nodes.length);
    graph.edges.forEach((edge) => {
      assert.ok(ids.has(edge.from));
      assert.ok(ids.has(edge.to));
    });
    const evidence = graph.nodes.find((node) => node.id === 'E1');
    if (response.claim_results[0].observations.length)
      assert.deepEqual(
        evidence.data.observation_ids,
        response.claim_results[0].observations.map((o) => o.observation_id),
      );
    else assert.ok(!evidence && !ids.has('K-E1'));
  }
});

test('filters distinguish a missing conclusion from a refuted claim', () => {
  assert.equal(
    matchesReviewFilter(receipt({ verdict: 'REFUTED' }), 'Unresolved'),
    false,
  );
  assert.equal(
    matchesReviewFilter(
      receipt({ verdict: 'INSUFFICIENT_EVIDENCE' }),
      'Unresolved',
    ),
    true,
  );
  const ambiguous = receipt({
    eligibility: 'ambiguous',
    verdict: null,
    observations: [],
    calculation: null,
  });
  assert.equal(matchesReviewFilter(ambiguous, 'With evidence'), false);
  assert.equal(matchesReviewFilter(ambiguous, 'Unresolved'), true);
  assert.equal(matchesReviewFilter(ambiguous, 'All'), true);
});

test('compact summaries retain missing values and annual context without recomputing', () => {
  const response = receipt();
  response.claim_results[0].observations[0].value = null;
  response.claim_results[0].observations[1].value = '0.000000';
  response.claim_results[0].calculation.result = '0.200000';
  const summary = evidenceSummary(response);
  assert.match(summary.values, /Missing observation/);
  assert.match(summary.values, /0.000000 Percent/);
  assert.equal(summary.change, '0.200000 percentage points');
  assert.match(evidenceSummary(annualReceipt()).values, /24 observations/);
});
