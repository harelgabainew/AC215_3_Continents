import assert from 'node:assert/strict';
import test from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  CHECKPOINT_CAPTIONS,
  captionDeck,
} from '../features/workspace/checkpoint/captions.ts';
import { loadComponent } from './render-component.mjs';

const LivePending = await loadComponent(
  new URL('../features/workspace/LivePending.tsx', import.meta.url),
);
const CLAIM = 'U.S. unemployment rose from February 2020 to April 2020.';
const render = (request, props = {}) =>
  renderToStaticMarkup(
    createElement(LivePending, {
      request,
      headingRef: { current: null },
      onCancel: () => {},
      onRetry: () => {},
      ...props,
    }),
  );
const visibleText = (html) => html.replace(/<[^>]+>/g, ' ');

/** Small deterministic generator so shuffles are repeatable. */
function seeded(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 2 ** 32;
    return state / 2 ** 32;
  };
}

test('caption deck shows each caption once per round and never twice in a row', () => {
  for (const seed of [1, 7, 42, 2026]) {
    const count = CHECKPOINT_CAPTIONS.length;
    const next = captionDeck(count, 0, seeded(seed));
    const shown = [0, ...Array.from({ length: count * 12 }, next)];
    for (let i = 1; i < shown.length; i++)
      assert.notEqual(shown[i], shown[i - 1], `seed ${seed} at ${i}`);
    for (let round = 0; round < 12; round++) {
      const block = shown.slice(1 + round * count, 1 + (round + 1) * count);
      assert.deepEqual(
        [...block].sort((a, b) => a - b),
        [...Array(count).keys()],
      );
    }
  }
});

test('captions are the approved lines, without emojis', () => {
  assert.equal(CHECKPOINT_CAPTIONS.length, 7);
  assert.equal(
    CHECKPOINT_CAPTIONS[0],
    'Please remove any hidden assumptions from your pockets.',
  );
  for (const line of CHECKPOINT_CAPTIONS)
    assert.doesNotMatch(line, /\p{Extended_Pictographic}/u);
});

test('claim screening shows the submitted claim with an honest status', () => {
  const html = render({ kind: 'loading', text: CLAIM });
  const text = visibleText(html);
  assert.ok(html.includes('class="panel checkpoint"'));
  assert.ok(text.includes(CLAIM));
  assert.match(
    html,
    /<output class="checkpoint-status">.*Analyzing your claim<\/output>/,
  );
  assert.ok(text.includes(CHECKPOINT_CAPTIONS[0]));
  // The scene is decoration: both SVG layers are hidden from assistive technology.
  const layers = html.match(/<svg class="checkpoint-layer"[^>]*>/g) ?? [];
  assert.equal(layers.length, 2);
  for (const layer of layers) assert.match(layer, /aria-hidden="true"/);
  // No invented progress, counts or stamps on the claim.
  assert.match(html, /<progress class="sr-only" aria-label="Analyzing claim">/);
  assert.doesNotMatch(html, /<progress[^>]*value=/);
  assert.doesNotMatch(text, /\d\s*%|Supported|Refuted|Approved|Suspicious/i);
  assert.ok(html.includes('Cancel calculations'));
  assert.ok(!html.includes('Try again'));
});

test('a server-reported state replaces the default status', () => {
  const html = render(
    { kind: 'loading', text: CLAIM },
    { status: 'Waiting to start' },
  );
  assert.match(html, /checkpoint-status">.*Waiting to start<\/output>/);
  assert.ok(!html.includes('Analyzing your claim'));
});

test('a failed request shows the claim and retry without the scene', () => {
  const html = render({
    kind: 'failed',
    text: CLAIM,
    message: 'The service is unavailable.',
  });
  assert.ok(!html.includes('checkpoint'));
  assert.ok(html.includes(`<blockquote>${CLAIM}</blockquote>`));
  assert.ok(html.includes('The service is unavailable.'));
  assert.ok(html.includes('Try again'));
  assert.ok(html.includes('Back to your input'));
});
