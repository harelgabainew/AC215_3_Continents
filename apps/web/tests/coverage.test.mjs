import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  statementChecks,
  sourceStatementChecks,
  evidenceCoverage,
  contributionCheckSummary,
  contributionGaps,
} from '../features/evidence/coverage.ts';
import { classificationTags } from '../features/discussion/classification-tags.ts';
import { classification, discussionJob } from './discussion-fixtures.mjs';
import { loadComponent } from './render-component.mjs';
const Coverage = await loadComponent(
  new URL('../features/evidence/EvidenceCoverage.tsx', import.meta.url),
);
const Tags = await loadComponent(
  new URL('../features/discussion/ClassificationTags.tsx', import.meta.url),
);
const examples = JSON.parse(
  readFileSync(
    new URL('../../../tests/fixtures/jev/responses.json', import.meta.url),
  ),
);
const render = (props) => renderToStaticMarkup(createElement(Coverage, props));

test('discussion preparation contributes unresolved statements, never numerical verdicts', () => {
  const job = JSON.parse(
    readFileSync(
      new URL(
        '../../../packages/contracts/examples/discussion_job.waiting.json',
        import.meta.url,
      ),
    ),
  );
  const before = structuredClone(job);
  const checks = job.result.sources.flatMap(sourceStatementChecks);
  const coverage = evidenceCoverage(checks);
  assert.ok(coverage.total > 0);
  assert.equal(coverage.numerical, 0);
  assert.equal(coverage.counts.supported, 0);
  assert.ok(coverage.counts.clarification > 0);
  assert.ok(coverage.counts.not_checked > 0);
  assert.doesNotMatch(
    render({ sources: job.result.sources }),
    /No extracted statements are available/,
  );
  assert.deepEqual(job, before);
});

test('coverage counts statement results, not the whole argument, and preserves its input', () => {
  const response = structuredClone(examples['ARG-006']);
  const before = structuredClone(response);
  const coverage = evidenceCoverage(statementChecks(response));
  assert.equal(coverage.total, 2);
  assert.equal(coverage.numerical, 2);
  assert.equal(coverage.counts.refuted, 1);
  assert.equal(coverage.counts.supported, 1);
  assert.match(render({ response }), /One factual claim is refuted/);
  assert.match(
    render({ response }),
    /does not establish the asserted relationship/,
  );
  assert.deepEqual(response, before);
});
test('partial grounding retains the unresolved denominator and exact status', () => {
  const response = examples['ARG-019'];
  const coverage = evidenceCoverage(statementChecks(response));
  assert.equal(coverage.total, 3);
  assert.equal(coverage.numerical, 1);
  assert.equal(coverage.counts.clarification, 2);
  assert.match(
    render({ response }),
    /1 of 3 extracted statements has a completed numerical check/,
  );
  assert.match(render({ response }), /Some wording needs review/);
});
test('verified execution alone is not a numerical check; missing observations do not become supported', () => {
  const response = structuredClone(examples['ARG-006']);
  const fact = response.claim_results[0];
  fact.verdict = 'INSUFFICIENT_EVIDENCE';
  fact.calculation = null;
  fact.observations = [];
  const coverage = evidenceCoverage(statementChecks(response));
  assert.equal(coverage.numerical, 1);
  assert.equal(coverage.counts.insufficient, 1);
});
test('unbound numerical output cannot increase attributed coverage or supported counts', () => {
  const source = discussionJob().result.sources[0];
  source.mentions = source.mentions.map((m) => ({
    ...m,
    binding_status: 'withheld',
    statement_id: null,
  }));
  const coverage = evidenceCoverage(
    statementChecks(source.analysis, source.mentions),
  );
  assert.equal(coverage.total, 2);
  assert.equal(coverage.numerical, 0);
  assert.equal(coverage.counts.unattributed, 2);
  assert.equal(coverage.counts.supported, 0);
  assert.match(contributionCheckSummary(source), /Attribution unresolved/);
});
test('empty, pending, failed and finished nonfactual contributions remain distinct', () => {
  const source = discussionJob().result.sources[1];
  assert.equal(
    contributionCheckSummary(source),
    'No factual assertion extracted',
  );
  source.status = 'pending';
  assert.equal(contributionCheckSummary(source), 'Not analyzed yet');
  assert.match(render({ sources: [source] }), /not fully analyzed/);
  assert.doesNotMatch(
    render({ sources: [source] }),
    /completed contribution has no extracted/,
  );
  source.status = 'error';
  assert.equal(
    contributionCheckSummary(source),
    'Factual analysis unavailable',
  );
  // The service marks a source partial when any classifier choice is below
  // its threshold. An uncertain tag leaves a question with no claims intact.
  source.status = 'partial';
  source.classification = {
    ...source.classification,
    status: 'partial',
    uncertainties: ['classification:stance: low_selected_probability'],
  };
  assert.equal(
    contributionCheckSummary(source),
    'No factual assertion extracted',
  );
  assert.doesNotMatch(render({ sources: [source] }), /not fully analyzed/);
  // Unsure how many claims it makes: then the extraction itself needs review.
  source.classification.uncertainties.push(
    'classification:count: low_selected_probability',
  );
  assert.equal(contributionCheckSummary(source), 'Extraction needs review');
  assert.match(
    render({ sources: [source] }),
    /No extracted statements are available/,
  );
});
test('classifier confidence alone is not an analysis gap; unresolved checks are', () => {
  // Every claim bound and checked, but one span boundary choice was below the
  // classifier threshold, so the service reported the source as partial.
  const source = discussionJob().result.sources[0];
  source.status = 'partial';
  source.classification = {
    ...source.classification,
    status: 'partial',
    uncertainties: ['spans:end_2: low_selected_probability'],
  };
  source.analysis.argument.status = 'partial';
  const checked = contributionGaps(source);
  assert.equal(checked.incomplete, false);
  assert.equal(checked.unresolved, 0);
  assert.equal(checked.extractionReview, false);
  // A claim that needs clarification under uncertain extraction is flagged.
  const execution = source.analysis.executions[0];
  execution.status = 'needs_clarification';
  source.analysis.claim_results = source.analysis.claim_results.filter(
    (fact) => fact.claim.claim_id !== execution.result_id,
  );
  execution.result_id = null;
  const unresolved = contributionGaps(source);
  assert.equal(unresolved.clarification, 1);
  assert.equal(unresolved.extractionReview, true);
  assert.equal(unresolved.incomplete, false);
  // Unattributed statements outside numerical verification are not gaps.
  const opinion = discussionJob().result.sources[0];
  opinion.mentions = opinion.mentions.map((m) => ({
    ...m,
    binding_status: 'unmatched',
    statement_id: null,
  }));
  opinion.analysis.executions.forEach((e) => {
    e.status = 'skipped';
    e.result_id = null;
  });
  opinion.analysis.claim_results = [];
  assert.equal(contributionGaps(opinion).unresolved, 0);
  // A check that could not run, and a recorded error, are.
  source.analysis.executions[0].status = 'provider_error';
  assert.equal(contributionGaps(source).unavailable, 1);
  source.error_code = 'RECOVERY_UNAVAILABLE';
  assert.equal(contributionGaps(source).incomplete, true);
});
test('provider failure and skipped executions have their own counts and are not clarification', () => {
  const response = structuredClone(examples['ARG-006']);
  response.claim_results = [];
  response.executions.forEach((e, i) => {
    e.result_id = null;
    e.status = i ? 'skipped' : 'provider_error';
  });
  const coverage = evidenceCoverage(statementChecks(response));
  assert.equal(coverage.numerical, 0);
  assert.equal(coverage.counts.unavailable, 1);
  assert.equal(coverage.counts.skipped, 1);
  assert.equal(coverage.counts.clarification, 0);
});
test('lookup uses execution result IDs and does not borrow another statement result', () => {
  const response = structuredClone(examples['ARG-006']);
  const first = response.claim_results[0];
  first.claim.claim_id = 'different-result-id';
  response.executions.find((e) => e.statement_id === 'C1').result_id =
    'different-result-id';
  const checks = statementChecks(response);
  assert.equal(checks[0].fact, first);
  assert.notEqual(checks[1].fact, first);
});
test('tags preserve overlapping content, use main-post stance and never become factual verdicts', () => {
  const c = {
    ...classification(),
    stance: 'refutes',
    content_types: [
      'argument',
      'factual_assertion',
      'opinion',
      'question',
      'reaction',
    ],
    inflammatory_present: true,
  };
  const before = structuredClone(c),
    tags = classificationTags(c).map((t) => t.label);
  assert.deepEqual(tags, [
    'Opposes main post',
    'Argument',
    'Factual statement',
    'Opinion',
    'Question',
    'Reaction',
    'Inflammatory language',
  ]);
  assert.ok(
    !classificationTags(c, true).some((t) => t.label.includes('main post')),
  );
  assert.ok(!tags.includes('Refuted'));
  assert.deepEqual(c, before);
  const html = renderToStaticMarkup(createElement(Tags, { classification: c }));
  assert.match(html, /aria-label="Comment classification"/);
});
test('unknown and low-probability fields are visible even when the selected answer was no', () => {
  const c = {
    ...classification(),
    status: 'partial',
    stance: 'supports',
    content_types: [],
    inflammatory_present: false,
    uncertainties: [
      'classification:stance:low_selected_probability',
      'classification:type_opinion:low_selected_probability',
      'classification:inflammatory:low_selected_probability',
    ],
  };
  const tags = classificationTags(c).map((t) => t.label);
  assert.ok(tags.includes('Position unclear'));
  assert.ok(tags.includes('Opinion · uncertain'));
  assert.ok(tags.includes('Language flag unknown'));
  assert.ok(!tags.includes('Supports main post'));
  c.uncertainties = ['spans:slot_1:low_selected_probability'];
  assert.ok(
    classificationTags(c).some((t) => t.label === 'Supports main post'),
  );
});
test('unavailable classification does not display default neutral or absent-language labels', () => {
  const c = { ...classification(), status: 'unavailable' };
  assert.deepEqual(classificationTags(c), [
    { label: 'Classification unavailable', uncertain: true },
  ]);
});
