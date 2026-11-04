import { isLiveAnalysis, type LiveAnalysis } from './contracts.ts';
import type { AnalyzeRequest } from './generated/analyze_request.ts';

/** Single-claim transport. No fixture fallback or browser-side verification. */
export const MAX_CLAIM_LENGTH = 8000;
export const ANALYSIS_TIMEOUT_MS = 330_000;
export const READINESS_TIMEOUT_MS = 180_000;
export const LIVE_EXAMPLE =
  'Inflation rose from January 2020 to January 2021; therefore, unemployment rose from March 2020 to March 2021.';

export class ApiError extends Error {
  status: number | null;

  constructor(message: string, status: number | null = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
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

function failure(response: Response): ApiError {
  const message =
    response.status === 400 || response.status === 422
      ? 'The claim could not be submitted. Use 1–8,000 characters, a valid reference date and a named time zone.'
      : response.status === 501
        ? 'This input is not supported by the analysis service.'
        : response.status === 503
          ? 'The analysis service is not ready. Please retry shortly.'
          : response.status === 502 || response.status === 504
            ? 'The analysis service could not be reached. Please retry.'
            : `The analysis service returned an error (HTTP ${response.status}).`;
  return new ApiError(message, response.status);
}

async function request(
  path: string,
  options: RequestInit,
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
    const response = await fetch(`/api/v1/${path}`, {
      ...options,
      signal: controller.signal,
    });
    if (!response.ok) throw failure(response);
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
