import { isLiveAnalysis, type LiveAnalysis } from './contracts.ts';
import type { AnalyzeRequest } from './generated/analyze_request.ts';
import {
  apiUrl,
  getTokenProvider,
  notifySessionExpired,
  type TokenProvider,
} from './session.ts';

/** Single-claim transport. No fixture fallback or browser-side verification. */
export const MAX_CLAIM_LENGTH = 8000;
export const ANALYSIS_TIMEOUT_MS = 330_000;
export const READINESS_TIMEOUT_MS = 180_000;
export const SESSION_EXPIRED_MESSAGE =
  'Your sign-in has expired. Sign in again.';
export const ACCOUNT_NOT_ALLOWED_MESSAGE =
  'This Google account is not allowed to use The Antagonist.';
// Both statements are supported and their link passes the factual gate, so
// the default also shows ERE statistical context when that service is enabled.
// Plain names let retrieval find the series (PCE and INDPRO); neither has the
// October 2025 FRED gap that blocks on-demand CPI or UNRATE fits.
export const LIVE_EXAMPLE =
  'Personal consumption expenditures fell by more than 10 percent from March 2020 to April 2020; therefore, industrial production fell from March 2020 to April 2020.';

export class ApiError extends Error {
  status: number | null;
  retryAfterMs: number | null;

  constructor(message: string, status: number | null = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.retryAfterMs = null;
  }
}

export class ApiTimeoutError extends ApiError {
  constructor() {
    super('The analysis service took too long to respond. Please retry.');
    this.name = 'ApiTimeoutError';
  }
}

export function isAbortError(error: unknown): boolean {
  return error instanceof Error && error.name === 'AbortError';
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch (error) {
    if (isAbortError(error)) throw error;
    return null;
  }
}

function failure(response: Response, discussion = false): ApiError {
  if (response.status === 401) {
    notifySessionExpired();
    return new ApiError(SESSION_EXPIRED_MESSAGE, 401);
  }
  const message =
    response.status === 403
      ? ACCOUNT_NOT_ALLOWED_MESSAGE
      : response.status === 400 || response.status === 422
        ? discussion
          ? 'The discussion could not be submitted. Check the source sizes, reply targets, reference date and named time zone.'
          : 'The claim could not be submitted. Use 1–8,000 characters, a valid reference date and a named time zone.'
        : response.status === 404 || response.status === 410
          ? 'This discussion is unavailable or has expired.'
          : response.status === 409
            ? 'This submission conflicts with an existing request. Refresh its status before starting again.'
            : response.status === 429
              ? 'Discussion capacity is busy. Wait before retrying.'
              : response.status === 501
                ? 'This input is not supported by the analysis service.'
                : response.status === 503
                  ? 'The analysis service is not ready. Please retry shortly.'
                  : response.status === 502 || response.status === 504
                    ? 'The analysis service could not be reached. Please retry.'
                    : `The analysis service returned an error (HTTP ${response.status}).`;
  const error = new ApiError(message, response.status);
  const retry = response.headers.get('Retry-After');
  if (retry && /^\d+$/.test(retry))
    error.retryAfterMs = Math.min(Number(retry) * 1000, 60_000);
  return error;
}

type RequestOptions = Omit<RequestInit, 'headers'> & {
  headers?: Record<string, string>;
};

/** Adds the signed-in user's ID token. The token is never logged or kept. */
async function withToken(
  options: RequestOptions,
  getToken: TokenProvider,
): Promise<RequestOptions> {
  const token = await getToken();
  if (!token) {
    notifySessionExpired();
    throw new ApiError(SESSION_EXPIRED_MESSAGE, 401);
  }
  return {
    ...options,
    headers: { ...options.headers, Authorization: `Bearer ${token}` },
  };
}

export async function request(
  path: string,
  options: RequestOptions,
  signal: AbortSignal,
  timeout: number,
): Promise<{ response: Response; body: unknown }> {
  signal.throwIfAborted();
  const controller = new AbortController();
  const cancel = () => controller.abort(signal.reason);
  signal.addEventListener('abort', cancel, { once: true });
  const timer = setTimeout(
    () => controller.abort(new ApiTimeoutError()),
    timeout,
  );
  try {
    // Without a sign-in gate the request starts synchronously, as before.
    const getToken = getTokenProvider();
    const init = getToken ? await withToken(options, getToken) : options;
    controller.signal.throwIfAborted();
    const response = await fetch(apiUrl(path), {
      ...init,
      signal: controller.signal,
    });
    if (!response.ok) throw failure(response, path.startsWith('discussions'));
    const body = await readJson(response);
    controller.signal.throwIfAborted();
    return { response, body };
  } catch (error) {
    // Explicit cancellation takes precedence, even when a late result arrives.
    signal.throwIfAborted();
    if (controller.signal.aborted) throw controller.signal.reason;
    if (isAbortError(error) || error instanceof ApiError) throw error;
    throw new ApiError(
      'The analysis service could not be reached. Please retry.',
    );
  } finally {
    clearTimeout(timer);
    signal.removeEventListener('abort', cancel);
  }
}

export async function submitSingleClaim(
  text: string,
  signal: AbortSignal,
  context: { reference_date?: string; time_zone?: string } = {},
): Promise<LiveAnalysis> {
  const submittedText = text.trim();
  if (!submittedText || submittedText.length > MAX_CLAIM_LENGTH) {
    throw new ApiError('Enter a claim of 1–8,000 characters.', 422);
  }
  const payload: AnalyzeRequest = {
    text: submittedText,
    input_type: 'single_claim',
    time_zone:
      context.time_zone ?? Intl.DateTimeFormat().resolvedOptions().timeZone,
    ...(context.reference_date
      ? { reference_date: context.reference_date }
      : {}),
  };
  const { response, body } = await request(
    'analyze',
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify(payload),
    },
    signal,
    ANALYSIS_TIMEOUT_MS,
  );
  if (
    !isLiveAnalysis(body) ||
    body.submitted_text !== submittedText ||
    (!body.argument && body.claim_results[0].claim.claim_text !== submittedText)
  ) {
    throw new ApiError(
      'The service returned an unexpected analysis response. Please retry.',
      response.status,
    );
  }
  return body;
}

export async function checkReadiness(signal: AbortSignal): Promise<void> {
  const { response, body } = await request(
    'ready',
    {
      headers: { Accept: 'application/json' },
    },
    signal,
    READINESS_TIMEOUT_MS,
  );
  if (!isRecord(body) || body.ready !== true || body.mode !== 'live') {
    throw new ApiError(
      'The service has not confirmed that live analysis is ready.',
      response.status,
    );
  }
}
