import { verdictDisplay, type LiveAnalysis } from '../../api/contracts.ts';

/** User-supplied review context stays separate from the verified claim. */
export interface ReviewContext {
  question: string;
  sourceUrl: string;
  originalText: string;
}
export type ReviewFilter = 'All' | 'With evidence' | 'Unresolved';

export function matchesReviewFilter(
  response: LiveAnalysis,
  filter: ReviewFilter,
) {
  const result = response.claim_results[0];
  if (filter === 'With evidence') return result.observations.length > 0;
  if (filter === 'Unresolved')
    return (
      result.eligibility !== 'in_scope' ||
      (result.verdict !== 'SUPPORTED' && result.verdict !== 'REFUTED')
    );
  return true;
}

export function evidenceSummary(response: LiveAnalysis) {
  const result = response.claim_results[0];
  const observations = result.observations;
  return {
    title:
      result.selected_series?.title ??
      result.claim.metric ??
      'Source observations',
    provider:
      result.selected_series?.provider ?? observations[0]?.provider ?? 'Source',
    values:
      observations.length === 2
        ? observations
            .map(
              (o) =>
                `${o.date}: ${o.value === null ? 'Missing observation' : `${o.value} ${o.units}`}`,
            )
            .join(' → ')
        : `${observations.length} observations${result.claim.aggregation ? ` · ${result.claim.aggregation}` : ''}`,
    change: result.calculation
      ? `${result.calculation.result} ${result.calculation.unit}`
      : null,
  };
}

export function liveGraph(
  response: LiveAnalysis,
  context: ReviewContext,
  included: boolean,
) {
  const result = response.claim_results[0];
  const nodes: { id: string; type: string; label: string; data?: unknown }[] = [
    {
      id: 'S1',
      type: 'source',
      label: context.originalText,
      data: { source_url: context.sourceUrl || null },
    },
    {
      id: 'C1',
      type: 'claim',
      label: response.submitted_text,
      data: {
        claim_id: result.claim.claim_id,
        verdict: result.verdict,
        eligibility: result.eligibility,
        included,
      },
    },
  ];
  const edges = [
    {
      from: 'C1',
      to: 'S1',
      relation:
        context.originalText === response.submitted_text
          ? 'submitted_as'
          : 'revised_from',
    },
  ];
  if (context.question.trim()) {
    nodes.push({ id: 'P1', type: 'question', label: context.question });
    edges.push({ from: 'C1', to: 'P1', relation: 'related_to' });
  }
  if (result.observations.length) {
    nodes.push({
      id: 'E1',
      type: 'evidence',
      label: evidenceSummary(response).title,
      data: {
        observation_ids: result.observations.map((o) => o.observation_id),
      },
    });
    const verdict = verdictDisplay(result).label;
    edges.push({
      from: 'E1',
      to: 'C1',
      relation:
        verdict === 'Supported'
          ? 'supports'
          : verdict === 'Refuted'
            ? 'refutes'
            : 'available_for_review',
    });
    if (result.calculation) {
      nodes.push({
        id: 'K-E1',
        type: 'calculation',
        label: result.calculation.expression,
        data: result.calculation,
      });
      edges.push({ from: 'K-E1', to: 'E1', relation: 'calculated_from' });
    }
  }
  return { nodes, edges };
}

export function perspectivePackage(response: LiveAnalysis, included: boolean) {
  const ids = included
    ? response.claim_results[0].observations.map((o) => o.observation_id)
    : [];
  return {
    status: 'backend_not_implemented' as const,
    sharedEvidenceIds: ids,
    support: {
      status: 'backend_not_implemented',
      evidenceIds: [...ids],
      points: [],
    },
    refute: {
      status: 'backend_not_implemented',
      evidenceIds: [...ids],
      points: [],
    },
    synthesis: { status: 'backend_not_implemented', text: null },
  };
}
