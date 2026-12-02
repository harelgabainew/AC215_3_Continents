import assert from 'node:assert/strict';
import test from 'node:test';
import {
  PERSPECTIVE_CAPTIONS,
  REPORT_LABELS,
  SCREENING_CAPTIONS,
  SCREENING_LABELS,
  evidenceDone,
  finishedReports,
  opensPerspectives,
  perspectivesAttempted,
  perspectivesScene,
  screeningScene,
} from '../features/discussion/screening.ts';
import { CHECKPOINT_CAPTIONS } from '../features/workspace/checkpoint/captions.ts';

const request = (comments = 4) => ({
  schema_version: 'discussion-1.0',
  main_post: {
    id: 'post',
    author: 'Post author',
    text: 'Post.',
    reply_to: null,
  },
  comments: Array.from({ length: comments }, (_, i) => ({
    id: `comment_${i + 1}`,
    author: `Participant ${'ABCD'[i]}`,
    text: `Comment ${i + 1}.`,
    reply_to: 'post',
  })),
  reference_date: null,
  time_zone: 'UTC',
});
/** A job whose stages follow `statuses`, in server order. */
function job(statuses, status = 'running', comments = 4) {
  const r = request(comments);
  const ids = [r.main_post, ...r.comments].flatMap((s) => [
    `classify:${s.id}`,
    `verify:${s.id}`,
  ]);
  const stages = [...ids, 'assemble', 'support', 'oppose', 'arbiter'].map(
    (id, i) => ({
      id,
      status: statuses[i] ?? 'pending',
      attempts: 0,
      error_code: null,
    }),
  );
  return { status, stages, request: r };
}
const states = (scene) => scene.entries.map((e) => e.state);
const slots = (scene) => scene.trays.map((t) => t.slot);

test('each contribution follows its own server stages, in display order', () => {
  const scene = screeningScene(
    job(['completed', 'completed', 'completed', 'running']),
  );
  assert.deepEqual(states(scene), [
    'processed',
    'checking',
    'waiting',
    'waiting',
    'waiting',
  ]);
  assert.deepEqual(slots(scene), ['out', 'scan', 'next', 'q1', 'hidden']);
  assert.equal(scene.status, 'Checking evidence · Comment 1');
  assert.equal(scene.processed, 1);
  assert.equal(scene.waitingHidden, 1);
  assert.deepEqual(
    scene.entries.map((e) => e.label),
    ['Main post', 'Comment 1', 'Comment 2', 'Comment 3', 'Comment 4'],
  );
});

test('identifying statements and the gap between stages are distinct', () => {
  assert.equal(
    screeningScene(job(['running'])).status,
    'Identifying statements · Main post',
  );
  const between = screeningScene(job(['completed']));
  assert.equal(between.entries[0].state, 'identified');
  assert.equal(between.trays[0].slot, 'scan');
  const idle = screeningScene(job(['completed', 'completed']));
  assert.equal(idle.status, 'Moving to the next contribution');
  assert.equal(idle.arrival, 'idle');
});

test('a completed step is processed, never verified; failed steps are gaps', () => {
  const scene = screeningScene(job(['completed', 'failed', 'running']));
  assert.equal(scene.entries[0].state, 'gaps');
  assert.equal(SCREENING_LABELS.gaps, 'Processed with gaps');
  assert.equal(scene.gaps, 1);
  assert.equal(scene.processed, 1);
  assert.ok(
    Object.values(SCREENING_LABELS).every(
      (label) => !/verified|approved|supported|cleared/i.test(label),
    ),
  );
});

test('concurrent work keeps one spotlight and reports the rest', () => {
  const scene = screeningScene(
    job(['completed', 'running', 'running', 'pending']),
  );
  assert.deepEqual(states(scene).slice(0, 2), ['checking', 'identifying']);
  assert.equal(scene.trays.filter((t) => t.slot === 'scan').length, 1);
  assert.equal(
    scene.status,
    'Checking evidence · Main post · 1 more in progress',
  );
});

test('assembly stops new trays and gathers the processed ones', () => {
  const all = Array(10).fill('completed');
  const assembling = screeningScene(job([...all, 'running']));
  assert.equal(assembling.assembling, true);
  assert.equal(assembling.arrival, 'folder');
  assert.equal(assembling.status, 'Bringing the discussion together');
  assert.ok(assembling.trays.every((t) => t.slot === 'out'));
  assert.deepEqual(
    assembling.trays.map((t) => t.stacked),
    [0, 1, 2, 3, 4],
  );
  // The folder stays while the reports for Perspectives are prepared.
  const reports = screeningScene(job([...all, 'completed', 'running']));
  assert.equal(reports.assembling, true);
  assert.equal(reports.status, 'Preparing the cases for Perspectives');
  assert.equal(
    screeningScene(
      job([...all, 'completed', 'completed', 'completed', 'running']),
    ).status,
    'Preparing the arbiter assessment',
  );
});

test('queued, topic and cancellation states use plain server facts', () => {
  assert.equal(
    screeningScene(job([], 'queued')).status,
    'Waiting for the server to start',
  );
  assert.match(
    screeningScene(job(['running'], 'cancel_requested')).status,
    /^Cancelling/,
  );
  const topic = job([]);
  topic.stages.unshift({
    id: 'focus',
    status: 'running',
    attempts: 0,
    error_code: null,
  });
  assert.equal(screeningScene(topic).status, 'Choosing a topic for comparison');
  const short = screeningScene(job(['running'], 'running', 1));
  assert.equal(short.waitingHidden, 0);
});

test('captions add the discussion jokes to the claim ones, without repeats', () => {
  assert.equal(new Set(SCREENING_CAPTIONS).size, SCREENING_CAPTIONS.length);
  for (const caption of CHECKPOINT_CAPTIONS)
    assert.ok(SCREENING_CAPTIONS.includes(caption));
  assert.ok(
    SCREENING_CAPTIONS.includes(
      'Please place each argument in a separate tray.',
    ),
  );
});

/** A job past the contributions: evidence assembled, reports as given. */
function reports(statuses, roles = {}) {
  const j = job([...Array(10).fill('completed'), 'completed', ...statuses]);
  j.result = {
    roles: {
      support: { status: roles.support ?? 'pending' },
      oppose: { status: roles.oppose ?? 'pending' },
      arbiter: { status: roles.arbiter ?? 'pending' },
    },
  };
  return j;
}

test('Claims & evidence is complete only once the evidence is assembled', () => {
  const assembling = job([...Array(10).fill('completed'), 'running']);
  assembling.result = { roles: {} };
  assert.equal(evidenceDone(assembling), false);
  assert.equal(evidenceDone(reports(['running'])), true);
  const noRecord = reports(['running']);
  noRecord.result = null;
  assert.equal(evidenceDone(noRecord), false);
});

test('reports go through the checkpoint in the order the server writes them', () => {
  const writing = perspectivesScene(reports(['running']));
  assert.equal(writing.status, 'Writing the supporting case');
  assert.deepEqual(
    writing.trays.map((t) => t.slot),
    ['scan', 'next', 'q1'],
  );
  const weighing = perspectivesScene(
    reports(['completed', 'completed', 'running'], {
      support: 'completed',
      oppose: 'rejected',
    }),
  );
  assert.equal(weighing.status, 'Weighing both cases');
  assert.deepEqual(
    weighing.entries.map((e) => e.state),
    ['ready', 'rejected', 'writing'],
  );
  assert.equal(weighing.done, 2);
  assert.equal(weighing.ready, 1);
  assert.equal(REPORT_LABELS.rejected, 'Not accepted');
  assert.deepEqual(
    finishedReports(
      reports(['completed', 'running'], { support: 'completed' }),
    ),
    ['support'],
  );
});

test('skipped reports mean Perspectives was not attempted', () => {
  assert.equal(perspectivesAttempted(reports(['running'])), true);
  assert.equal(
    perspectivesAttempted(reports(['skipped', 'skipped', 'skipped'])),
    false,
  );
  assert.equal(
    perspectivesScene(reports(['skipped', 'skipped', 'skipped'])).entries[0]
      .state,
    'unavailable',
  );
  assert.equal(new Set(PERSPECTIVE_CAPTIONS).size, PERSPECTIVE_CAPTIONS.length);
});

test('Perspectives does not open when no contribution could be analyzed', () => {
  const analyzed = reports(['running']);
  analyzed.result.sources = [{ status: 'completed' }, { status: 'error' }];
  assert.equal(opensPerspectives(analyzed), true);
  const failed = reports(['running']);
  failed.result.sources = [{ status: 'error' }, { status: 'error' }];
  assert.equal(opensPerspectives(failed), false);
  const factsOnly = reports(['running']);
  factsOnly.result.sources = [{ status: 'completed' }];
  factsOnly.request.facts_only = true;
  assert.equal(opensPerspectives(factsOnly), false);
});
