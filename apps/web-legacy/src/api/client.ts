import type { AnalysisResponse, AnalyzeRequest, ExecutionMode } from '../types/analysis';

/** Same-origin API path. In dev, Vite proxies /api to API_PROXY_TARGET; in containers, Pam's proxy does. */
const API_BASE = '/api/v1';

/** Distinct failure kinds; each renders differently (SRS §6.4, REQ-API-003). Abstentions are NOT failures. */
export type FailureKind =
  | 'validation' // 422 / 400: the request itself was invalid
  | 'unsupported' // 501: capability not implemented (e.g. discussion input)
  | 'not_ready' // 503: system dependency unavailable or not ready
  | 'http' // any other HTTP error
  | 'network' // no response at all
  | 'invalid_response'; // 2xx with a body that isn't an AnalysisResponse

export interface ApiFailure {
  kind: FailureKind;
  status: number | null;
  code: string | null;
  message: string;
}

export type AnalyzeOutcome =
  | { ok: true; response: AnalysisResponse }
  | { ok: false; failure: ApiFailure };

const DEFAULT_MESSAGES: Record<FailureKind, string> = {
  validation: 'The claim could not be submitted. It must not be empty and must be at most 8,000 characters.',
  unsupported: 'This kind of input is not supported yet.',
  not_ready: 'The analysis service is running but not ready for real analysis.',
  http: 'The analysis service returned an unexpected error.',
  network: 'The analysis service could not be reached.',
  invalid_response: 'The analysis service returned a response this page does not understand.',
};

function isRecord(x: unknown): x is Record<string, unknown> {
  return typeof x === 'object' && x !== null;
}

/** Reads `{error:{code,message}}`, FastAPI's `{detail: string | [{msg}]}`, or `{reason}`. */
export function extractError(body: unknown): { code: string | null; message: string | null } {
  if (!isRecord(body)) return { code: null, message: null };
  const error = body.error;
  if (isRecord(error)) {
    return {
      code: typeof error.code === 'string' ? error.code : null,
      message: typeof error.message === 'string' ? error.message : null,
    };
  }
  if (typeof body.detail === 'string') return { code: null, message: body.detail };
  if (Array.isArray(body.detail)) {
    const messages = body.detail
      .map((d) => (isRecord(d) && typeof d.msg === 'string' ? d.msg : null))
      .filter((m): m is string => !!m);
    if (messages.length) return { code: null, message: messages.join('; ') };
  }
  if (typeof body.reason === 'string') return { code: null, message: body.reason };
  return { code: null, message: null };
}

/** Map an HTTP error status + body to a failure. Pure, so fixtures and tests use the same mapping. */
export function failureFromResponse(status: number, body: unknown): ApiFailure {
  const { code, message } = extractError(body);
  if (status === 502 || status === 504) return { ...networkFailure(), status, code };
  const kind: FailureKind =
    status === 422 || status === 400
      ? 'validation'
      : status === 501
        ? 'unsupported'
        : status === 503
          ? 'not_ready'
          : 'http';
  const fallback = kind === 'http' ? `${DEFAULT_MESSAGES.http} (HTTP ${status})` : DEFAULT_MESSAGES[kind];
  return { kind, status, code, message: message ?? fallback };
}

export function networkFailure(): ApiFailure {
  return { kind: 'network', status: null, code: null, message: DEFAULT_MESSAGES.network };
}

export function invalidResponseFailure(status: number): ApiFailure {
  return { kind: 'invalid_response', status, code: null, message: DEFAULT_MESSAGES.invalid_response };
}

/** Minimal structural check so a malformed 2xx never renders as a result. */
export function isAnalysisResponse(x: unknown): x is AnalysisResponse {
  return (
    isRecord(x) &&
    typeof x.schema_version === 'string' &&
    typeof x.analysis_id === 'string' &&
    typeof x.execution_mode === 'string' &&
    Array.isArray(x.claim_results)
  );
}

export function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError';
}

async function readJson(res: Response): Promise<unknown> {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

/**
 * POST /api/v1/analyze with a single_claim request. Never falls back to fixtures:
 * an API failure is returned as a failure (REQ-NFR-005). Abort errors are rethrown.
 */
export async function analyzeClaim(text: string, signal: AbortSignal): Promise<AnalyzeOutcome> {
  const request: AnalyzeRequest = { text, input_type: 'single_claim' };
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(request),
      signal,
    });
  } catch (error) {
    if (isAbortError(error)) throw error;
    return { ok: false, failure: networkFailure() };
  }
  const body = await readJson(res);
  if (res.ok) {
    return isAnalysisResponse(body)
      ? { ok: true, response: body }
      : { ok: false, failure: invalidResponseFailure(res.status) };
  }
  return { ok: false, failure: failureFromResponse(res.status, body) };
}

export interface Readiness {
  state: 'ready' | 'not_ready' | 'unreachable';
  mode: ExecutionMode | null;
  snapshotId: string | null;
  reason: string | null;
}

/** GET /api/v1/ready: real-analysis readiness, which is distinct from liveness (REQ-API-002). */
export async function fetchReadiness(signal?: AbortSignal): Promise<Readiness> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/ready`, { headers: { Accept: 'application/json' }, signal });
  } catch (error) {
    if (isAbortError(error)) throw error;
    return { state: 'unreachable', mode: null, snapshotId: null, reason: 'The API could not be reached.' };
  }
  const body = await readJson(res);
  const record = isRecord(body) ? body : {};
  const mode = typeof record.mode === 'string' ? (record.mode as ExecutionMode) : null;
  const snapshotId = typeof record.snapshot_id === 'string' ? record.snapshot_id : null;
  if (res.ok && record.ready !== false) return { state: 'ready', mode, snapshotId, reason: null };
  if (res.status !== 503 && res.status >= 500) {
    return { state: 'unreachable', mode, snapshotId, reason: `The API responded with HTTP ${res.status}.` };
  }
  return {
    state: 'not_ready',
    mode,
    snapshotId,
    reason: extractError(body).message ?? 'The API reports it is not ready for real analysis.',
  };
}
