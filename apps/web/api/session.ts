/**
 * Browser API session: the API origin and an optional ID-token provider.
 * The sign-in gate configures it; the API client reads it for every request.
 * Tokens are fetched per request and never stored or logged here.
 */
export type TokenProvider = () => Promise<string | null>;

let apiBaseUrl = '';
let tokenProvider: TokenProvider | null = null;
let accountId: string | null = null;
let offline = false;
export const isOfflineSession = () => offline;
const expiredListeners = new Set<() => void>();

/** `baseUrl` is an already validated origin without a trailing slash, or '' for same-origin. */
export function configureApiSession(options: {
  apiBaseUrl?: string;
  getToken?: TokenProvider | null;
  /** The signed-in account's stable ID; scopes browser-side request history. */
  accountId?: string | null;
  offline?: boolean;
}): void {
  if (options.apiBaseUrl !== undefined)
    apiBaseUrl = options.apiBaseUrl.replace(/\/+$/, '');
  if (options.getToken !== undefined) tokenProvider = options.getToken;
  if (options.accountId !== undefined) accountId = options.accountId;
  if (options.offline !== undefined) offline = options.offline;
}

/** Restores same-origin requests without authentication. */
export function resetApiSession(): void {
  apiBaseUrl = '';
  tokenProvider = null;
  accountId = null;
  offline = false;
}

/** Null when no sign-in gate is configured or nobody is signed in. */
export function getAccountId(): string | null {
  return accountId;
}

export function apiUrl(path: string): string {
  return `${apiBaseUrl}/api/v1/${path}`;
}

export function getTokenProvider(): TokenProvider | null {
  return tokenProvider;
}

/** Subscribe to API 401 responses; returns an unsubscribe function. */
export function onSessionExpired(listener: () => void): () => void {
  expiredListeners.add(listener);
  return () => {
    expiredListeners.delete(listener);
  };
}

export function notifySessionExpired(): void {
  for (const listener of expiredListeners) listener();
}
