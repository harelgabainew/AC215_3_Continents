/**
 * Deploy-time configuration served at the site root as `/app-config.json`.
 * A missing file keeps the default same-origin API without sign-in; a file
 * that exists but is invalid fails closed with a configuration error.
 */
export const RUNTIME_CONFIG_PATH = '/app-config.json';

export interface FirebaseWebConfig {
  apiKey: string;
  authDomain: string;
  projectId: string;
  appId: string;
}

export interface RuntimeConfig {
  offline?: boolean;
  /** '' means same-origin `/api/v1/...`. */
  apiBaseUrl: string;
  firebase: FirebaseWebConfig | null;
}

export const DEFAULT_RUNTIME_CONFIG: RuntimeConfig = {
  apiBaseUrl: '',
  firebase: null,
};

export class RuntimeConfigError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'RuntimeConfigError';
  }
}

const FIREBASE_KEYS = ['apiKey', 'authDomain', 'projectId', 'appId'] as const;
const LOCAL_HOSTS = new Set(['localhost', '127.0.0.1', '[::1]']);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function parseApiBaseUrl(value: unknown): string {
  if (value === undefined) return '';
  if (typeof value !== 'string' || !value.trim())
    throw new RuntimeConfigError('apiBaseUrl must be a non-empty string.');
  let url: URL;
  try {
    url = new URL(value.trim());
  } catch {
    throw new RuntimeConfigError('apiBaseUrl must be an absolute URL.');
  }
  const local =
    url.protocol === 'http:' &&
    (LOCAL_HOSTS.has(url.hostname) || url.hostname.endsWith('.localhost'));
  if (url.protocol !== 'https:' && !local)
    throw new RuntimeConfigError(
      'apiBaseUrl must use https (http is allowed only for localhost).',
    );
  if (url.username || url.password || url.search || url.hash)
    throw new RuntimeConfigError(
      'apiBaseUrl must not contain credentials, a query or a fragment.',
    );
  return `${url.origin}${url.pathname}`.replace(/\/+$/, '');
}

function parseFirebase(value: unknown): FirebaseWebConfig | null {
  if (value === undefined) return null;
  if (!isRecord(value))
    throw new RuntimeConfigError('firebase must be an object.');
  const config: Partial<FirebaseWebConfig> = {};
  for (const key of FIREBASE_KEYS) {
    const field = value[key];
    if (typeof field !== 'string' || !field.trim())
      throw new RuntimeConfigError(
        `firebase.${key} must be a non-empty string.`,
      );
    config[key] = field.trim();
  }
  return config as FirebaseWebConfig;
}

export function parseRuntimeConfig(value: unknown): RuntimeConfig {
  if (!isRecord(value))
    throw new RuntimeConfigError('The configuration must be a JSON object.');
  if (value.offline !== undefined && typeof value.offline !== 'boolean')
    throw new RuntimeConfigError('offline must be a boolean.');
  if (value.offline && (value.firebase || value.apiBaseUrl))
    throw new RuntimeConfigError(
      'Offline examples require a local same-origin API without Firebase.',
    );
  return {
    apiBaseUrl: parseApiBaseUrl(value.apiBaseUrl),
    firebase: parseFirebase(value.firebase),
    ...(value.offline ? { offline: true } : {}),
  };
}

/** Fetches the configuration once; never cached by the browser. */
export async function loadRuntimeConfig(): Promise<RuntimeConfig> {
  let response: Response;
  try {
    response = await fetch(RUNTIME_CONFIG_PATH, { cache: 'no-store' });
  } catch {
    throw new RuntimeConfigError('The configuration file could not be loaded.');
  }
  if (response.status === 404) return DEFAULT_RUNTIME_CONFIG;
  if (!response.ok)
    throw new RuntimeConfigError(
      `The configuration file could not be loaded (HTTP ${response.status}).`,
    );
  // A static host's single-page fallback answers unknown paths with the app's
  // HTML. That is an absent file, not a malformed one.
  const type = response.headers.get('Content-Type') ?? '';
  if (type.includes('text/html')) return DEFAULT_RUNTIME_CONFIG;
  let body: unknown;
  try {
    body = await response.json();
  } catch {
    throw new RuntimeConfigError('The configuration file is not valid JSON.');
  }
  return parseRuntimeConfig(body);
}
