import assert from 'node:assert/strict';
import test from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  ACCOUNT_NOT_ALLOWED_MESSAGE,
  ApiError,
  ApiTimeoutError,
  READINESS_TIMEOUT_MS,
  SESSION_EXPIRED_MESSAGE,
  checkReadiness,
  submitSingleClaim,
} from '../api/client.ts';
import {
  DEFAULT_RUNTIME_CONFIG,
  RuntimeConfigError,
  loadRuntimeConfig,
  parseRuntimeConfig,
} from '../api/runtime-config.ts';
import {
  apiUrl,
  configureApiSession,
  onSessionExpired,
  resetApiSession,
} from '../api/session.ts';
import { describeSignInError } from '../features/auth/sign-in-errors.ts';
import { receipt, REFERENCE_CLAIM } from './live-fixtures.mjs';
import { loadComponent } from './render-component.mjs';

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
const signal = () => new AbortController().signal;
const TOKEN = 'header.payload.signature';
const firebase = {
  apiKey: 'web-key',
  authDomain: 'antagonist.firebaseapp.com',
  projectId: 'antagonist',
  appId: '1:123:web:abc',
};

test.afterEach(() => resetApiSession());

test('requests stay same-origin until a base URL is configured', async (t) => {
  assert.equal(apiUrl('ready'), '/api/v1/ready');
  configureApiSession({ apiBaseUrl: 'https://antagonist-api-xyz.run.app/' });
  assert.equal(
    apiUrl('analyze'),
    'https://antagonist-api-xyz.run.app/api/v1/analyze',
  );
  const urls = [];
  t.mock.method(globalThis, 'fetch', async (url) => {
    urls.push(url);
    return url.endsWith('/ready')
      ? json({ ready: true, mode: 'live' })
      : json(receipt());
  });
  await checkReadiness(signal());
  await submitSingleClaim(REFERENCE_CLAIM, signal());
  assert.deepEqual(urls, [
    'https://antagonist-api-xyz.run.app/api/v1/ready',
    'https://antagonist-api-xyz.run.app/api/v1/analyze',
  ]);
});

test('the Authorization header is sent only with a token provider', async (t) => {
  const seen = [];
  t.mock.method(globalThis, 'fetch', async (_url, options) => {
    seen.push(options);
    return json(receipt());
  });
  await submitSingleClaim(REFERENCE_CLAIM, signal());
  configureApiSession({ getToken: async () => TOKEN });
  await submitSingleClaim(REFERENCE_CLAIM, signal());
  assert.equal(seen.length, 2);
  assert.equal('Authorization' in seen[0].headers, false);
  assert.equal(seen[1].headers.Authorization, `Bearer ${TOKEN}`);
  assert.equal(seen[1].headers['Content-Type'], 'application/json');
  assert.equal(seen[1].credentials, undefined);
  assert.equal(seen[1].signal.aborted, false);
});

test('readiness also carries the token', async (t) => {
  configureApiSession({ getToken: async () => TOKEN });
  t.mock.method(globalThis, 'fetch', async (_url, options) => {
    assert.equal(options.headers.Authorization, `Bearer ${TOKEN}`);
    assert.equal(options.headers.Accept, 'application/json');
    return json({ ready: true, mode: 'live' });
  });
  await checkReadiness(signal());
});

test('401 asks the user to sign in again and notifies the gate', async (t) => {
  configureApiSession({ getToken: async () => TOKEN });
  let expired = 0;
  const stop = onSessionExpired(() => expired++);
  t.after(stop);
  t.mock.method(globalThis, 'fetch', async () =>
    json({ detail: 'invalid token' }, 401),
  );
  await assert.rejects(
    submitSingleClaim(REFERENCE_CLAIM, signal()),
    (error) =>
      error instanceof ApiError &&
      error.status === 401 &&
      error.message === SESSION_EXPIRED_MESSAGE &&
      !error.message.includes(TOKEN),
  );
  assert.equal(expired, 1);
});

test('403 explains the account is not allowed without ending the session', async (t) => {
  configureApiSession({ getToken: async () => TOKEN });
  let expired = 0;
  const stop = onSessionExpired(() => expired++);
  t.after(stop);
  t.mock.method(globalThis, 'fetch', async () =>
    json({ detail: 'forbidden' }, 403),
  );
  for (const invoke of [
    () => submitSingleClaim(REFERENCE_CLAIM, signal()),
    () => checkReadiness(signal()),
  ]) {
    await assert.rejects(
      invoke(),
      (error) =>
        error instanceof ApiError &&
        error.status === 403 &&
        error.message === ACCOUNT_NOT_ALLOWED_MESSAGE,
    );
  }
  assert.equal(expired, 0);
});

test('a missing token ends the session before any request is sent', async (t) => {
  configureApiSession({ getToken: async () => null });
  let expired = 0;
  const stop = onSessionExpired(() => expired++);
  t.after(stop);
  const fetchMock = t.mock.method(globalThis, 'fetch', async () =>
    json(receipt()),
  );
  await assert.rejects(submitSingleClaim(REFERENCE_CLAIM, signal()), {
    message: SESSION_EXPIRED_MESSAGE,
  });
  assert.equal(fetchMock.mock.callCount(), 0);
  assert.equal(expired, 1);
});

test('a failing token provider is a retryable request error', async (t) => {
  configureApiSession({
    getToken: async () => {
      throw new Error(`refresh failed for ${TOKEN}`);
    },
  });
  const fetchMock = t.mock.method(globalThis, 'fetch', async () =>
    json(receipt()),
  );
  await assert.rejects(
    submitSingleClaim(REFERENCE_CLAIM, signal()),
    (error) =>
      error instanceof ApiError &&
      error.status === null &&
      error.message.includes('retry') &&
      !error.message.includes(TOKEN),
  );
  assert.equal(fetchMock.mock.callCount(), 0);
});

test('cancellation and deadlines still apply while the token is pending', async (t) => {
  let release;
  configureApiSession({
    getToken: () =>
      new Promise((resolve) => {
        release = () => resolve(TOKEN);
      }),
  });
  const fetchMock = t.mock.method(globalThis, 'fetch', async () =>
    json(receipt()),
  );
  const controller = new AbortController();
  const cancelled = submitSingleClaim(REFERENCE_CLAIM, controller.signal);
  controller.abort();
  await assert.rejects(cancelled, { name: 'AbortError' });
  release();

  t.mock.timers.enable({ apis: ['setTimeout'] });
  const timedOut = checkReadiness(signal());
  t.mock.timers.tick(READINESS_TIMEOUT_MS);
  await assert.rejects(timedOut, ApiTimeoutError);
  release();
  await Promise.resolve();
  assert.equal(fetchMock.mock.callCount(), 0);
});

test('a missing app-config.json keeps same-origin requests without sign-in', async (t) => {
  for (const response of [
    () => new Response('Not found', { status: 404 }),
    // Single-page fallback from a static host.
    () =>
      new Response('<!doctype html><html></html>', {
        headers: { 'Content-Type': 'text/html; charset=utf-8' },
      }),
  ]) {
    const fetchMock = t.mock.method(globalThis, 'fetch', async () =>
      response(),
    );
    assert.deepEqual(await loadRuntimeConfig(), DEFAULT_RUNTIME_CONFIG);
    const [url, options] = fetchMock.mock.calls[0].arguments;
    assert.equal(url, '/app-config.json');
    assert.equal(options.cache, 'no-store');
    fetchMock.mock.restore();
  }
});

test('a valid app-config.json sets the API origin and Firebase project', async (t) => {
  t.mock.method(globalThis, 'fetch', async () =>
    json({
      apiBaseUrl: 'https://antagonist-api-xyz.run.app/',
      firebase: { ...firebase, measurementId: 'ignored' },
    }),
  );
  assert.deepEqual(await loadRuntimeConfig(), {
    apiBaseUrl: 'https://antagonist-api-xyz.run.app',
    firebase,
  });
  assert.deepEqual(parseRuntimeConfig({}), DEFAULT_RUNTIME_CONFIG);
  assert.deepEqual(
    parseRuntimeConfig({ apiBaseUrl: 'http://localhost:8002//' }),
    { apiBaseUrl: 'http://localhost:8002', firebase: null },
  );
  assert.equal(
    parseRuntimeConfig({ apiBaseUrl: 'http://127.0.0.1:8002' }).apiBaseUrl,
    'http://127.0.0.1:8002',
  );
});

test('an existing but invalid app-config.json fails closed', async (t) => {
  const invalid = [
    () => new Response('{"apiBaseUrl": ', { status: 200 }),
    () => json(['not', 'an', 'object']),
    () => json({ firebase: 'antagonist' }),
    () => json({ firebase: { ...firebase, appId: '' } }),
    () => json({ firebase: { apiKey: 'web-key' } }),
    () => json({ apiBaseUrl: 'http://antagonist-api.run.app' }),
    () => json({ apiBaseUrl: '/api' }),
    () => json({ apiBaseUrl: 42 }),
    () => json({ apiBaseUrl: 'https://user:pass@api.example.com' }),
    () => json({ apiBaseUrl: 'https://api.example.com/?x=1' }),
    () => json({ detail: 'error' }, 500),
    () => {
      throw new TypeError('Failed to fetch');
    },
  ];
  for (const [index, response] of invalid.entries()) {
    await t.test(String(index), async (t) => {
      t.mock.method(globalThis, 'fetch', async () => response());
      await assert.rejects(loadRuntimeConfig(), RuntimeConfigError);
    });
  }
});

test('sign-in errors are explained, except when the user closes the popup', () => {
  assert.equal(describeSignInError({ code: 'auth/popup-closed-by-user' }), '');
  assert.equal(
    describeSignInError({ code: 'auth/cancelled-popup-request' }),
    '',
  );
  assert.match(
    describeSignInError({ code: 'auth/unauthorized-domain' }),
    /not authorized/,
  );
  assert.match(
    describeSignInError({ code: 'auth/internal-error' }),
    /\(auth\/internal-error\)/,
  );
  assert.match(describeSignInError(new Error('boom')), /sign-in failed/);
});

test('the gate renders nothing until configuration loads, then the header is unchanged without sign-in', async () => {
  const auth = new URL('../features/auth/', import.meta.url);
  const AuthGate = await loadComponent(new URL('AuthGate.tsx', auth));
  const AccountControl = await loadComponent(
    new URL('AccountControl.tsx', auth),
  );
  const AccountContext = await loadComponent(
    new URL('account-context.ts', auth),
    'AccountContext',
  );
  const header = createElement('details', { className: 'demo-info' }, 'Demo');
  assert.equal(renderToStaticMarkup(createElement(AuthGate, null, header)), '');
  assert.equal(
    renderToStaticMarkup(createElement(AccountControl, null, header)),
    renderToStaticMarkup(header),
  );
  const signedIn = renderToStaticMarkup(
    createElement(
      AccountContext.Provider,
      { value: { email: 'person@example.com', signOut: () => {} } },
      createElement(AccountControl, null, header),
    ),
  );
  assert.match(signedIn, /class="demo-info"/);
  assert.match(signedIn, /person@example.com/);
  assert.match(signedIn, />Sign out</);
});
