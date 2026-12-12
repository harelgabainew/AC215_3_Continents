import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const fixture = async (name) => {
  const prepared = JSON.parse(
    await readFile(
      new URL(
        `../../../../packages/contracts/examples/preparation_result.${name}.json`,
        import.meta.url,
      ),
      'utf8',
    ),
  );
  // Browser fixtures use the same opaque 32-character ID as the API.
  return { ...prepared, id: '0123456789abcdef0123456789abcdef' };
};

test('clarification stays on input, partial evidence and refreshed answers retain original wording', async ({
  page,
}) => {
  const partial = await fixture('partial_ready');
  const ready = await fixture('ready');
  let current = null;
  let answers = 0;
  const wrap = (prepared, status = prepared.status) => ({
    schema_version: 'claim-preparation-session-1',
    id: prepared.id,
    revision: prepared.revision,
    status,
    work: 'prepare',
    request: prepared.request,
    preparation: prepared,
    evidence: [],
    relationships: [],
    error: null,
    expires_at: '2026-12-02T00:00:00Z',
    usage: {},
  });
  await page.route('**/api/v1/preparations**', async (route) => {
    const path = new URL(route.request().url()).pathname;
    const body =
      route.request().method() === 'POST'
        ? route.request().postDataJSON()
        : null;
    if (path.endsWith('/capabilities'))
      return route.fulfill({
        json: {
          enabled: true,
          schema_version: 'preparation-1.0',
          partial_review: true,
        },
      });
    if (path.endsWith('/preparations')) {
      current = wrap({ ...partial, request: body });
    } else if (path.endsWith('/execute')) {
      if (current.status === 'partial_ready')
        expect(body.allow_partial).toBe(true);
      current.work = 'execute';
      current.status =
        current.preparation.status === 'ready'
          ? 'completed'
          : 'partial_evidence';
      current.evidence = current.preparation.predicates
        .filter((p) => p.status === 'ready')
        .map((p) => ({
          predicate_id: p.id,
          receipt_id: `receipt-${p.id}`,
          reused: current.revision > 0 && p.id === 'C2',
          result: {
            claim: p.claim,
            eligibility: 'in_scope',
            verdict: 'INSUFFICIENT_EVIDENCE',
            observations: [],
            calculation: null,
            explanation:
              'Controlled browser fixture: no observations supplied.',
            reasons: [],
            selected_series: null,
          },
        }));
    } else if (path.endsWith('/answers')) {
      answers++;
      expect(body.expected_revision).toBe(0);
      expect(body.text).toBe('January to February 2024');
      current = wrap({
        ...ready,
        id: partial.id,
        revision: 1,
        request: current.request,
      });
    }
    return route.fulfill({ json: current });
  });
  await page.goto('/app');
  await page.locator('#live-claim').fill(partial.request.source.text);
  await page
    .getByRole('button', { name: 'Analyze claim', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'One detail before we check' }),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'Review available evidence', exact: true })
    .click();
  await page.getByRole('button', { name: 'Evidence coverage' }).click();
  await expect(page.getByRole('region', { name: 'At a glance' })).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(
    page
      .locator('.argument-claims')
      .getByRole('button', { name: 'Needs clarification', exact: true }),
  ).toBeVisible();
  await page.getByRole('button', { name: 'Clarify unresolved claims' }).click();
  await expect(page).toHaveURL(`/app?preparation=${partial.id}`);
  await page.reload();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await page.getByRole('button', { name: 'Clarify unresolved claims' }).click();
  await page.locator('#claim-answer').fill('January to February 2024');
  await page.getByRole('button', { name: 'Continue with this answer' }).click();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'Check the evidence', exact: true })
    .click();
  await expect(page.getByText(/Earlier evidence retained/)).toBeVisible();
  expect(answers).toBe(1);
  await page.screenshot({
    path: `test-results/preparation-${test.info().project.name}.png`,
    fullPage: true,
  });
});

for (const status of ['failed', 'not_verifiable', 'cancelled', 'expired']) {
  test(`zero-evidence ${status} remains reviewable without provider calls`, async ({
    page,
  }) => {
    const p = await fixture(status);
    const session = {
      schema_version: 'claim-preparation-session-1',
      id: p.id,
      revision: p.revision,
      status,
      work: 'prepare',
      request: p.request,
      preparation: p,
      evidence: [],
      relationships: [],
      error: null,
      expires_at: '2026-12-02T00:00:00Z',
      usage: {},
    };
    let writes = 0;
    await page.route('**/api/v1/ready', (r) =>
      r.fulfill({ json: { ready: true, mode: 'live' } }),
    );
    await page.route('**/api/v1/preparations**', (r) => {
      if (r.request().method() !== 'GET') writes++;
      return r.fulfill({
        json: r.request().url().endsWith('/capabilities')
          ? { enabled: true }
          : session,
      });
    });
    await page.goto(`/app?preparation=${p.id}`);
    await expect(
      page.getByRole('heading', { name: 'What does the evidence say?' }),
    ).toBeVisible();
    await expect(page.locator('.argument-parent')).toContainText(
      p.request.source.text,
    );
    await expect(
      page.getByRole('button', { name: 'Results', exact: true }),
    ).toBeEnabled();
    await page.reload();
    await expect(
      page.getByRole('heading', { name: 'What does the evidence say?' }),
    ).toBeVisible();
    expect(writes).toBe(0);
  });
}
