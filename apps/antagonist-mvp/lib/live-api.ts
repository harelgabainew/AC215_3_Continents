import { isLiveAnalysis, type LiveAnalysis } from './live-analysis.ts';

/** Single-claim transport. No fixture fallback or browser-side verification. */
export const MAX_CLAIM_LENGTH = 8000;
export const LIVE_EXAMPLE =
  'The U.S. unemployment rate increased from May 2024 to June 2024.';

export class ApiError extends Error {
  status: number | null;

  constructor(message: string, status: number | null = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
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
      ? 'The claim could not be submitted. Use 1–8,000 characters.'
      : response.status === 501
        ? 'This input is not supported by the analysis service.'
        : response.status === 503
          ? 'The analysis service is not ready. Please retry shortly.'
          : response.status === 502 || response.status === 504
            ? 'The analysis service could not be reached. Please retry.'
            : `The analysis service returned an error (HTTP ${response.status}).`;
  return new ApiError(message, response.status);
}

async function request(path: string, options: RequestInit): Promise<Response> {
  try {
    return await fetch(`/api/v1/${path}`, options);
  } catch (error) {
    if (isAbortError(error)) throw error;
    throw new ApiError(
      'The analysis service could not be reached. Please retry.',
    );
  }
}

export async function submitSingleClaim(
  text: string,
  signal: AbortSignal,
): Promise<LiveAnalysis> {
  const submittedText = text.trim();
  if (!submittedText || submittedText.length > MAX_CLAIM_LENGTH) {
    throw new ApiError('Enter a claim of 1–8,000 characters.', 422);
  }
  const response = await request('analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ text: submittedText, input_type: 'single_claim' }),
    signal,
  });
  if (!response.ok) throw failure(response);
  const body = await readJson(response);
  signal.throwIfAborted();
  if (
    !isLiveAnalysis(body) ||
    body.submitted_text !== submittedText ||
    body.claim_results[0].claim.claim_text !== submittedText
  ) {
    throw new ApiError(
      'The service returned an unexpected analysis response. Please retry.',
      response.status,
    );
  }
  return body;
}

export async function checkReadiness(signal: AbortSignal): Promise<void> {
  const response = await request('ready', {
    headers: { Accept: 'application/json' },
    signal,
  });
  if (!response.ok) throw failure(response);
  const body = await readJson(response);
  signal.throwIfAborted();
  if (!isRecord(body) || body.ready !== true || body.mode !== 'live') {
    throw new ApiError(
      'The service has not confirmed that live analysis is ready.',
      response.status,
    );
  }
}
