import assert from 'node:assert/strict';
import test from 'node:test';
import {
  discussionDisplayStatus,
  discussionGaps,
  discussionStatusSummary,
  discussionStatusTitle,
  failedStepsNotice,
  reportUnavailableReason,
} from '../features/discussion/status-copy.ts';
import { discussionJob, role } from './discussion-fixtures.mjs';

test('report failures distinguish withheld prose from a missing dependent comparison', () => {
  assert.match(
    reportUnavailableReason({
      status: 'unavailable',
      error_code: 'BUDGET_EXHAUSTED',
    }),
    /usage limit.*not a verdict/,
  );
  assert.match(
    reportUnavailableReason({
      status: 'rejected',
      error_code: 'inference_kind_upgrade_rejected',
    }),
    /cause-and-effect wording.*extracted argument/,
  );
  assert.match(
    reportUnavailableReason({
      status: 'rejected',
      error_code: 'uncited_number_rejected',
    }),
    /number.*cited evidence.*withheld/,
  );
  assert.match(
    reportUnavailableReason({
      status: 'unavailable',
      error_code: 'case_unavailable',
    }),
    /comparison needs both cases/,
  );
  assert.match(
    reportUnavailableReason({ status: 'rejected', error_code: 'future_guard' }),
    /evidence or format checks/,
  );
  assert.equal(
    reportUnavailableReason({ status: 'unavailable' }),
    'The report could not be completed.',
  );
});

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
  job.result.sources[1] = {
    ...job.result.sources[1],
    status: 'partial',
    error_code: 'RECOVERY_UNAVAILABLE',
  };
  assert.deepEqual(discussionGaps(job), [
    '2 generated reports were not accepted',
    '1 contribution could only be partly analyzed',
  ]);
  assert.match(
    discussionStatusSummary(job),
    /^Finished, but 2 generated reports were not accepted and 1 contribution could only be partly analyzed\./,
  );
});

test('low classifier confidence alone does not read as gaps; unresolved claims do', () => {
  const job = discussionJob();
  job.stages = job.stages.map((s) => ({ ...s, status: 'completed' }));
  job.result.roles = {
    support: role('support', 'completed'),
    oppose: role('oppose', 'completed'),
    arbiter: role('arbiter', 'completed'),
  };
  // The service marks every source partial when a classifier choice is unsure.
  for (const source of job.result.sources) {
    source.status = 'partial';
    source.classification = {
      ...source.classification,
      status: 'partial',
      uncertainties: ['classification:count: low_selected_probability'],
    };
  }
  assert.deepEqual(discussionGaps(job), []);
  assert.equal(discussionDisplayStatus(job), 'completed');
  assert.equal(
    discussionStatusSummary({ ...job, status: discussionDisplayStatus(job) }),
    'Every step finished. Review the evidence below.',
  );
  const post = job.result.sources[0].analysis;
  const execution = post.executions[0];
  execution.status = 'needs_clarification';
  post.claim_results = post.claim_results.filter(
    (fact) => fact.claim.claim_id !== execution.result_id,
  );
  execution.result_id = null;
  assert.deepEqual(discussionGaps(job), ['1 claim needs clarification']);
  assert.equal(discussionDisplayStatus(job), 'partial');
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

test('failed steps say why; the usage limit is named, not shown as a code', () => {
  const job = discussionJob();
  assert.equal(failedStepsNotice(job), null);
  job.stages[0] = {
    ...job.stages[0],
    status: 'failed',
    error_code: 'BUDGET_EXHAUSTED',
  };
  const limit = failedStepsNotice(job);
  assert.match(limit.title, /daily usage limit/);
  assert.match(limit.detail, /^1 step could not run/);
  assert.match(limit.detail, /resets at 00:00 UTC/);
  job.stages[0].error_code = 'JOB_DEADLINE';
  assert.match(failedStepsNotice(job).detail, /JOB_DEADLINE/);
});
