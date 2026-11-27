import assert from 'node:assert/strict';
import test from 'node:test';
import {
  discussionGaps,
  discussionStatusSummary,
  discussionStatusTitle,
} from '../features/discussion/status-copy.ts';
import { discussionJob, role } from './discussion-fixtures.mjs';

test('finished jobs never read as still processing', () => {
  for (const status of ['completed', 'partial', 'failed', 'cancelled']) {
    const summary = discussionStatusSummary(discussionJob({ status }));
    assert.doesNotMatch(summary, /processing|running/i, status);
  }
  assert.equal(discussionStatusTitle('partial'), 'Analysis finished with gaps');
  assert.equal(discussionStatusTitle('running'), 'Analyzing the discussion');
});

test('a partial job names synthesis being off once, not as skipped steps', () => {
  // The fixture skips the three report stages because synthesis is disabled.
  const job = discussionJob();
  assert.deepEqual(discussionGaps(job), ['case generation is turned off']);
  assert.equal(
    discussionStatusSummary(job),
    'Finished, but case generation is turned off. Everything that did finish is shown below.',
  );
});

test('a partial job with every step done explains the incomplete results', () => {
  const job = discussionJob();
  job.stages = job.stages.map((s) => ({ ...s, status: 'completed' }));
  job.result.roles = {
    support: role('support', 'completed'),
    oppose: role('oppose', 'rejected'),
    arbiter: role('arbiter', 'rejected'),
  };
  job.result.sources[1] = { ...job.result.sources[1], status: 'partial' };
  assert.deepEqual(discussionGaps(job), [
    '2 generated reports were not accepted',
    '1 contribution could only be partly analyzed',
  ]);
  assert.match(
    discussionStatusSummary(job),
    /^Finished, but 2 generated reports were not accepted and 1 contribution could only be partly analyzed\./,
  );
});

test('a partial job without a known cause still says it finished', () => {
  const job = discussionJob();
  job.stages = job.stages.map((s) => ({ ...s, status: 'completed' }));
  job.result.roles = {
    support: role('support', 'completed'),
    oppose: role('oppose', 'completed'),
    arbiter: role('arbiter', 'completed'),
  };
  assert.deepEqual(discussionGaps(job), []);
  assert.match(discussionStatusSummary(job), /^Finished, but some results/);
});
