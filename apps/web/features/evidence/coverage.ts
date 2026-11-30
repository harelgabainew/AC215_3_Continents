import type { LiveAnalysis } from '@/api/contracts';
import type { SourceRecord } from '@/api/discussion-contracts';

export type CheckStatus =
  | 'supported'
  | 'refuted'
  | 'insufficient'
  | 'clarification'
  | 'skipped'
  | 'unavailable'
  | 'unattributed'
  | 'not_checked';

export const CHECK_LABELS: Record<CheckStatus, string> = {
  supported: 'Supported',
  refuted: 'Refuted',
  insufficient: 'Insufficient evidence',
  clarification: 'Needs clarification',
  skipped: 'Outside numerical verification',
  unavailable: 'Check unavailable',
  unattributed: 'Attribution unresolved',
  not_checked: 'Not checked',
};

/** Read execution/result IDs and source bindings; never infer a verdict from stance. */
export function statementChecks(
  analysis: LiveAnalysis | null,
  mentions?: SourceRecord['mentions'],
) {
  return (analysis?.argument?.statements ?? []).map((statement) => {
    const execution = analysis?.executions?.find(
      (item) => item.statement_id === statement.id,
    );
    const fact = analysis?.claim_results.find(
      (item) => item.claim.claim_id === execution?.result_id,
    );
    const bound =
      mentions === undefined ||
      mentions.some(
        (item) =>
          item.binding_status === 'bound' && item.statement_id === statement.id,
      );
    let status: CheckStatus = 'not_checked';
    if (!bound) status = 'unattributed';
    else if (fact?.eligibility === 'ambiguous') status = 'clarification';
    else if (fact && fact.eligibility !== 'in_scope') status = 'skipped';
    else if (fact?.verdict === 'SUPPORTED') status = 'supported';
    else if (fact?.verdict === 'REFUTED') status = 'refuted';
    else if (fact?.verdict === 'INSUFFICIENT_EVIDENCE') status = 'insufficient';
    else if (execution?.status === 'needs_clarification')
      status = 'clarification';
    else if (execution?.status === 'skipped') status = 'skipped';
    else if (execution?.status === 'provider_error') status = 'unavailable';
    return {
      statement,
      execution,
      fact,
      bound,
      status,
      numerical:
        bound && fact?.eligibility === 'in_scope' && !!fact.calculation,
    };
  });
}
export type StatementCheck = ReturnType<typeof statementChecks>[number];

export function evidenceCoverage(checks: StatementCheck[]) {
  const counts: Record<CheckStatus, number> = {
    supported: 0,
    refuted: 0,
    insufficient: 0,
    clarification: 0,
    skipped: 0,
    unavailable: 0,
    unattributed: 0,
    not_checked: 0,
  };
  for (const check of checks) counts[check.status]++;
  return {
    total: checks.length,
    numerical: checks.filter((check) => check.numerical).length,
    counts,
  };
}

/** A finished reaction, a pending source and failed extraction are distinct states. */
export function contributionCheckSummary(record: SourceRecord) {
  const checks = statementChecks(record.analysis, record.mentions);
  if (checks.length)
    return [...new Set(checks.map((check) => CHECK_LABELS[check.status]))].join(
      ' · ',
    );
  if (record.status === 'pending') return 'Not analyzed yet';
  if (
    record.status === 'error' ||
    record.analysis?.argument?.status === 'error'
  )
    return 'Factual analysis unavailable';
  if (record.analysis?.argument?.status === 'overflow')
    return 'Extraction limit reached';
  if (
    record.status === 'partial' ||
    record.analysis?.argument?.status === 'partial'
  )
    return 'Extraction needs review';
  // A completed source can legitimately have no verification analysis (e.g. a reaction).
  if (record.status === 'completed') return 'No factual assertion extracted';
  return 'No completed factual check';
}
