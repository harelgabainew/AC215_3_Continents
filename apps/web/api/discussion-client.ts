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
export const discussionStorageKey = () =>
  `antagonist:discussion:${apiUrl('discussions')}`;
export function readSavedDiscussion(): string | null {
  try {
    const id = sessionStorage.getItem(discussionStorageKey());
    return id && /^[a-f0-9]{32}$/.test(id) ? id : null;
  } catch {
    return null;
  }
}
export function saveDiscussionId(id: string | null): void {
  try {
    if (id) sessionStorage.setItem(discussionStorageKey(), id);
    else sessionStorage.removeItem(discussionStorageKey());
  } catch {
    /* Private mode may disallow storage. The current view still works. */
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
