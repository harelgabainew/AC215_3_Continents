import assert from 'node:assert/strict';
import test from 'node:test';
import {
  ApiError,
  checkReadiness,
  LIVE_EXAMPLE,
  submitSingleClaim,
} from '../lib/live-api.ts';
import { receipt, annualReceipt, observation } from './live-fixtures.mjs';
const json = (body, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
const signal = () => new AbortController().signal;

test('submits only one trimmed claim to the same-origin API and preserves the response', async (t) => {
  const expected = receipt({
    verdict: 'SUPPORTED',
    verdict_model: {
      verdict: 'REFUTED',
      model_version: 'test-shadow-model',
      mode: 'shadow',
    },
    observations: [
      observation({ value: '3.9000' }),
      observation({
        observation_id: 'UNRATE:2024-06-01',
        date: '2024-06-01',
        value: null,
      }),
    ],
  });
  const abortSignal = signal();
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(url, '/api/v1/analyze');
    assert.equal(options.method, 'POST');
    assert.equal(options.headers['Content-Type'], 'application/json');
    assert.equal(options.signal, abortSignal);
    assert.deepEqual(JSON.parse(options.body), {
      text: LIVE_EXAMPLE,
      input_type: 'single_claim',
    });
    return json(expected);
  });
  assert.deepEqual(
    await submitSingleClaim(`  ${LIVE_EXAMPLE}\n`, abortSignal),
    expected,
  );
});

test('an unresolved claim is a successful receipt, not a request error or a demo verdict', async (t) => {
  const expected = receipt({
    eligibility: 'ambiguous',
    verdict: null,
    observations: [],
    calculation: null,
  });
  t.mock.method(globalThis, 'fetch', async () => json(expected));
  assert.deepEqual(await submitSingleClaim(LIVE_EXAMPLE, signal()), expected);
});

test('annual analyses retain all observations and decimal strings', async (t) => {
  const expected = annualReceipt();
  t.mock.method(globalThis, 'fetch', async () => json(expected));
  assert.deepEqual(
    await submitSingleClaim(expected.submitted_text, signal()),
    expected,
  );
});

test('empty and oversized claims never leave the browser', async (t) => {
  const fetchMock = t.mock.method(globalThis, 'fetch', async () => {
    throw new Error('Unexpected request');
  });
  for (const text of [' \n ', 'x'.repeat(8001)]) {
    await assert.rejects(
      submitSingleClaim(text, signal()),
      (error) => error instanceof ApiError && error.status === 422,
    );
  }
  assert.equal(fetchMock.mock.callCount(), 0);
});

test('HTTP errors remain request failures and never become fixture analyses', async (t) => {
  for (const status of [422, 501, 503, 502, 504, 500]) {
    await t.test(String(status), async (t) => {
      t.mock.method(globalThis, 'fetch', async () =>
        json({ detail: 'server detail' }, status),
      );
      await assert.rejects(
        submitSingleClaim(LIVE_EXAMPLE, signal()),
        (error) =>
          error instanceof ApiError &&
          error.status === status &&
          !error.message.includes('server detail'),
      );
    });
  }
});

test('a disconnected service produces a retryable request error', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => {
    throw new TypeError('Failed to fetch');
  });
  await assert.rejects(
    submitSingleClaim(LIVE_EXAMPLE, signal()),
    (error) =>
      error instanceof ApiError &&
      error.status === null &&
      error.message.includes('retry'),
  );
});

test('rejects HTML, incompatible contracts, and responses for a different claim', async (t) => {
  const invalid = [
    () => new Response('<html>Proxy unavailable</html>'),
    () => json({ ...receipt(), schema_version: '0.4.0' }),
    () => json({ ...receipt(), execution_mode: 'fixture' }),
    () => json({ ...receipt(), analysis_id: '' }),
    () => json({ ...receipt(), submitted_text: 'A different claim.' }),
    () => json({ ...receipt(), claim_results: [] }),
    () => json({ ...receipt(), claim_results: [null] }),
    () => json({ ...receipt(), claim_results: [{}, {}] }),
    () => json(receipt({ verdict: 'Opinion' })),
    () => json(receipt({ eligibility: ['in_scope'] })),
    () => json(receipt({ observations: [{ value: 3.9 }] })),
    () =>
      json(
        receipt({
          calculation: {
            ...receipt().claim_results[0].calculation,
            evidence_ids: ['missing-id'],
          },
        }),
      ),
    () => json({ ...receipt(), warnings: 'not an array' }),
  ];
  for (const [index, response] of invalid.entries()) {
    await t.test(String(index), async (t) => {
      t.mock.method(globalThis, 'fetch', async () => response());
      await assert.rejects(
        submitSingleClaim(LIVE_EXAMPLE, signal()),
        /unexpected analysis response/,
      );
    });
  }
});

test('cancellation interrupts a pending request instead of returning an error verdict', async (t) => {
  const controller = new AbortController();
  t.mock.method(
    globalThis,
    'fetch',
    (_url, options) =>
      new Promise((_resolve, reject) => {
        options.signal.addEventListener(
          'abort',
          () => reject(options.signal.reason),
          { once: true },
        );
      }),
  );
  const pending = submitSingleClaim(LIVE_EXAMPLE, controller.signal);
  controller.abort();
  await assert.rejects(pending, { name: 'AbortError' });
});

test('a response that arrives after cancellation cannot become a successful receipt', async (t) => {
  const controller = new AbortController();
  t.mock.method(globalThis, 'fetch', async () => ({
    ok: true,
    status: 200,
    async json() {
      controller.abort();
      return receipt();
    },
  }));
  await assert.rejects(submitSingleClaim(LIVE_EXAMPLE, controller.signal), {
    name: 'AbortError',
  });
});

test('readiness requires the service to confirm live mode', async (t) => {
  for (const body of [
    { ready: true, mode: 'live' },
    { ready: false, mode: 'live' },
    { ready: true, mode: 'fixture' },
  ]) {
    await t.test(JSON.stringify(body), async (t) => {
      t.mock.method(globalThis, 'fetch', async (url) => {
        assert.equal(url, '/api/v1/ready');
        return json(body);
      });
      if (body.ready && body.mode === 'live') await checkReadiness(signal());
      else await assert.rejects(checkReadiness(signal()), /not confirmed/);
    });
  }
});
