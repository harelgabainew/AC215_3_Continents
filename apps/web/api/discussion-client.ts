import { ApiError, request } from './client.ts';
import { apiUrl } from './session.ts';
import {
  isDiscussionCapabilities,
  isDiscussionJob,
  isDiscussionRequest,
  sameDiscussionRequest,
  type DiscussionRequest,
  type DiscussionJob,
} from './discussion-contracts.ts';

export const DISCUSSION_REQUEST_TIMEOUT_MS = 30_000;
/** getRandomValues also works on the isolated HTTP Docker hostname. */
export function newDiscussionSubmissionKey(): string {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) =>
    byte.toString(16).padStart(2, '0'),
  ).join('');
}
/**
 * Like a Claim's `?preparation=`, the open discussion job is carried in the
 * address: `/app?discussion=<id>` resumes it on reload or from a link, and a
 * plain `/app` starts at the input step after any legacy session is migrated.
 */
export const DISCUSSION_PARAM = 'discussion';
export function linkedDiscussionId(): string | null {
  if (typeof window === 'undefined') return null;
  const id = new URLSearchParams(window.location.search).get(DISCUSSION_PARAM);
  return id && /^[a-f0-9]{32}$/.test(id) ? id : null;
}
const legacyDiscussionKey = () =>
  `antagonist:discussion:${apiUrl('discussions')}`;
/** Explicit links take precedence over the old, API-scoped session bookmark. */
export function restorableDiscussionId(): string | null {
  if (typeof window === 'undefined') return null;
  const params = new URLSearchParams(window.location.search);
  if (params.has(DISCUSSION_PARAM) || params.has('preparation'))
    return linkedDiscussionId();
  try {
    const id = sessionStorage.getItem(legacyDiscussionKey());
    return id && /^[a-f0-9]{32}$/.test(id) ? id : null;
  } catch {
    return null;
  }
}
/** Consume only this bookmark, after an authorized read or a permanent rejection. */
export function clearLegacyDiscussion(id: string): boolean {
  try {
    const key = legacyDiscussionKey();
    if (sessionStorage.getItem(key) !== id) return false;
    sessionStorage.removeItem(key);
    return true;
  } catch {
    return false;
  }
}
/** One job per address: linking a discussion unlinks any Claim session. */
export function linkDiscussion(id: string | null): void {
  try {
    const url = new URL(window.location.href);
    if (id) {
      url.searchParams.set(DISCUSSION_PARAM, id);
      url.searchParams.delete('preparation');
    } else url.searchParams.delete(DISCUSSION_PARAM);
    if (url.href !== window.location.href)
      window.history.replaceState(window.history.state, '', url);
  } catch {
    /* The current view still works if the browser blocks URL updates. */
  }
}
const validId = (id: string) => {
  if (!/^[a-f0-9]{32}$/.test(id))
    throw new ApiError('Invalid discussion identifier.', 422);
  return id;
};
function receipt(body: unknown, expectedId?: string): DiscussionJob {
  if (!isDiscussionJob(body) || (expectedId && body.job_id !== expectedId))
    throw new ApiError(
      'The service returned an unexpected discussion response. Existing evidence has been retained.',
    );
  return body;
}
export async function getDiscussionCapabilities(signal: AbortSignal) {
  const { body } = await request(
    'discussions/capabilities',
    { headers: { Accept: 'application/json' } },
    signal,
    DISCUSSION_REQUEST_TIMEOUT_MS,
  );
  if (!isDiscussionCapabilities(body))
    throw new ApiError(
      'The service returned incompatible discussion capabilities.',
    );
  return body;
}
export async function submitDiscussion(
  payload: DiscussionRequest,
  idempotencyKey: string,
  signal: AbortSignal,
) {
  if (!isDiscussionRequest(payload))
    throw new ApiError(
      'Enter a main post and valid attributed comments. Check sizes, reply targets and dates.',
      422,
    );
  const { body } = await request(
    'discussions',
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
        'Idempotency-Key': idempotencyKey,
      },
      body: JSON.stringify(payload),
    },
    signal,
    DISCUSSION_REQUEST_TIMEOUT_MS,
  );
  const job = receipt(body);
  if (!sameDiscussionRequest(job.request, payload))
    throw new ApiError(
      'The returned discussion does not match the submitted input.',
    );
  return job;
}
export async function getDiscussion(id: string, signal: AbortSignal) {
  const { body } = await request(
    `discussions/${validId(id)}`,
    { headers: { Accept: 'application/json' } },
    signal,
    DISCUSSION_REQUEST_TIMEOUT_MS,
  );
  return receipt(body, id);
}
export async function cancelDiscussion(id: string, signal: AbortSignal) {
  const { body } = await request(
    `discussions/${validId(id)}/cancel`,
    { method: 'POST', headers: { Accept: 'application/json' } },
    signal,
    DISCUSSION_REQUEST_TIMEOUT_MS,
  );
  return receipt(body, id);
}

export async function updateDiscussionPreparation(
  id: string,
  action: Record<string, unknown>,
  key: string,
  signal: AbortSignal,
) {
  const { body } = await request(
    `discussions/${validId(id)}/preparation`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
        'Idempotency-Key': key,
      },
      body: JSON.stringify(action),
    },
    signal,
    DISCUSSION_REQUEST_TIMEOUT_MS,
  );
  return receipt(body, id);
}
