import assert from 'node:assert/strict';
import test from 'node:test';
import {
  acceptPreparation,
  isPreparationSession,
} from '../api/preparation-client.ts';
import { isDiscussionJob } from '../api/discussion-contracts.ts';
import { discussionJob, completedDiscussion } from './discussion-fixtures.mjs';

function session() {
  const analysis = discussionJob().result.sources[0].analysis;
  return {
    schema_version: 'claim-preparation-session-1',
    id: 'e'.repeat(32),
    revision: 0,
    status: 'completed',
    work: 'assess',
    request: {
      source: { id: 'claim', text: analysis.submitted_text },
      context: [],
      reference_date: '2026-12-01',
      time_zone: 'UTC',
      evidence_first: true,
    },
    preparation: null,
    evidence: [],
    relationships: [],
    error: null,
    expires_at: '2026-12-10T00:00:00Z',
    usage: {},
    analysis,
    recovery_attempted: false,
    assessment_enabled: true,
    assessment: {
      version: 'claim-assessment-2',
      status: 'completed',
      evidence_fingerprint: 'f'.repeat(64),
      headline: {
        text: 'Facts checked; the connection remains open.',
        citation_ids: ['analysis'],
      },
      sentences: [
        { text: 'The facts were checked.', citation_ids: ['source'] },
        {
          text: 'The relationship remains unassessed.',
          citation_ids: ['analysis'],
        },
      ],
      model: 'controlled',
      prompt_version: 'claim-assessment-2',
      error_code: null,
      input_tokens: 10,
      output_tokens: 20,
    },
  };
}

test('finding-first Claim rejects missing or unregistered headline evidence and keeps old readers', () => {
  const value = session();
  assert.equal(isPreparationSession(value), true);
  value.assessment.headline.citation_ids = ['missing'];
  assert.equal(isPreparationSession(value), false);
  value.assessment.headline = null;
  assert.equal(isPreparationSession(value), false);
  value.assessment.version = 'claim-assessment-1';
  assert.equal(isPreparationSession(value), true);
  value.assessment.status = 'rejected';
  assert.equal(isPreparationSession(value), false);
});

test('an earlier evidence response cannot clear the assessment for the same revision', () => {
  const value = session();
  const before = { ...value, work: 'execute', assessment: null };
  const unavailable = {
    ...before,
    assessment: {
      status: 'unavailable',
      evidence_fingerprint: 'f'.repeat(64),
      error_code: 'BUDGET_EXHAUSTED',
    },
  };
  assert.equal(acceptPreparation(unavailable, before), unavailable);
  const recovered = { ...before, revision: value.revision + 1 };
  assert.equal(acceptPreparation(unavailable, recovered), recovered);
});

test('finding-first Discussion validates headline ownership and legacy compact reports', () => {
  const job = completedDiscussion();
  job.result.case_coverage = {
    version: 'case-coverage-1',
    evidence_revision: job.result.evidence_revision,
    main_source_id: job.request.main_post.id,
    target_origin: 'main_post',
    memberships: job.result.sources.map((s, i) => ({
      source_id: s.source.id,
      is_main_post: i === 0,
      stance: 'supports',
      sides: ['support'],
      support_mention_ids: [],
      oppose_mention_ids: [],
      reason: 'Controlled assignment.',
    })),
    metrics: [],
  };
  for (const role of Object.values(job.result.roles)) {
    role.report_version = 'case-3';
    role.summary = role.summary.slice(0, 1);
    role.conclusion = role.conclusion.slice(0, 1);
    role.contributions = [];
    role.headline = {
      text: 'A finding with limits.',
      citation_ids: role.summary[0].citation_ids,
    };
  }
  assert.equal(isDiscussionJob(job), true);
  job.result.roles.support.headline.citation_ids = ['invented'];
  assert.equal(isDiscussionJob(job), false);
  job.result.roles.support.headline = null;
  assert.equal(isDiscussionJob(job), false);
  job.result.roles.support.report_version = 'case-2';
  assert.equal(isDiscussionJob(job), true);
});
