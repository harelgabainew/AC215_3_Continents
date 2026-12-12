/**
 * Browser-side request history. The API has no "list my jobs" endpoint, so the
 * browser remembers the claim and discussion jobs it submitted: the job ID, a
 * short preview of the submitted text, the submission time and the server's
 * expiry. Entries live in localStorage, scoped to the API and the signed-in
 * account, and are dropped once the server's copy has expired. Reopening an
 * entry uses the existing owner-checked status endpoints.
 */
import { apiUrl, getAccountId } from './session.ts';

export type HistoryKind = 'claim' | 'discussion';
export interface HistoryEntry {
  kind: HistoryKind;
  id: string;
  /** At most PREVIEW_LENGTH characters of the submitted text. */
  preview: string;
  /** Number of contributions in a discussion. */
  posts?: number;
  /** ISO time the browser received the job. */
  submittedAt: string;
  /** ISO time the server stops serving the job, from its own response. */
  expiresAt: string;
}

export const HISTORY_LIMIT = 10;
export const PREVIEW_LENGTH = 140;
const JOB_ID = /^[a-f0-9]{32}$/;

export const historyStorageKey = () =>
  `antagonist:history:v1:${apiUrl('')}:${getAccountId() ?? 'local'}`;

/** Collapses whitespace and cuts the text to PREVIEW_LENGTH characters. */
export function previewText(text: string): string {
  const flat = text.replace(/\s+/g, ' ').trim();
  return flat.length <= PREVIEW_LENGTH
    ? flat
    : `${flat.slice(0, PREVIEW_LENGTH - 1).trimEnd()}…`;
}

const validTime = (value: unknown): value is string =>
  typeof value === 'string' && Number.isFinite(Date.parse(value));

function isEntry(value: unknown): value is HistoryEntry {
  if (!value || typeof value !== 'object') return false;
  const e = value as Record<string, unknown>;
  return (
    (e.kind === 'claim' || e.kind === 'discussion') &&
    typeof e.id === 'string' &&
    JOB_ID.test(e.id) &&
    typeof e.preview === 'string' &&
    e.preview.length <= PREVIEW_LENGTH &&
    (e.posts === undefined ||
      (Number.isInteger(e.posts) && (e.posts as number) > 0)) &&
    validTime(e.submittedAt) &&
    validTime(e.expiresAt)
  );
}

function storage(): Storage | null {
  try {
    return globalThis.localStorage ?? null;
  } catch {
    return null;
  }
}

function write(entries: HistoryEntry[]): void {
  try {
    const store = storage();
    if (!store) return;
    if (entries.length)
      store.setItem(historyStorageKey(), JSON.stringify(entries));
    else store.removeItem(historyStorageKey());
  } catch {
    /* Private mode or a full quota: history is optional. */
  }
}

/** Newest first. Expired and malformed entries are removed from storage. */
export function readHistory(now = Date.now()): HistoryEntry[] {
  let raw: string | null = null;
  try {
    raw = storage()?.getItem(historyStorageKey()) ?? null;
  } catch {
    return [];
  }
  if (raw === null) return [];
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    parsed = null;
  }
  const stored = Array.isArray(parsed) ? parsed : [];
  const live = stored
    .filter(isEntry)
    .filter((e) => Date.parse(e.expiresAt) > now)
    .slice(0, HISTORY_LIMIT);
  if (live.length !== stored.length || !Array.isArray(parsed)) write(live);
  return live;
}

/** Adds a newly accepted job. A repeated (idempotent) submission keeps its place. */
export function recordHistory(
  job: {
    kind: HistoryKind;
    id: string;
    text: string;
    expiresAt: string;
    posts?: number;
  },
  now = Date.now(),
): void {
  if (!JOB_ID.test(job.id) || !validTime(job.expiresAt)) return;
  const current = readHistory(now);
  if (current.some((e) => e.kind === job.kind && e.id === job.id)) return;
  const entry: HistoryEntry = {
    kind: job.kind,
    id: job.id,
    preview: previewText(job.text),
    ...(job.posts ? { posts: job.posts } : {}),
    submittedAt: new Date(now).toISOString(),
    expiresAt: job.expiresAt,
  };
  write([entry, ...current].slice(0, HISTORY_LIMIT));
}

/** Drops an entry the server no longer serves to this account. */
export function forgetHistory(kind: HistoryKind, id: string): void {
  const current = readHistory();
  const next = current.filter((e) => !(e.kind === kind && e.id === id));
  if (next.length !== current.length) write(next);
}

export function clearHistory(): void {
  write([]);
}

/** The page address that reopens an entry: `?preparation=` or `?discussion=`. */
export function historyLocation(entry: HistoryEntry, href: string): string {
  const url = new URL(href);
  const [param, other] =
    entry.kind === 'claim'
      ? ['preparation', 'discussion']
      : ['discussion', 'preparation'];
  url.searchParams.set(param, entry.id);
  url.searchParams.delete(other);
  url.hash = '';
  return url.toString();
}

const sameDay = (a: Date, b: Date) =>
  a.getFullYear() === b.getFullYear() &&
  a.getMonth() === b.getMonth() &&
  a.getDate() === b.getDate();

/** Compact submission time: "Just now", "12 min ago", "Today, 2:30 PM", "Dec 8, 2:30 PM". */
export function formatHistoryTime(
  iso: string,
  now = Date.now(),
  locale?: string,
): string {
  const at = new Date(iso);
  const minutes = Math.floor((now - at.getTime()) / 60_000);
  if (minutes < 1) return 'Just now';
  if (minutes < 60) return `${minutes} min ago`;
  const clock = at.toLocaleTimeString(locale, {
    hour: 'numeric',
    minute: '2-digit',
  });
  const today = new Date(now);
  if (sameDay(at, today)) return `Today, ${clock}`;
  const yesterday = new Date(now);
  yesterday.setDate(yesterday.getDate() - 1);
  if (sameDay(at, yesterday)) return `Yesterday, ${clock}`;
  return `${at.toLocaleDateString(locale, { month: 'short', day: 'numeric' })}, ${clock}`;
}
