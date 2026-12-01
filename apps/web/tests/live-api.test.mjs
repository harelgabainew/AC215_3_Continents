import assert from 'node:assert/strict';
import test from 'node:test';
import {
  ApiError,
  ApiTimeoutError,
  ANALYSIS_TIMEOUT_MS,
  READINESS_TIMEOUT_MS,
  checkReadiness,
  request,
  submitSingleClaim,
} from '../api/client.ts';
import {
  receipt,
  annualReceipt,
  observation,
  REFERENCE_CLAIM as LIVE_EXAMPLE,
} from './live-fixtures.mjs';
const json = (body, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
const signal = () => new AbortController().signal;

test('capacity failures distinguish daily allowance, open jobs and busy slots', async (t) => {
  const cases = [
    ['discussions', 'DISCUSSION_DAILY_LIMIT', /daily submission allowance/],
    ['preparations', 'DAILY_CAPACITY', /daily submission allowance/],
    ['discussions', 'USER_JOB_LIMIT', /already have an open discussion/],
    ['discussions', 'DISCUSSION_CAPACITY', /slots are occupied/],
    ['preparations', 'SESSION_LIMIT', /saved-session limit/],
    [
      'preparations',
      'BUDGET_EXHAUSTED',
      /analysis allowance has been exhausted/,
    ],
    ['discussions', 'UNKNOWN', /service is limiting requests/],
  ];
  for (const [path, code, message] of cases) {
    await t.test(code, async (t) => {
      const fetch = t.mock.method(
        globalThis,
        'fetch',
        async () =>
          new Response(
            JSON.stringify({
              error: { code, message: 'private provider detail' },
            }),
            {
              status: 429,
              headers: { 'Retry-After': '7200' },
            },
          ),
      );
      await assert.rejects(request(path, {}, signal(), 1000), (error) => {
        assert.match(error.message, message);
        assert.doesNotMatch(error.message, /private provider detail/);
        assert.equal(error.status, 429);
        assert.equal(error.retryAfterMs, 7_200_000);
        return true;
      });
      assert.equal(fetch.mock.callCount(), 1);
    });
  }
});

test('a malformed rate-limit body is not misreported as Discussion congestion', async (t) => {
  t.mock.method(
    globalThis,
    'fetch',
    async () => new Response('not json', { status: 429 }),
  );
  await assert.rejects(
    request('preparations', {}, signal(), 1000),
    /service is limiting requests/,
  );
});

test('historical reference date and time zone travel with the claim', async (t) => {
  t.mock.method(globalThis, 'fetch', async (_url, options) => {
    const body = JSON.parse(options.body);
    assert.equal(body.reference_date, '2024-07-15');
    assert.equal(body.time_zone, 'Asia/Jerusalem');
    return json(receipt());
  });
  await submitSingleClaim(LIVE_EXAMPLE, signal(), {
    reference_date: '2024-07-15',
    time_zone: 'Asia/Jerusalem',
  });
});

test('analysis and readiness deadlines abort requests with a distinct retryable error', async (t) => {
  for (const [invoke, timeout] of [
    [(signal) => submitSingleClaim(LIVE_EXAMPLE, signal), ANALYSIS_TIMEOUT_MS],
    [checkReadiness, READINESS_TIMEOUT_MS],
  ]) {
    await t.test(String(timeout), async (t) => {
      t.mock.timers.enable({ apis: ['setTimeout'] });
      let requestSignal;
      t.mock.method(globalThis, 'fetch', (_url, { signal }) => {
        requestSignal = signal;
        return new Promise((_resolve, reject) => {
          signal.addEventListener('abort', () => reject(signal.reason), {
            once: true,
          });
        });
      });
      const pending = invoke(signal());
      const rejected = assert.rejects(pending, ApiTimeoutError);
      t.mock.timers.tick(timeout);
      await rejected;
      assert.equal(requestSignal.aborted, true);
    });
  }
});

test('the deadline also covers a stalled response body', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  t.mock.method(globalThis, 'fetch', async (_url, { signal }) => ({
    ok: true,
    status: 200,
    json: () =>
      new Promise((_resolve, reject) => {
        signal.addEventListener('abort', () => reject(signal.reason), {
          once: true,
        });
      }),
  }));
  const pending = submitSingleClaim(LIVE_EXAMPLE, signal());
  const rejected = assert.rejects(pending, ApiTimeoutError);
  await Promise.resolve();
  t.mock.timers.tick(ANALYSIS_TIMEOUT_MS);
  await rejected;
});

test('completed requests release their deadline and cancelled requests never start', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  let requestSignal;
  const fetchMock = t.mock.method(
    globalThis,
    'fetch',
    async (_url, { signal }) => {
      requestSignal = signal;
      return json(receipt());
    },
  );
  await submitSingleClaim(LIVE_EXAMPLE, signal());
  t.mock.timers.tick(ANALYSIS_TIMEOUT_MS);
  assert.equal(requestSignal.aborted, false);
  const controller = new AbortController();
  controller.abort();
  await assert.rejects(submitSingleClaim(LIVE_EXAMPLE, controller.signal), {
    name: 'AbortError',
  });
  assert.equal(fetchMock.mock.callCount(), 1);
});

test('submits only one trimmed claim to the same-origin API and preserves the response', async (t) => {
  const expected = receipt({
    verdict: 'SUPPORTED',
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
    assert.equal(options.signal.aborted, false);
    assert.deepEqual(JSON.parse(options.body), {
      text: LIVE_EXAMPLE,
      input_type: 'single_claim',
      time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone,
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
