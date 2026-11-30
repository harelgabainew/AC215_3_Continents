import { request, ApiError } from './client.ts';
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
    p &&
    (!isPreparationResult(p) ||
      p.id !== session.id ||
      p.revision !== session.revision ||
      !same(p.request, session.request))
  )
    return false;
  const evidence = session.evidence ?? [];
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
): Promise<boolean> {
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
  return body.enabled;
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
