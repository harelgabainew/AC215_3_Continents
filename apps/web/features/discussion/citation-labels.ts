import type {
  DiscussionCitation,
  SourceRecord,
} from '@/api/discussion-contracts';

/** Attribution includes position so repeated author names remain distinguishable. */
export function discussionSourceLabel(
  sourceId: string,
  sources: readonly SourceRecord[],
  mainSourceId: string | null = sources[0]?.source.id ?? null,
): string {
  const index = sources.findIndex((record) => record.source.id === sourceId);
  if (index < 0) return 'Contribution';
  const position =
    sourceId === mainSourceId
      ? 'Main post'
      : `Comment ${index + (mainSourceId ? 0 : 1)}`;
  return `${sources[index].source.author} · ${position}`;
}

/** Labels come from the validated registry and source graph, never by splitting IDs. */
export function discussionCitationLabel(
  citation: DiscussionCitation,
  sources: readonly SourceRecord[],
  mainSourceId: string | null = sources[0]?.source.id ?? null,
): string {
  const source = sources.find(
    (record) => record.source.id === citation.source_id,
  );
  const author = discussionSourceLabel(
    citation.source_id,
    sources,
    mainSourceId,
  );
  if (citation.kind === 'source') return `${author} · Original statement`;
  const graph = source?.analysis?.argument;
  const index =
    citation.kind === 'claim'
      ? graph?.statements.findIndex(
          (statement) => statement.id === citation.statement_id,
        )
      : graph?.links.findIndex((link) => link.id === citation.relationship_id);
  const label = citation.kind === 'claim' ? 'Check' : 'Relationship';
  return `${author} · ${label}${index !== undefined && index >= 0 ? ` ${index + 1}` : ''}`;
}
