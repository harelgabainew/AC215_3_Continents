import { request, ApiError } from './client.ts';
import { isLiveAnalysis } from './contracts.ts';
import { isPreparationResult } from './preparation.ts';
import schema from './generated/preparation-session-schema.ts';
import { matchesSchema } from './schema-validation.ts';
import type { PreparationSession } from './generated/preparation_session.ts';
export type { PreparationSession };

const same = (a: unknown, b: unknown): boolean => {
  if (a === b) return true;
  if (typeof a !== 'object' || !a || typeof b !== 'object' || !b) return false;
  const x = a as Record<string, unknown>,
    y = b as Record<string, unknown>;
  return (
    Object.keys(x).length === Object.keys(y).length &&
    Object.keys(x).every((k) => Object.hasOwn(y, k) && same(x[k], y[k]))
  );
};

export function isPreparationSession(
  value: unknown,
): value is PreparationSession {
  if (!matchesSchema(value, schema)) return false;
  const session = value as PreparationSession;
  const p = session.preparation;
  if (
    session.analysis &&
    (!session.request.evidence_first ||
      !isLiveAnalysis(session.analysis) ||
      session.analysis.submitted_text !== session.request.source.text)
  )
    return false;
  if (session.recovery_attempted && !session.request.evidence_first)
    return false;
  if (
    p &&
    (!isPreparationResult(p) ||
      p.id !== session.id ||
      p.revision !== session.revision ||
      !same(p.request, session.request))
  )
    return false;
  const evidence = session.evidence ?? [];
  const assessment = session.assessment;
  if (assessment) {
    if (assessment.status !== 'completed') {
      if (assessment.headline || assessment.sentences?.length) return false;
    } else {
      if (
        assessment.sentences?.length !== 2 ||
        !assessment.model ||
        !assessment.prompt_version ||
        assessment.error_code ||
        (assessment.version === 'claim-assessment-2' && !assessment.headline)
      )
        return false;
      const citations = new Set([
        'source',
        ...(session.analysis ? ['analysis'] : []),
        ...(session.analysis?.claim_results.map(
          (f) => `fact:${f.claim.claim_id}`,
        ) ?? []),
        ...(session.analysis?.relationships?.map(
          (r) => `relationship:${r.link_id}`,
        ) ?? []),
        ...evidence.map((e) => `recovery:${e.predicate_id}`),
      ]);
      if (
        [
          ...(assessment.headline ? [assessment.headline] : []),
          ...assessment.sentences,
        ].some(
          (n) =>
            new Set(n.citation_ids).size !== n.citation_ids.length ||
            n.citation_ids.some((id) => !citations.has(id)),
        )
      )
        return false;
    }
  }
  const relationships = session.relationships ?? [];
  if (
    new Set(relationships.map((a) => a.link_id)).size !==
      relationships.length ||
    !relationships.every((a) => {
      const link = p?.argument?.links?.find((l) => l.id === a.link_id);
      if (!link) return false;
      const required = new Set([...link.premise_ids, link.conclusion_id]);
      if (
        required.size !== a.required_statement_ids.length ||
        !a.required_statement_ids.every((id) => required.has(id))
      )
        return false;
      const verdicts = a.required_statement_ids.map(
        (id) => evidence.find((e) => e.predicate_id === id)?.result.verdict,
      );
      return (
        (a.gate !== 'passed' || verdicts.every((v) => v === 'SUPPORTED')) &&
        (a.gate !== 'failed' || verdicts.includes('REFUTED'))
      );
    })
  )
    return false;
  return (
    new Set(evidence.map((e) => e.predicate_id)).size === evidence.length &&
    evidence.every((e) => {
      const predicate = p?.predicates?.find((c) => c.id === e.predicate_id);
      return (
        predicate?.status === 'ready' && same(predicate.claim, e.result.claim)
      );
    })
  );
}

/** Poll responses may arrive after an answer or execution response. */
export function acceptPreparation(
  previous: PreparationSession | null,
  next: PreparationSession,
): PreparationSession {
  if (!previous || previous.id !== next.id || next.revision > previous.revision)
    return next;
  if (next.revision < previous.revision) return previous;
  if (previous.assessment && !next.assessment) return previous;
  if (previous.work === 'assess' && next.work !== 'assess') return previous;
  if (previous.work === 'execute' && next.work === 'prepare') return previous;
  if (previous.work === next.work) {
    const rank = (s: string) => (s === 'queued' ? 0 : s === 'running' ? 1 : 2);
    if (rank(next.status) < rank(previous.status)) return previous;
    if (previous.status === 'cancelled') return previous;
  }
  return next;
}

export async function preparationEnabled(
  signal: AbortSignal,
  restore = false,
): Promise<boolean> {
  return (await claimWorkflow(signal, restore)) !== 'legacy';
}

export async function claimWorkflow(
  signal: AbortSignal,
  restore = false,
): Promise<'legacy' | 'prepared' | 'evidence'> {
  const { body } = await request(
    'preparations/capabilities',
    { method: 'GET' },
    signal,
    15000,
  );
  if (
    !body ||
    typeof body !== 'object' ||
    !('enabled' in body) ||
    typeof body.enabled !== 'boolean'
  )
    throw new ApiError('Claim preparation capabilities are unavailable.');
  if (!body.enabled) return 'legacy';
  if ('single_claim_recovery' in body && body.single_claim_recovery === true)
    return 'evidence';
  return restore || !('evidence_first' in body && body.evidence_first === true)
    ? 'prepared'
    : 'legacy';
}

export async function preparationRequest(
  path: string,
  signal: AbortSignal,
  body?: unknown,
  key?: string,
): Promise<PreparationSession> {
  const result = await request(
    `preparations${path}`,
    body === undefined
      ? { method: 'GET' }
      : {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...(key ? { 'Idempotency-Key': key } : {}),
          },
          body: JSON.stringify(body),
        },
    signal,
    20000,
  );
  if (!isPreparationSession(result.body))
    throw new ApiError('The service returned an invalid preparation response.');
  return result.body;
}
