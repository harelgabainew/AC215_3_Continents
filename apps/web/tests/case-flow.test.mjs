import assert from 'node:assert/strict';
import test from 'node:test';
import { caseFlow, exits } from '../features/discussion/case-flow.ts';
import { caseCoverage, completedDiscussion } from './discussion-fixtures.mjs';

// Recorded post: C1 (inflation rose) refuted, C2 (unemployment rose)
// supported, and the "therefore" link L1 between them with a failed gate.
function flowFor(sides) {
  const job = completedDiscussion();
  job.result.case_coverage = caseCoverage(job, sides);
  return { job, flow: caseFlow(job.result) };
}

test('the ruling sorts checks by outcome and keeps every link open', () => {
  const { flow } = flowFor({ post: 'support', comment_1: 'oppose' });
  assert.deepEqual(
    flow.ledger.held.map((c) => c.key),
    ['post:C2'],
  );
  assert.deepEqual(
    flow.ledger.refuted.map((c) => c.key),
    ['post:C1'],
  );
  assert.deepEqual(
    flow.ledger.open.map((i) => [i.kind, i.key, i.gate]),
    [['link', 'post:L1', 'failed']],
  );
  const link = flow.ledger.open[0];
  assert.equal(link.connective, 'therefore');
  assert.deepEqual(
    link.premises.map((p) => p.key),
    ['post:C1'],
  );
  assert.equal(link.conclusion.key, 'post:C2');
  assert.equal(link.citationId, 'relationship:post:L1');
  assert.equal(flow.ledger.held[0].citationId, 'claim:post:C2');
  assert.equal(flow.ledger.held[0].value, '4.4% → 6.1%');
  assert.deepEqual(flow.ledger.held[0].sides, ['support']);
  assert.equal(
    flow.ledger.refuted[0].sentence,
    'The published data contradicts this claim.',
  );
});

test('each case carries only its own checks and its outcome strips', () => {
  const { flow } = flowFor({ post: 'support', comment_1: 'oppose' });
  const support = flow.cases.support;
  assert.deepEqual(
    support.people.map((p) => p.author),
    ['Post author'],
  );
  assert.equal(support.groups.length, 1);
  assert.equal(support.groups[0].links.length, 1);
  assert.deepEqual(support.exits, [
    { outcome: 'held', text: '1 of 2 facts hold' },
    { outcome: 'open', text: 'The link is not tested' },
    { outcome: 'refuted', text: '1 refuted' },
  ]);
  // The opposing comment has no checked statement.
  assert.deepEqual(flow.cases.oppose.groups, []);
  assert.deepEqual(flow.cases.oppose.exits, [
    { outcome: null, text: 'No factual checks on this side' },
  ]);
  assert.deepEqual(flow.noSide, []);
  assert.equal(flow.subject, 'the post');
});

test('a contribution with no side reaches the ruling but neither case', () => {
  const { flow } = flowFor({ comment_1: 'oppose' });
  assert.deepEqual(flow.cases.support.groups, []);
  assert.deepEqual(flow.noSide, ['Post author']);
  assert.deepEqual(flow.ledger.held[0].sides, []);
  assert.equal(flow.ledger.open.length, 1);
});

test('attribution-withheld checks and links are left out', () => {
  const job = completedDiscussion();
  job.result.sources[0].mentions = job.result.sources[0].mentions.filter(
    (m) => m.statement_id !== 'C1',
  );
  job.result.case_coverage = caseCoverage(job, { post: 'support' });
  const flow = caseFlow(job.result);
  assert.deepEqual(
    flow.ledger.held.map((c) => c.key),
    ['post:C2'],
  );
  assert.deepEqual(flow.ledger.refuted, []);
  assert.deepEqual(flow.ledger.open, []);
});

test('the target is marked with its checked statements and its link', () => {
  const { job, flow } = flowFor({ post: 'support' });
  assert.equal(
    flow.debate.segments.map((s) => s.text).join(''),
    job.result.target.text,
  );
  assert.deepEqual(
    flow.debate.segments.filter((s) => s.kind !== 'plain'),
    [
      {
        text: 'Inflation rose from January 2020 to January 2021',
        kind: 'statement',
      },
      { text: 'therefore', kind: 'link' },
      {
        text: 'unemployment rose from March 2020 to March 2021',
        kind: 'statement',
      },
    ],
  );
  assert.equal(flow.debate.label, 'The post under debate');
});

test('a topic that is not a contribution is quoted unmarked', () => {
  const job = completedDiscussion();
  job.result.case_coverage = caseCoverage(job, { post: 'support' });
  job.result.case_coverage.target_origin = 'user_topic';
  job.result.target = {
    ...job.result.target,
    source_id: null,
    author: null,
    text: 'Did inflation raise unemployment?',
  };
  const flow = caseFlow(job.result);
  assert.deepEqual(flow.debate.segments, [
    { text: 'Did inflation raise unemployment?', kind: 'plain' },
  ]);
  assert.equal(flow.debate.attributed, false);
  assert.equal(flow.subject, 'the topic');
});

test('outcome strips read naturally for whole and partial results', () => {
  const check = (outcome) => ({ outcome });
  assert.deepEqual(exits([check('held'), check('held')], 1), [
    { outcome: 'held', text: 'Both facts hold' },
    { outcome: 'open', text: 'The link is not tested' },
  ]);
  assert.deepEqual(exits([check('refuted')], 0), [
    { outcome: 'refuted', text: 'Its claim is refuted by the data' },
  ]);
  assert.deepEqual(exits([check('held'), check('open')], 2), [
    { outcome: 'held', text: '1 of 2 facts hold' },
    { outcome: 'open', text: '2 links are not tested · 1 unresolved' },
  ]);
});
