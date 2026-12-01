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

test('running copy follows actual server work, not the order of queued stages', () => {
  const job = discussionJob({ status: 'running' });
  job.stages = [
    { id: 'classify:comment_2', status: 'pending' },
    { id: 'verify:post', status: 'running' },
  ];
  assert.match(discussionStatusSummary(job), /^Checking facts\./);
  for (const [id, label] of [
    ['classify:post', 'Understanding input'],
    ['assemble', 'Bringing the evidence together'],
    ['support', 'Preparing cases'],
    ['arbiter', 'Preparing assessment'],
  ]) {
    job.stages = [{ id, status: 'running' }];
    assert.ok(discussionStatusSummary(job).startsWith(`${label}.`));
  }
  job.stages = [{ id: 'arbiter', status: 'pending' }];
  assert.match(discussionStatusSummary(job), /^Waiting for the next step\./);
});

test('concurrent stages are described once per phase and terminal status wins', () => {
  const job = discussionJob({ status: 'running' });
  job.stages = [
    { id: 'classify:comment_2', status: 'running' },
    { id: 'verify:post', status: 'running' },
    { id: 'verify:comment_1', status: 'running' },
  ];
  assert.match(
    discussionStatusSummary(job),
    /^Understanding input · Checking facts\./,
  );
  job.status = 'cancel_requested';
  assert.match(discussionStatusSummary(job), /^Stopping the job\./);
  job.status = 'failed';
  assert.match(
    discussionStatusSummary(job),
    /^The job stopped with an error\./,
  );
});
