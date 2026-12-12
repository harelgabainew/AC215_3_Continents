import assert from 'node:assert/strict';
import test from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  HISTORY_LIMIT,
  PREVIEW_LENGTH,
  clearHistory,
  forgetHistory,
  formatHistoryTime,
  historyLocation,
  historyStorageKey,
  previewText,
  readHistory,
  recordHistory,
} from '../api/history.ts';
import { configureApiSession, resetApiSession } from '../api/session.ts';
import { loadComponent } from './render-component.mjs';

const NOW = Date.parse('2026-12-12T15:00:00Z');
const LATER = '2026-12-19T15:00:00Z';
const id = (c) => c.repeat(32);

/** Node has no localStorage without a flag; a Map stands in for it. */
function useFakeStorage() {
  const items = new Map();
  const fake = {
    getItem: (k) => (items.has(k) ? items.get(k) : null),
    setItem: (k, v) => items.set(k, String(v)),
    removeItem: (k) => items.delete(k),
  };
  Object.defineProperty(globalThis, 'localStorage', {
    value: fake,
    configurable: true,
  });
  return items;
}

test.beforeEach(() => useFakeStorage());
test.afterEach(() => {
  resetApiSession();
  delete globalThis.localStorage;
});

test('records newest first and keeps only a short preview', () => {
  const long = 'Inflation fell   while\nunemployment rose. '.repeat(20);
  recordHistory(
    { kind: 'claim', id: id('a'), text: 'First claim', expiresAt: LATER },
    NOW - 60_000,
  );
  recordHistory(
    {
      kind: 'discussion',
      id: id('b'),
      text: long,
      posts: 3,
      expiresAt: LATER,
    },
    NOW,
  );
  const [latest, earlier] = readHistory(NOW);
  assert.equal(latest.kind, 'discussion');
  assert.equal(latest.posts, 3);
  assert.equal(latest.preview.length, PREVIEW_LENGTH);
  assert.ok(latest.preview.endsWith('…'));
  assert.doesNotMatch(latest.preview, /\s{2}|\n/);
  assert.equal(earlier.preview, 'First claim');
  assert.equal(earlier.submittedAt, new Date(NOW - 60_000).toISOString());
  // The full text is never written to storage.
  assert.ok(!localStorage.getItem(historyStorageKey()).includes(long));
});

test('a repeated idempotent submission keeps one entry and its place', () => {
  const job = { kind: 'claim', id: id('a'), text: 'x', expiresAt: LATER };
  recordHistory(job, NOW - 5000);
  recordHistory(
    { kind: 'claim', id: id('b'), text: 'y', expiresAt: LATER },
    NOW - 1000,
  );
  recordHistory(job, NOW);
  assert.deepEqual(
    readHistory(NOW).map((e) => e.id),
    [id('b'), id('a')],
  );
});

test(`keeps the latest ${HISTORY_LIMIT} entries`, () => {
  for (let i = 0; i < HISTORY_LIMIT + 3; i++)
    recordHistory(
      {
        kind: 'claim',
        id: i.toString(16).padStart(32, '0'),
        text: `claim ${i}`,
        expiresAt: LATER,
      },
      NOW + i,
    );
  const entries = readHistory(NOW);
  assert.equal(entries.length, HISTORY_LIMIT);
  assert.equal(entries[0].preview, `claim ${HISTORY_LIMIT + 2}`);
});

test('expired entries are hidden and removed from storage', () => {
  recordHistory(
    {
      kind: 'claim',
      id: id('a'),
      text: 'expires soon',
      expiresAt: '2026-12-12T16:00:00Z',
    },
    NOW,
  );
  recordHistory(
    { kind: 'discussion', id: id('b'), text: 'lasts', expiresAt: LATER },
    NOW,
  );
  const afterExpiry = Date.parse('2026-12-12T17:00:00Z');
  assert.deepEqual(
    readHistory(afterExpiry).map((e) => e.id),
    [id('b')],
  );
  assert.ok(
    !localStorage.getItem(historyStorageKey()).includes('expires soon'),
  );
});

test('history is scoped to the signed-in account and API', () => {
  configureApiSession({ accountId: 'user-a' });
  recordHistory(
    { kind: 'claim', id: id('a'), text: 'mine', expiresAt: LATER },
    NOW,
  );
  configureApiSession({ accountId: 'user-b' });
  assert.deepEqual(readHistory(NOW), []);
  configureApiSession({
    accountId: 'user-a',
    apiBaseUrl: 'https://other.example',
  });
  assert.deepEqual(readHistory(NOW), []);
  configureApiSession({ apiBaseUrl: '' });
  assert.equal(readHistory(NOW).length, 1);
});

test('forget, clear and malformed storage', () => {
  recordHistory(
    { kind: 'claim', id: id('a'), text: 'a', expiresAt: LATER },
    NOW,
  );
  recordHistory(
    { kind: 'discussion', id: id('a'), text: 'b', expiresAt: LATER },
    NOW,
  );
  forgetHistory('claim', id('a'));
  assert.deepEqual(
    readHistory(NOW).map((e) => e.kind),
    ['discussion'],
  );
  clearHistory();
  assert.equal(localStorage.getItem(historyStorageKey()), null);

  // Invalid IDs and expiry are not recorded.
  recordHistory({ kind: 'claim', id: 'nope', text: 'x', expiresAt: LATER });
  recordHistory({ kind: 'claim', id: id('c'), text: 'x', expiresAt: 'soon' });
  assert.deepEqual(readHistory(NOW), []);

  localStorage.setItem(historyStorageKey(), '{not json');
  assert.deepEqual(readHistory(NOW), []);
  localStorage.setItem(
    historyStorageKey(),
    JSON.stringify([{ kind: 'claim', id: '../x', preview: 'x' }]),
  );
  assert.deepEqual(readHistory(NOW), []);
  assert.equal(localStorage.getItem(historyStorageKey()), null);
});

test('storage failures leave history empty instead of throwing', () => {
  Object.defineProperty(globalThis, 'localStorage', {
    get() {
      throw new Error('blocked');
    },
    configurable: true,
  });
  assert.deepEqual(readHistory(NOW), []);
  assert.doesNotThrow(() =>
    recordHistory({ kind: 'claim', id: id('a'), text: 'x', expiresAt: LATER }),
  );
});

test('reopening uses the existing restore address', () => {
  const entry = (kind) => ({
    kind,
    id: id('a'),
    preview: '',
    submittedAt: LATER,
    expiresAt: LATER,
  });
  const href = `https://app.example/app?preparation=${id('f')}#top`;
  assert.equal(
    historyLocation(entry('claim'), href),
    `https://app.example/app?preparation=${id('a')}`,
  );
  assert.equal(
    historyLocation(entry('discussion'), href),
    `https://app.example/app?discussion=${id('a')}`,
  );
});

test('previews and times are compact', () => {
  assert.equal(previewText('  a\n\n b  '), 'a b');
  const at = (minutesAgo) => new Date(NOW - minutesAgo * 60_000).toISOString();
  assert.equal(formatHistoryTime(at(0), NOW, 'en-US'), 'Just now');
  assert.equal(formatHistoryTime(at(12), NOW, 'en-US'), '12 min ago');
  assert.match(formatHistoryTime(at(90), NOW, 'en-US'), /^Today, /);
  assert.match(formatHistoryTime(at(26 * 60), NOW, 'en-US'), /^Yesterday, /);
  assert.match(formatHistoryTime(at(4 * 24 * 60), NOW, 'en-US'), /^Dec 8, /);
});

const RequestHistory = await loadComponent(
  new URL('../features/input/RequestHistory.tsx', import.meta.url),
);
const render = () =>
  renderToStaticMarkup(createElement(RequestHistory, { at: NOW }));

test('the History tab lists type, preview and time', () => {
  assert.match(render(), /No recent requests in this browser/);
  recordHistory(
    {
      kind: 'claim',
      id: id('a'),
      text: 'U.S. unemployment rose from February 2020 to April 2020.',
      expiresAt: LATER,
    },
    NOW - 5 * 60_000,
  );
  recordHistory(
    {
      kind: 'discussion',
      id: id('b'),
      text: 'Rates must fall now.',
      posts: 4,
      expiresAt: LATER,
    },
    NOW,
  );
  const html = render();
  assert.match(html, /Last 2 requests/);
  const rows = html.match(/class="history-item"/g);
  assert.equal(rows.length, 2);
  assert.ok(html.indexOf('Discussion') < html.indexOf('Claim'));
  assert.match(html, /Rates must fall now\./);
  assert.match(html, /4 posts · /);
  assert.match(html, /5 min ago/);
  assert.match(html, />Clear</);
});
