import assert from 'node:assert/strict';
import test from 'node:test';
import {
  initialWorkflow,
  workflowReducer as reduce,
} from '../state/workflow.ts';
import { receipt } from './live-fixtures.mjs';

test('mode switches discard evidence and reject late live results', () => {
  const result = receipt();
  const reviewed = reduce(initialWorkflow, {
    type: 'live-result',
    response: result,
  });
  assert.equal(reviewed.step, 1);
  const demo = reduce(reviewed, { type: 'mode', mode: 'discussion' });
  assert.equal(demo.liveAnalysis, null);
  assert.equal(demo.analysis, null);
  assert.equal(demo.step, 0);
  assert.equal(reduce(demo, { type: 'live-result', response: result }), demo);
  assert.equal(reduce(demo, { type: 'navigate', step: 2 }), demo);
});

test('rechecking preserves original input and inclusion while replacing evidence', () => {
  const first = receipt();
  const second = receipt({
    verdict: 'REFUTED',
    observations: [],
    calculation: null,
  });
  second.submitted_text = second.claim_results[0].claim.claim_text =
    'A revised claim';
  let state = reduce(initialWorkflow, {
    type: 'context',
    context: { question: 'Question' },
  });
  state = reduce(state, { type: 'live-result', response: first });
  state = reduce(state, { type: 'include', included: false });
  state = reduce(state, {
    type: 'live-result',
    response: second,
    replace: true,
  });
  assert.equal(state.liveAnalysis, second);
  assert.equal(state.liveText, second.submitted_text);
  assert.equal(state.liveContext.originalText, first.submitted_text);
  assert.equal(state.liveContext.question, 'Question');
  assert.equal(state.liveIncluded, false);
});

test('editing input and starting again cannot retain a previous verdict', () => {
  const reviewed = reduce(initialWorkflow, {
    type: 'live-result',
    response: receipt(),
  });
  const edited = reduce(reviewed, { type: 'live-text', text: 'Changed input' });
  assert.equal(edited.liveAnalysis, null);
  assert.equal(reduce(edited, { type: 'navigate', step: 1 }), edited);
  const reset = reduce(reviewed, { type: 'reset', mode: 'claim' });
  assert.equal(reset.mode, 'claim');
  assert.equal(reset.liveAnalysis, null);
  assert.equal(reset.liveText, '');
  assert.equal(reset.liveContext.originalText, '');
});

test('a submitted claim waits on Claims & evidence until its result arrives', () => {
  const pending = reduce(initialWorkflow, { type: 'live-pending' });
  assert.equal(pending.step, 1);
  assert.equal(pending.liveAnalysis, null);
  // The pending step does not unlock free navigation without a result.
  assert.equal(reduce(pending, { type: 'navigate', step: 2 }).step, 1);
  const done = reduce(pending, { type: 'live-result', response: receipt() });
  assert.equal(done.step, 1);
  assert.ok(done.liveAnalysis);
  const discussion = reduce(initialWorkflow, {
    type: 'mode',
    mode: 'discussion_live',
  });
  assert.equal(reduce(discussion, { type: 'live-pending' }), discussion);
});
