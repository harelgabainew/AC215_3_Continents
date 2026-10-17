import assert from 'node:assert/strict';
import test from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  evidenceSummary,
  liveGraph,
  matchesReviewFilter,
  perspectivePackage,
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
const renderWorkspace = (response, overrides = {}) =>
  renderToStaticMarkup(
    createElement(Workspace, {
      response,
      context: contextFor(response),
      included: true,
      step: 1,
      onInclude: noop,
      onReplace: noop,
      onNavigate: noop,
      onNew: noop,
      onLockChange: noop,
      ...overrides,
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
    'Include C1 in perspectives',
    'Original comment',
    'Edit input',
    'Compare the cases',
  ])
    assert.ok(html.includes(label), label);
  assert.match(html, /class="evidence-summary"/);
  assert.match(html, /3.9 Percent/);
  assert.match(html, /4.1 Percent/);
  assert.match(html, /Change: 0.2 percentage points/);
  assert.doesNotMatch(html, /Bundled demo fixture|Illustrative fixture/);
});

test('evidence map renders the original source, claim, evidence/calculation and question layout', () => {
  const response = receipt();
  const context = contextFor(response);
  const html = renderToStaticMarkup(
    createElement(EvidenceMap, {
      response,
      context,
      included: true,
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
    const graph = liveGraph(response, contextFor(response), true);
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

test('inclusion changes both selected evidence pools without changing verdict or observations', () => {
  const response = receipt();
  const before = structuredClone(response);
  const included = perspectivePackage(response, true);
  assert.deepEqual(included.support.evidenceIds, included.refute.evidenceIds);
  assert.equal(included.sharedEvidenceIds.length, 2);
  const excluded = perspectivePackage(response, false);
  assert.deepEqual(excluded.support.evidenceIds, []);
  assert.deepEqual(excluded.refute.evidenceIds, []);
  assert.deepEqual(response, before);
  const html = renderWorkspace(response, { included: false });
  assert.match(html, /0 included in perspectives/);
  assert.match(html, /Excluded from perspectives/);
  assert.match(html, /class="verdict supported"/);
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

test('Perspectives stays accessible with its controls and accurate backend gaps', () => {
  const html = renderWorkspace(receipt(), { step: 2 });
  for (const text of [
    'Supporting case',
    'Opposing case',
    'Arbiter synthesis',
    'Swap sides',
    'shared sources',
    'Limitations',
    'Inspect claim breakdown',
    'Back to claims',
    'New discussion',
  ])
    assert.ok(html.includes(text), text);
  assert.match(html, /Support agent is not implemented/);
  assert.match(html, /Refute agent is not implemented/);
  assert.match(html, /Synthesis is not connected yet/);
  assert.doesNotMatch(
    html,
    /Higher income in dollars|Less purchasing power|Nominal household income rises/,
  );
});
