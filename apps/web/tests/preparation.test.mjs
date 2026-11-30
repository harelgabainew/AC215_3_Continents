import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { isPreparationResult } from '../api/preparation.ts';
import schema from '../api/generated/preparation-schema.ts';
import { loadComponent } from './render-component.mjs';

const component = await loadComponent(
  new URL('../features/input/PreparationReview.tsx', import.meta.url),
  'PreparationReview',
);
const fixture = async (state) =>
  JSON.parse(
    await readFile(
      new URL(
        `../../../packages/contracts/examples/preparation_result.${state}.json`,
        import.meta.url,
      ),
      'utf8',
    ),
  );

for (const state of [
  'ready',
  'needs_input',
  'partial_ready',
  'failed',
  'cancelled',
  'expired',
  'not_verifiable',
]) {
  test(`controlled preparation state: ${state}`, async () => {
    const value = await fixture(state);
    assert.equal(isPreparationResult(value), true);
    const html = renderToStaticMarkup(
      React.createElement(component, { result: value }),
    );
    assert.match(html, /not a factual verdict/);
    for (const question of value.questions)
      assert.ok(html.includes(question.text));
    if (state === 'ready') {
      assert.match(html, /0\.2 percentage point/);
      assert.match(html, /3\.9 percent/);
      assert.match(html, /2024-01/);
      assert.match(html, /change/);
      assert.match(html, /value/);
    }
  });
}

test('browser rejects malformed authority, provenance and executable meaning', async () => {
  const base = await fixture('ready');
  for (const change of [
    (v) => {
      v.predicates[0].source_id = 'other';
    },
    (v) => {
      v.predicates[0].evidence.start = 1;
    },
    (v) => {
      v.predicates[0].field_sources.periods = ['other'];
    },
    (v) => {
      v.predicates[0].claim.verification_check.quantity = '99';
    },
    (v) => {
      v.predicates[0].interpretation.quantity_quote = '20';
    },
    (v) => {
      v.predicates[0].review[0].selected_probability = NaN;
    },
    (v) => {
      v.request.time_zone = 'Invalid/Zone';
    },
    (v) => {
      v.schema_version = 'unknown';
    },
    (v) => {
      v.argument.statements[1].interpretation_key =
        v.argument.statements[0].interpretation_key;
    },
  ]) {
    const value = structuredClone(base);
    change(value);
    assert.equal(isPreparationResult(value), false);
  }
});

test('schema validator supports every exported constraint keyword', () => {
  const supported = new Set([
    '$defs',
    '$ref',
    'additionalProperties',
    'anyOf',
    'const',
    'default',
    'description',
    'enum',
    'exclusiveMinimum',
    'format',
    'items',
    'maxItems',
    'maxLength',
    'maximum',
    'minItems',
    'minLength',
    'minimum',
    'pattern',
    'properties',
    'propertyNames',
    'required',
    'title',
    'type',
  ]);
  function walk(value) {
    if (!value || typeof value !== 'object') return;
    if (Array.isArray(value)) return value.forEach(walk);
    for (const [key, child] of Object.entries(value)) {
      assert.ok(supported.has(key), `Unhandled schema constraint: ${key}`);
      if (key === 'format') assert.equal(child, 'date');
      else if (key === '$defs' || key === 'properties')
        Object.values(child).forEach(walk);
      else if (
        ['anyOf', 'items', 'additionalProperties', 'propertyNames'].includes(
          key,
        )
      )
        walk(child);
    }
  }
  walk(schema);
});

test('durable session guards bind receipts and reject stale polls', async () => {
  const { isPreparationSession, acceptPreparation } =
    await import('../api/preparation-client.ts');
  const p = await fixture('ready');
  const session = {
    schema_version: 'claim-preparation-session-1',
    id: p.id,
    revision: p.revision,
    status: 'ready',
    work: 'prepare',
    request: p.request,
    preparation: p,
    evidence: [],
    relationships: [],
    error: null,
    expires_at: '2026-12-02T00:00:00Z',
    usage: {},
  };
  assert.equal(isPreparationSession(session), true);
  assert.equal(isPreparationSession({ ...session, revision: 50 }), false);
  assert.equal(
    isPreparationSession({
      ...session,
      relationships: [{ link_id: 'foreign' }],
    }),
    false,
  );
  const newer = {
    ...session,
    revision: 2,
    status: 'completed',
    work: 'execute',
  };
  assert.equal(acceptPreparation(newer, session), newer);
  assert.equal(
    acceptPreparation(newer, { ...newer, status: 'running' }),
    newer,
  );
  const cancelled = { ...newer, status: 'cancelled' };
  assert.equal(acceptPreparation(cancelled, newer), cancelled);
  assert.equal(acceptPreparation(session, newer), newer);
});
