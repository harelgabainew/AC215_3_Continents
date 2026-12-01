import type { ClaimResult, LiveAnalysis } from '../../api/contracts.ts';
import type { PreparationSession } from '../../api/preparation-client.ts';
import type { CheckStatus } from './coverage.ts';

/** Display data only: no invented analysis/model provenance or new factual verdict. */
export type EvidenceView = Pick<
  LiveAnalysis,
  | 'submitted_text'
  | 'claim_results'
  | 'warnings'
  | 'argument'
  | 'executions'
  | 'relationships'
> &
  Partial<LiveAnalysis>;
export type PreparedCheckDisplay = {
  label: string;
  reason: string;
  status: CheckStatus;
  reused?: boolean;
};
export type Preparation = NonNullable<PreparationSession['preparation']>;

export function preparedCheckDisplay(
  p: Preparation,
  id: string,
): PreparedCheckDisplay {
  const predicate = p.predicates?.find((c) => c.id === id);
  if (p.questions?.some((q) => q.predicate_id === id))
    return {
      label: 'Needs clarification',
      reason:
        'A detail is needed to check this statement. You can answer it in Input & clarification.',
      status: 'clarification',
    };
  if (predicate?.status === 'skipped')
    return {
      label: 'Outside numerical verification',
      reason:
        'This statement was not selected as an independently checkable assertion.',
      status: 'skipped',
    };
  if (predicate?.status === 'ready')
    return {
      label: 'Not yet checked',
      reason:
        'This statement is ready for a numerical check. No verdict has been assigned yet.',
      status: 'not_checked',
    };
  return {
    label: 'Check unavailable',
    reason:
      predicate?.issues?.map((i) => i.message).join(' ') ||
      'The system could not prepare a reliable check. This is not a factual verdict.',
    status: 'unavailable',
  };
}

export function preparationView(session: PreparationSession) {
  const p = session.preparation;
  const evidence = session.evidence ?? [];
  const checks: Record<string, PreparedCheckDisplay> = {};
  for (const predicate of p?.predicates ?? []) {
    const receipt = evidence.find((e) => e.predicate_id === predicate.id);
    if (!receipt && p)
      checks[predicate.id] = preparedCheckDisplay(p, predicate.id);
    if (receipt?.reused)
      checks[predicate.id] = {
        label: '',
        reason: '',
        status: 'not_checked',
        reused: true,
      };
  }
  const response: EvidenceView = {
    submitted_text: session.request.source.text,
    argument: p?.argument,
    // The guarded session contains the original backend receipts, not rechecked copies.
    claim_results: evidence.map((e) => e.result as ClaimResult),
    executions: evidence.map((e) => ({
      statement_id: e.predicate_id,
      result_id: e.result.claim.claim_id,
      status: 'verified',
      reason: e.result.explanation ?? '',
    })),
    relationships: session.relationships ?? [],
    warnings: p?.issues?.map((i) => i.message) ?? [],
  };
  return { response, checks };
}

export function defaultPreparationView(
  session: PreparationSession | null,
): 'input' | 'evidence' {
  if (!session) return 'input';
  if (session.work === 'execute') return 'evidence';
  if (
    ['failed', 'cancelled', 'expired', 'not_verifiable'].includes(
      session.status,
    )
  )
    return 'evidence';
  if (['queued', 'running'].includes(session.status)) return 'input';
  return session.preparation?.questions?.length ? 'input' : 'evidence';
}
