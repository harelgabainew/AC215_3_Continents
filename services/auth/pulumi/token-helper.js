#!/usr/bin/env node
/*
 * Firebase ID token helper (DEV TOOL ONLY).
 *
 * Until a real frontend exists, this serves a single local page where a
 * developer can sign in with Google through Firebase Authentication and copy
 * the resulting Firebase ID token (a JWT) to call the API with
 * `Authorization: Bearer <token>`.
 *
 * Usage (from services/auth/pulumi, after `pulumi up` has created the
 * Firebase web app):
 *
 *   node token-helper.js
 *   # then open http://localhost:5001 (must be "localhost", not 127.0.0.1,
 *   # because Firebase's authorized domains include localhost only)
 *
 * Options (environment variables):
 *   FIREBASE_CONFIG  JSON string with apiKey, authDomain, projectId, appId.
 *                    When set, `pulumi stack output firebaseConfig --json`
 *                    is not run.
 *   PORT             Port to listen on (default 5001). The server binds to
 *                    127.0.0.1 only. Not 5000: macOS AirPlay Receiver listens
 *                    there and would answer the browser's localhost request.
 *   API_URL          Base URL of the API, used in the curl example
 *                    (default: the placeholder https://<api-url>).
 *
 * Notes:
 *   - A Firebase ID token is valid for one hour. Use "Refresh token" on the
 *     page to get a fresh one.
 *   - Tokens are bearer credentials: anyone holding one can call the API as
 *     you until it expires. Do not paste them into chat, tickets, docs, logs
 *     or any other shared place.
 *   - This is a local development aid, not production code. Requires
 *     Node 20+ and has no npm dependencies.
 */
'use strict';

const http = require('node:http');
const { execFileSync } = require('node:child_process');

const FIREBASE_SDK_VERSION = '10.12.2';
const REQUIRED_KEYS = ['apiKey', 'authDomain', 'projectId', 'appId'];
const HOST = '127.0.0.1';
const PORT = Number.parseInt(process.env.PORT || '5001', 10);

function fail(message) {
  console.error(`token-helper: ${message}`);
  process.exit(1);
}

function loadFirebaseConfig() {
  let raw;
  let source;
  if (process.env.FIREBASE_CONFIG) {
    raw = process.env.FIREBASE_CONFIG;
    source = 'env FIREBASE_CONFIG';
  } else {
    source = '`pulumi stack output firebaseConfig --json`';
    try {
      raw = execFileSync('pulumi', ['stack', 'output', 'firebaseConfig', '--json'], {
        cwd: __dirname,
        encoding: 'utf8',
        stdio: ['ignore', 'pipe', 'pipe'],
      });
    } catch (err) {
      if (err.code === 'ENOENT') {
        fail(
          'the `pulumi` CLI was not found on PATH. Install it, or set FIREBASE_CONFIG ' +
            'to the Firebase web config JSON.'
        );
      }
      const stderr = err.stderr ? String(err.stderr).trim() : err.message;
      fail(
        `${source} failed (run from ${__dirname}; has \`pulumi up\` been run and is the ` +
          `right stack selected?).\n${stderr}\n` +
          'Alternatively set FIREBASE_CONFIG to the Firebase web config JSON.'
      );
    }
  }

  let config;
  try {
    config = JSON.parse(raw);
    // Tolerate an output that is itself a JSON-encoded string.
    if (typeof config === 'string' && config !== '[secret]') config = JSON.parse(config);
  } catch (err) {
    fail(`could not parse the Firebase config from ${source} as JSON: ${err.message}`);
  }
  if (config === '[secret]') {
    fail(
      `${source} returned "[secret]". Run \`pulumi stack output firebaseConfig --json ` +
        '--show-secrets` yourself and pass the result in FIREBASE_CONFIG.'
    );
  }
  if (!config || typeof config !== 'object' || Array.isArray(config)) {
    fail(`the Firebase config from ${source} must be a JSON object.`);
  }
  const missing = REQUIRED_KEYS.filter(
    (key) => typeof config[key] !== 'string' || config[key].trim() === ''
  );
  if (missing.length > 0) {
    fail(
      `the Firebase config from ${source} is missing: ${missing.join(', ')}. ` +
        `Expected keys: ${REQUIRED_KEYS.join(', ')}.`
    );
  }
  // Pass only the keys the web SDK needs, plus a few optional standard ones.
  const picked = {};
  for (const key of [...REQUIRED_KEYS, 'storageBucket', 'messagingSenderId', 'measurementId']) {
    if (typeof config[key] === 'string' && config[key] !== '') picked[key] = config[key];
  }
  return picked;
}

// JSON for embedding inside an inline <script>: escaping "<" prevents
// "</script>" or "<!--" in a value from breaking out of the script element.
function scriptJson(value) {
  return JSON.stringify(value)
    .replace(/</g, '\\u003c')
    .replace(/\u2028/g, '\\u2028')
    .replace(/\u2029/g, '\\u2029');
}

function originOf(host) {
  try {
    const url = new URL(/^https?:\/\//i.test(host) ? host : `https://${host}`);
    return url.origin;
  } catch {
    return null;
  }
}

// Firebase's popup flow needs: the SDK modules from www.gstatic.com, gapi
// scripts from apis.google.com, a hidden iframe from
// https://<authDomain>/__/auth/iframe, and XHRs to identitytoolkit /
// securetoken (*.googleapis.com). The popup window itself is not governed by
// this page's CSP. Do not add Cross-Origin-Opener-Policy: same-origin, which
// would break communication with the popup.
function buildCsp(authDomainOrigin) {
  const google = [
    'https://*.googleapis.com',
    'https://*.firebaseapp.com',
    'https://apis.google.com',
    'https://accounts.google.com',
    'https://www.gstatic.com',
  ];
  if (authDomainOrigin && !google.includes(authDomainOrigin)) google.push(authDomainOrigin);
  const sources = google.join(' ');
  return [
    "default-src 'self'",
    "script-src 'self' 'unsafe-inline' https://www.gstatic.com https://apis.google.com",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: https:",
    `connect-src 'self' ${sources}`,
    `frame-src ${sources}`,
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'none'",
    "frame-ancestors 'none'",
  ].join('; ');
}

function renderPage(firebaseConfig, apiUrl) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Firebase Token Helper</title>
<style>
  :root {
    color-scheme: light dark;
    --bg: #f7f7f8; --panel: #ffffff; --text: #1d1d20; --muted: #5f6368;
    --border: #d7d9de; --accent: #1a73e8; --accent-text: #ffffff;
    --code-bg: #f1f3f4; --err-bg: #fdecea; --err-border: #f5c2bd; --err-text: #8a1c12;
    --warn: #8a5a00;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #16171a; --panel: #1f2125; --text: #e8eaed; --muted: #a0a4ab;
      --border: #3a3d43; --accent: #8ab4f8; --accent-text: #0b1b33;
      --code-bg: #26282d; --err-bg: #3a1d1b; --err-border: #6b2c27; --err-text: #f6b8b1;
      --warn: #f3c56b;
    }
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--text);
    font: 15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  }
  main { max-width: 860px; margin: 0 auto; padding: 24px 16px 48px; }
  h1 { font-size: 1.4rem; margin: 0 0 4px; }
  h2 { font-size: 1rem; margin: 0 0 8px; }
  p { margin: 0 0 8px; }
  .muted { color: var(--muted); }
  .warn { color: var(--warn); }
  section {
    background: var(--panel); border: 1px solid var(--border); border-radius: 8px;
    padding: 16px; margin-top: 16px;
  }
  .row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  button {
    font: inherit; padding: 6px 14px; border-radius: 6px; cursor: pointer;
    border: 1px solid var(--border); background: var(--panel); color: var(--text);
  }
  button.primary { background: var(--accent); color: var(--accent-text); border-color: var(--accent); }
  button:disabled { opacity: 0.5; cursor: not-allowed; }
  textarea, pre {
    width: 100%; margin: 8px 0; padding: 10px; border-radius: 6px;
    border: 1px solid var(--border); background: var(--code-bg); color: var(--text);
    font: 13px/1.45 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  }
  textarea { resize: vertical; min-height: 120px; word-break: break-all; }
  pre { white-space: pre-wrap; word-break: break-all; overflow-x: auto; }
  #error {
    display: none; margin-top: 16px; padding: 12px 16px; border-radius: 8px;
    background: var(--err-bg); border: 1px solid var(--err-border); color: var(--err-text);
  }
  #error code { font-weight: 600; }
  #status { font-weight: 600; }
</style>
</head>
<body>
<main>
  <h1>Firebase Token Helper</h1>
  <p class="muted">Dev tool: sign in with Google and copy a Firebase ID token for
    <code>Authorization: Bearer &lt;token&gt;</code>. Tokens last one hour.</p>
  <p class="warn">The token is a bearer credential. Do not paste it into shared places.</p>

  <div id="error" role="alert"></div>

  <section>
    <h2>Account</h2>
    <p>Status: <span id="status">Loading Firebase SDK...</span></p>
    <div class="row">
      <button id="sign-in" class="primary" disabled>Sign in with Google</button>
      <button id="sign-out" disabled>Sign out</button>
    </div>
  </section>

  <section>
    <h2>ID token</h2>
    <textarea id="token" readonly spellcheck="false" placeholder="Sign in to get a token"></textarea>
    <div class="row">
      <button id="refresh" disabled>Refresh token</button>
      <button id="copy-token" disabled>Copy token</button>
      <span id="expiry" class="muted"></span>
    </div>
  </section>

  <section>
    <h2>Decoded claims</h2>
    <pre id="claims">(not signed in)</pre>
  </section>

  <section>
    <h2>curl example</h2>
    <pre id="curl"></pre>
    <div class="row"><button id="copy-curl">Copy curl</button></div>
  </section>
</main>

<script>
  // Shows SDK load failures (for example, a blocked network or CSP issue).
  window.addEventListener('error', function (e) {
    var box = document.getElementById('error');
    box.style.display = 'block';
    box.textContent = 'Error: ' + (e.message || 'failed to load a script');
  });
</script>
<script type="module">
  import { initializeApp } from 'https://www.gstatic.com/firebasejs/${FIREBASE_SDK_VERSION}/firebase-app.js';
  import {
    getAuth, GoogleAuthProvider, signInWithPopup, signOut, onAuthStateChanged,
  } from 'https://www.gstatic.com/firebasejs/${FIREBASE_SDK_VERSION}/firebase-auth.js';

  const firebaseConfig = ${scriptJson(firebaseConfig)};
  const apiUrl = ${scriptJson(apiUrl)};

  const $ = (id) => document.getElementById(id);
  const HINTS = {
    'auth/unauthorized-domain':
      'Open this page at http://localhost (not 127.0.0.1) and make sure "localhost" is listed under Firebase Authentication > Settings > Authorized domains.',
    'auth/operation-not-allowed':
      'Enable the Google provider in Firebase Authentication > Sign-in method for this project.',
    'auth/popup-blocked':
      'Your browser blocked the sign-in popup. Allow popups for localhost and click "Sign in with Google" again.',
  };

  function showError(err) {
    const box = $('error');
    box.replaceChildren();
    const code = err && err.code ? String(err.code) : '';
    const message = err && err.message ? String(err.message) : String(err);
    const line = document.createElement('div');
    if (code) {
      const c = document.createElement('code');
      c.textContent = code;
      line.append(c, ': ');
    }
    line.append(message);
    box.append(line);
    if (HINTS[code]) {
      const hint = document.createElement('div');
      hint.textContent = 'Hint: ' + HINTS[code];
      box.append(hint);
    }
    box.style.display = 'block';
  }

  function clearError() {
    $('error').style.display = 'none';
    $('error').replaceChildren();
  }

  function decodeJwtPayload(token) {
    const part = token.split('.')[1] || '';
    let b64 = part.replace(/-/g, '+').replace(/_/g, '/');
    while (b64.length % 4) b64 += '=';
    const bytes = Uint8Array.from(atob(b64), (ch) => ch.charCodeAt(0));
    return JSON.parse(new TextDecoder().decode(bytes));
  }

  function curlCommand(token) {
    const base = apiUrl.replace(/\\/+$/, '');
    return 'curl -H "Authorization: Bearer ' + (token || '<token>') + '" ' + base + '/api/v1/examples';
  }

  function render(user, token) {
    $('token').value = token || '';
    $('curl').textContent = curlCommand(token);
    $('sign-in').disabled = !!user;
    $('sign-out').disabled = !user;
    $('refresh').disabled = !user;
    $('copy-token').disabled = !token;
    if (!user) {
      $('status').textContent = 'Signed out';
      $('claims').textContent = '(not signed in)';
      $('expiry').textContent = '';
      return;
    }
    $('status').textContent = 'Signed in as ' + (user.email || user.uid);
    if (!token) return;
    try {
      const c = decodeJwtPayload(token);
      const exp = typeof c.exp === 'number' ? new Date(c.exp * 1000).toLocaleString() : null;
      $('claims').textContent = JSON.stringify({
        email: c.email,
        email_verified: c.email_verified,
        sub: c.sub,
        uid: user.uid,
        iss: c.iss,
        aud: c.aud,
        exp: exp,
      }, null, 2);
      $('expiry').textContent = exp ? 'Expires ' + exp : '';
    } catch (err) {
      $('claims').textContent = '(could not decode token)';
      showError(err);
    }
  }

  async function copyText(text, button) {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.append(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
    }
    const label = button.textContent;
    button.textContent = 'Copied';
    setTimeout(() => { button.textContent = label; }, 1200);
  }

  let app;
  let auth;
  try {
    app = initializeApp(firebaseConfig);
    auth = getAuth(app);
  } catch (err) {
    $('status').textContent = 'Firebase failed to initialize';
    showError(err);
    throw err;
  }
  const provider = new GoogleAuthProvider();
  provider.setCustomParameters({ prompt: 'select_account' });

  render(null, '');
  $('status').textContent = 'Checking session...';

  onAuthStateChanged(auth, async (user) => {
    if (!user) { render(null, ''); return; }
    try {
      render(user, await user.getIdToken());
    } catch (err) {
      render(user, '');
      showError(err);
    }
  });

  $('sign-in').addEventListener('click', async () => {
    clearError();
    try {
      await signInWithPopup(auth, provider);
    } catch (err) {
      showError(err);
    }
  });

  $('sign-out').addEventListener('click', async () => {
    clearError();
    try {
      await signOut(auth);
    } catch (err) {
      showError(err);
    }
  });

  $('refresh').addEventListener('click', async () => {
    clearError();
    const user = auth.currentUser;
    if (!user) return;
    try {
      render(user, await user.getIdToken(true));
    } catch (err) {
      showError(err);
    }
  });

  $('copy-token').addEventListener('click', (e) => copyText($('token').value, e.currentTarget));
  $('copy-curl').addEventListener('click', (e) => copyText($('curl').textContent, e.currentTarget));
</script>
</body>
</html>
`;
}

function main() {
  if (!Number.isInteger(PORT) || PORT < 1 || PORT > 65535) {
    fail(`PORT must be an integer between 1 and 65535, got "${process.env.PORT}".`);
  }
  const firebaseConfig = loadFirebaseConfig();
  const apiUrl = process.env.API_URL || 'https://<api-url>';
  const page = Buffer.from(renderPage(firebaseConfig, apiUrl), 'utf8');
  const csp = buildCsp(originOf(firebaseConfig.authDomain));

  const server = http.createServer((req, res) => {
    let pathname;
    try {
      pathname = new URL(req.url, 'http://localhost').pathname;
    } catch {
      pathname = null;
    }
    res.setHeader('X-Token-Helper', '1');
    if (pathname !== '/') {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Not found\n');
      return;
    }
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      res.writeHead(405, { Allow: 'GET, HEAD', 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Method not allowed\n');
      return;
    }
    res.writeHead(200, {
      'Content-Type': 'text/html; charset=utf-8',
      'Content-Length': page.length,
      'Content-Security-Policy': csp,
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
    });
    res.end(req.method === 'HEAD' ? undefined : page);
  });

  server.on('error', (err) => {
    if (err.code === 'EADDRINUSE') {
      fail(
        `port ${PORT} on ${HOST} is already in use. Set PORT to another port ` +
          '(for example PORT=5055).'
      );
    }
    fail(err.message);
  });

  server.listen(PORT, HOST, () => {
    console.log(`Firebase token helper for project "${firebaseConfig.projectId}" (dev tool only)`);
    console.log(`Open http://localhost:${PORT}`);
    console.log('Tokens are bearer credentials and last one hour; do not paste them into shared places.');
    console.log('Press Ctrl+C to stop.');
    warnIfLocalhostIsShadowed();
  });

  // Browsers may resolve "localhost" to ::1 first. This server listens on
  // 127.0.0.1 only, so another process on [::1]:PORT (such as macOS AirPlay
  // Receiver on port 5000) would receive the browser's request instead.
  function warnIfLocalhostIsShadowed() {
    const probe = http.get({ host: '::1', family: 6, port: PORT, path: '/', timeout: 1000 }, (res) => {
      res.resume();
      if (res.headers['x-token-helper'] !== '1') {
        console.warn(
          `Warning: another process is listening on [::1]:${PORT}, so http://localhost:${PORT} ` +
            'may not reach this helper (on macOS this is usually AirPlay Receiver). ' +
            'Restart with another PORT, for example PORT=5055.'
        );
      }
    });
    probe.on('timeout', () => probe.destroy());
    probe.on('error', () => {});
  }

  const stop = () => {
    server.close(() => process.exit(0));
    server.closeAllConnections();
  };
  process.on('SIGINT', stop);
  process.on('SIGTERM', stop);
}

main();
