import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { isLiveAnalysis } from '../api/contracts.ts';
import { loadComponent } from './render-component.mjs';
const examples = JSON.parse(
  readFileSync(
    new URL('../../../tests/fixtures/jev/responses.json', import.meta.url),
  ),
);
// Preserve the historical recordings; exercise them under the current envelope.
for (const body of Object.values(examples)) body.schema_version = '0.10.0';
const Workspace = await loadComponent(
  new URL('../features/workspace/LiveWorkspace.tsx', import.meta.url),
);
const Review = await loadComponent(
  new URL('../features/evidence/LiveClaimReview.tsx', import.meta.url),
);
const noop = () => {};
function render(response, context = {}) {
  return renderToStaticMarkup(
    createElement(Workspace, {
      response,
      context: {
        originalText: response.submitted_text,
        question: '',
        sourceUrl: '',
        ...context,
      },
      onReplace: noop,
      onNavigate: noop,
      onNew: noop,
      onLockChange: noop,
    }),
  );
}

test('all recorded argument responses satisfy the browser contract and render', () => {
  for (const [id, body] of Object.entries(examples)) {
    assert.ok(isLiveAnalysis(body), id);
    const html = render(body);
    assert.ok(html.includes('One person'), id);
    for (const statement of body.argument.statements)
      assert.ok(html.includes(`argument-${statement.id}`), id);
  }
});

test('mixed factual results remain separate from the relationship', () => {
  const html = render(examples['ARG-006']);
  for (const label of [
    'Supported',
    'Refuted',
    'Factual checks failed',
    'View evidence for C1',
    'View evidence for C2',
  ])
    assert.ok(html.includes(label), label);
  assert.ok(!html.includes('Argument true'));
  assert.ok(!html.includes('Evidence map'));
});

test('selected C2 evidence never shows C1 calculation or metric', () => {
  const response = examples['ARG-006'];
  const html = renderToStaticMarkup(
    createElement(Review, {
      response,
      selectedResult: response.claim_results[1],
    }),
  );
  assert.ok(html.includes('Unemployment Rate'));
  assert.ok(html.includes('6.1'));
  assert.ok(!html.includes('Consumer Price Index'));
  assert.ok(!html.includes('-1.225924'));
});

test('the evidence drawer preserves inherited context for the selected claim', () => {
  const response = examples['EDGE-026'];
  const inherited = response.executions.find(
    (row) => row.statement_id === 'C2',
  ).resolved_text;
  const review = (id) =>
    renderToStaticMarkup(
      createElement(Review, {
        response,
        selectedResult: response.claim_results.find(
          (result) => result.claim.claim_id === id,
        ),
      }),
    );

  assert.ok(
    review('C2').includes(
      `<dt>With inherited context</dt><dd>${inherited}</dd>`,
    ),
  );
  assert.ok(!review('C1').includes('With inherited context'));
});

test('zero claims, overflow and an unresolved claim remain usable without dummy results', () => {
  assert.ok(
    render(examples['EDGE-007']).includes('No checkable economic proposition'),
  );
  assert.ok(
    render(examples['EDGE-050']).includes('no claims were silently dropped'),
  );
  assert.ok(render(examples['EDGE-047']).includes('Needs clarification'));
  assert.equal(examples['EDGE-007'].claim_results.length, 0);
});

test('reject invalid graph spans, references, orphan results and fabricated passed gates', () => {
  const mutations = [
    (b) => b.argument.statements[0].start++,
    (b) => (b.argument.statements[0].text = 'invented'),
    (b) => (b.argument.statements[1].id = 'C1'),
    (b) => (b.executions[0].result_id = 'C2'),
    (b) => b.executions.pop(),
    (b) => b.claim_results.push(b.claim_results[0]),
    (b) => (b.argument.links[0].premise_ids = ['C99']),
    (b) => (b.relationships[0].required_statement_ids = ['C1', 'C1']),
    (b) => {
      b.relationships[0].gate = 'passed';
      b.relationships[0].ere_status = 'unavailable';
    },
    (b) => (b.relationships[0].assessment_status = 'causality_proved'),
  ];
  for (const mutate of mutations) {
    const body = structuredClone(examples['ARG-006']);
    mutate(body);
    assert.equal(isLiveAnalysis(body), false);
  }
});

test('passed gates reject unresolved date or subject context', () => {
  const body = structuredClone(examples['ARG-006']);
  body.argument.uncertainties = [];
  body.argument.coverage.model_assessment = 'complete';
  body.relationships[0].gate = 'passed';
  body.relationships[0].ere_status = 'unavailable';
  for (const result of body.claim_results) result.verdict = 'SUPPORTED';
  assert.ok(isLiveAnalysis(body));
  for (const field of ['date_context', 'subject_context']) {
    const broken = structuredClone(body);
    broken.argument.statements[0][field] = 'unresolved';
    assert.equal(isLiveAnalysis(broken), false, field);
  }
  body.argument.disjunction = ['C1', 'C2'];
  assert.equal(isLiveAnalysis(body), false, 'disjunction');
});

test('original wording and a safe source remain visible after parent edits', () => {
  const html = render(examples['ARG-006'], {
    originalText: 'Earlier wording',
    sourceUrl: 'https://example.org/argument',
  });
  assert.ok(html.includes('Original argument before edits'));
  assert.ok(html.includes('Earlier wording'));
  assert.ok(html.includes('https://example.org/argument'));
  assert.ok(html.includes('Source details'));
  assert.ok(
    !render(examples['ARG-006'], { sourceUrl: 'javascript:alert(1)' }).includes(
      'javascript:',
    ),
  );
});

test('extraction error is explicit and creates no factual verdict', () => {
  const body = structuredClone(examples['EDGE-007']);
  body.argument.status = 'error';
  const html = render(body);
  assert.ok(html.includes('Argument extraction could not be completed'));
  assert.ok(html.includes('no factual verdict was produced'));
  assert.ok(!html.includes('View evidence for C1'));
});
