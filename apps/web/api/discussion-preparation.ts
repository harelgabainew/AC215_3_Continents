/** Phase 4 contract guard; the Discussion UI is not switched to this flow yet. */
import type { DiscussionSourcePreparation } from './generated/discussion_source_preparation.ts';
import schema from './generated/discussion-source-preparation-schema.ts';
import { isPreparationResult } from './preparation.ts';
import { matchesSchema } from './schema-validation.ts';

export function isDiscussionSourcePreparation(
  value: unknown,
): value is DiscussionSourcePreparation {
  if (!matchesSchema(value, schema)) return false;
  const record = value as DiscussionSourcePreparation;
  const p = record.preparation;
  return (
    isPreparationResult(p) &&
    p.id ===
      `discussion:${record.job_id}:${record.input_revision}:${record.source.id}` &&
    p.request.source.id === record.source.id &&
    p.request.source.text === record.source.text &&
    record.source.text.trim() === record.source.text &&
    !!record.source.text.trim() &&
    !['external', 'unknown'].includes(record.source.id)
  );
}

/** Predicate C1 in two comments denotes two different assertions. */
export function discussionPredicateKey(
  record: DiscussionSourcePreparation,
  predicateId: string,
): string {
  if (
    !isDiscussionSourcePreparation(record) ||
    !record.preparation.predicates?.some((p) => p.id === predicateId)
  )
    throw new Error('Unknown discussion predicate');
  return `${record.preparation.id}:${predicateId}`;
}
