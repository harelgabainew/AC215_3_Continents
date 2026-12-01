import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import {
  isDiscussionSourcePreparation,
  discussionPredicateKey,
} from '../api/discussion-preparation.ts';

async function fixture() {
  const preparation = JSON.parse(
    await readFile(
      new URL(
        '../../../packages/contracts/examples/preparation_result.ready.json',
        import.meta.url,
      ),
      'utf8',
    ),
  );
  preparation.id = `discussion:${'a'.repeat(32)}:${'b'.repeat(64)}:${preparation.request.source.id}`;
  return {
    schema_version: 'discussion-source-preparation-1',
    job_id: 'a'.repeat(32),
    input_revision: 'b'.repeat(64),
    source: { ...preparation.request.source, author: 'B', reply_to: null },
    preparation,
  };
}

test('source-owned ready preparation retains separate overlapping predicates', async () => {
  const record = await fixture();
  assert.equal(isDiscussionSourcePreparation(record), true);
  const [a, b] = record.preparation.predicates;
  assert.deepEqual(a.evidence, b.evidence);
  assert.notEqual(
    discussionPredicateKey(record, a.id),
    discussionPredicateKey(record, b.id),
  );
  const other = structuredClone(record);
  other.job_id = 'c'.repeat(32);
  other.preparation.id = other.preparation.id.replace(
    'a'.repeat(32),
    other.job_id,
  );
  assert.notEqual(
    discussionPredicateKey(record, a.id),
    discussionPredicateKey(other, a.id),
  );
});

test('guard rejects foreign source, stale scope and malformed nested checks', async () => {
  const base = await fixture();
  for (const mutate of [
    (r) => {
      r.job_id = 'foreign';
    },
    (r) => {
      r.input_revision = 'd'.repeat(64);
    },
    (r) => {
      r.input_revision = true;
    },
    (r) => {
      r.source.text = 'Changed source';
    },
    (r) => {
      r.source.id = 'other';
    },
    (r) => {
      r.preparation.predicates[0].source_id = 'other';
    },
    (r) => {
      r.preparation.predicates[0].field_sources.periods = ['other'];
    },
    (r) => {
      r.preparation.predicates[0].claim.verification_check.quantity = '99';
    },
  ]) {
    const record = structuredClone(base);
    mutate(record);
    assert.equal(isDiscussionSourcePreparation(record), false);
  }
  assert.throws(() => discussionPredicateKey(base, 'missing'), /Unknown/);
});
