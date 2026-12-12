import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';
import { isLiveAnalysis } from '../api/contracts.ts';
import { parseRuntimeConfig } from '../api/runtime-config.ts';
import { configureApiSession, resetApiSession } from '../api/session.ts';
import { receipt } from './live-fixtures.mjs';

test.afterEach(resetApiSession);

test('fixture reports require an explicit offline session; live mode rejects them', () => {
  const value = { ...receipt(), execution_mode: 'fixture' };
  assert.equal(isLiveAnalysis(value), false);
  configureApiSession({ offline: true });
  assert.equal(isLiveAnalysis(value), true);
  resetApiSession();
  assert.equal(isLiveAnalysis(value), false);
});

test('offline config cannot combine cloud sign-in or a remote API', () => {
  assert.equal(parseRuntimeConfig({ offline: true }).offline, true);
  for (const value of [
    { offline: 'true' },
    { offline: true, apiBaseUrl: 'https://api.example.com' },
    { offline: true, firebase: {} },
  ])
    assert.throws(() => parseRuntimeConfig(value));
});

test('saved analyses accept absent optional model context and nullable reranking', () => {
  const value = {
    ...receipt(),
    model_version: null,
    snapshot_id: null,
  };
  for (const result of value.claim_results) {
    for (const candidate of result.candidates ?? []) candidate.reranking = null;
  }
  assert.equal(isLiveAnalysis(JSON.parse(JSON.stringify(value))), true);
});

test('bundled Claim response matches the frontend guard after offline labelling', () => {
  const value = JSON.parse(
    readFileSync(
      new URL('../../../demo/offline/fixtures/claim.json', import.meta.url),
      'utf8',
    ),
  );
  value.execution_mode = 'fixture';
  configureApiSession({ offline: true });
  assert.equal(isLiveAnalysis(value), true);
});
