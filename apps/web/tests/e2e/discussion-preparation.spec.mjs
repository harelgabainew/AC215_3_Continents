import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const fixture = async (name) =>
  JSON.parse(
    await readFile(
      new URL(
        `../../../../packages/contracts/examples/discussion_job.${name}.json`,
        import.meta.url,
      ),
      'utf8',
    ),
  );

test('discussion clarification, partial facts, refresh and selective reuse', async ({
  page,
}) => {
  let current = await fixture('waiting');
  const initial = structuredClone(current);
  const limits = {
    max_sources: 5,
    max_source_characters: 8000,
    max_total_characters: 16000,
    max_source_tokens: 240,
    max_total_tokens: 600,
  };
  await page.route('**/api/v1/discussions**', async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith('/capabilities'))
      return route.fulfill({
        json: {
          schema_version: 'discussion-1.0',
          enabled: true,
          synthesis_enabled: false,
          preparation_enabled: true,
          limits,
          reason: null,
        },
      });
    if (path.endsWith('/preparation')) {
      const action = route.request().postDataJSON();
      if (action.kind === 'execute')
        current = await fixture(
          current.evidence_revision === 0 ? 'partial' : 'reused',
        );
      else if (action.kind === 'focus') {
        expect(action.focus.text).toBe('Household wellbeing');
        expect(action.focus.source_id).toBe(null);
        current = await fixture('focus');
      } else if (action.kind === 'answer') {
        expect(action.source_id).toBe('unclear');
        expect(action.answer.preparation_id).toContain(':unclear');
        current = await fixture('clarified');
      }
    }
    return route.fulfill({ json: current });
  });
  await page.addInitScript(
    (jid) =>
      sessionStorage.setItem('antagonist:discussion:/api/v1/discussions', jid),
    initial.job_id,
  );
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/preparations/capabilities', (route) =>
    route.fulfill({ json: { enabled: false } }),
  );
  await page.goto('/');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  await expect(
    page.getByRole('heading', {
      name: 'A little context before we check the facts',
    }),
  ).toBeVisible();
  // Reviewing a tab must navigate without starting a paid verification action.
  await page
    .getByRole('button', { name: 'Claims & evidence', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await page.getByRole('button', { name: 'Your input', exact: true }).click();
  await expect(
    page.getByRole('heading', {
      name: 'A little context before we check the facts',
    }),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'Review available evidence', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await page
    .getByRole('button', { name: 'Clarify unresolved comments' })
    .click();
  await page.getByRole('textbox').fill('January to February 2024');
  await page.getByRole('button', { name: 'Use this context' }).click();
  await page
    .getByRole('button', { name: 'Review available evidence', exact: true })
    .click();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await expect(
    page.getByRole('button', { name: 'Compare the cases', exact: true }),
  ).toHaveCount(0);
  await expect(page.locator('body')).not.toContainText(
    'unexpected discussion response',
  );
  await expect(page.locator('.source-card-label')).not.toContainText([
    'Main post',
  ]);
  await expect(
    page.getByRole('button', { name: 'Perspectives', exact: true }),
  ).toHaveCount(0);
  await page.screenshot({
    path: `test-results/phase4-${test.info().project.name}-facts.png`,
    fullPage: true,
  });
  await page.getByText('Change comparison topic', { exact: true }).click();
  await page
    .getByLabel('Compare against', { exact: true })
    .selectOption('topic');
  await page
    .getByLabel('Comparison topic', { exact: true })
    .fill('Household wellbeing');
  await page.getByRole('button', { name: 'Update comparison' }).click();
  await expect(
    page.getByRole('heading', { name: 'Understanding each contribution' }),
  ).toBeVisible();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toHaveCount(0);
});

test('system failures with no questions open the approved evidence cards', async ({
  page,
}) => {
  const current = await fixture('waiting');
  for (const source of current.result.sources) {
    const p = source.preparation;
    if (!p) continue;
    p.questions = [];
    for (const c of p.predicates ?? []) {
      if (c.status !== 'ready') {
        c.status = 'blocked';
        c.issues = [
          {
            kind: 'interpretation_failure',
            code: 'review_operation',
            field: 'operation',
            message:
              'The proposed operation could not be confirmed against the source.',
          },
        ];
      }
    }
    p.status = p.predicates.some((c) => c.status === 'ready')
      ? p.predicates.every((c) => c.status === 'ready')
        ? 'ready'
        : 'partial_ready'
      : 'failed';
  }
  let writes = 0;
  await page.route('**/api/v1/ready', (r) =>
    r.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/preparations/capabilities', (r) =>
    r.fulfill({ json: { enabled: false } }),
  );
  await page.route('**/api/v1/discussions**', (r) => {
    if (r.request().method() !== 'GET') writes++;
    return r.fulfill({
      json: r.request().url().endsWith('/capabilities')
        ? {
            enabled: true,
            schema_version: 'discussion-1.0',
            synthesis_enabled: false,
            preparation_enabled: true,
            reason: null,
            limits: {
              max_sources: 5,
              max_source_characters: 8000,
              max_total_characters: 16000,
              max_source_tokens: 240,
              max_total_tokens: 600,
            },
          }
        : current,
    });
  });
  await page.addInitScript(
    (id) =>
      sessionStorage.setItem('antagonist:discussion:/api/v1/discussions', id),
    current.job_id,
  );
  await page.goto('/');
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  await expect(
    page.locator('.discussion-contribution.source-card'),
  ).toHaveCount(current.result.sources.length);
  await expect(
    page
      .locator('.preparation-summary')
      .getByText('Check unavailable', { exact: true })
      .first(),
  ).toBeVisible();
  await expect(
    page.getByRole('heading', {
      name: 'A little context before we check the facts',
    }),
  ).toHaveCount(0);
  await expect(
    page.getByRole('button', {
      name: 'Review available evidence',
      exact: true,
    }),
  ).toBeEnabled();
  await page.reload();
  await expect(
    page.getByRole('heading', { name: 'What does the evidence say?' }),
  ).toBeVisible();
  expect(writes).toBe(0);
  await page.screenshot({
    path: `test-results/preparation-failure-${test.info().project.name}.png`,
    fullPage: true,
  });
});

test('no supplied main post offers a generated topic without inventing a participant', async ({
  page,
}) => {
  const current = await fixture('waiting');
  current.request.suggest_focus = true;
  current.request.facts_only = false;
  current.suggested_focus = {
    text: 'How did unemployment change?',
    source_id: null,
    kind: 'unclear',
  };
  current.stages.unshift({
    id: 'focus',
    status: 'completed',
    attempts: 1,
    error_code: null,
  });
  current.stages.push(
    ...['support', 'oppose', 'arbiter'].map((id) => ({
      id,
      status: 'pending',
      attempts: 0,
      error_code: null,
    })),
  );
  current.result = null;
  await page.route('**/api/v1/discussions**', (route) => {
    if (new URL(route.request().url()).pathname.endsWith('/capabilities'))
      return route.fulfill({
        json: {
          schema_version: 'discussion-1.0',
          enabled: true,
          synthesis_enabled: false,
          preparation_enabled: true,
          reason: null,
          limits: {
            max_sources: 5,
            max_source_characters: 8000,
            max_total_characters: 16000,
            max_source_tokens: 240,
            max_total_tokens: 600,
          },
        },
      });
    return route.fulfill({ json: current });
  });
  await page.addInitScript(
    (jid) =>
      sessionStorage.setItem('antagonist:discussion:/api/v1/discussions', jid),
    current.job_id,
  );
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({ json: { ready: true, mode: 'live' } }),
  );
  await page.route('**/api/v1/preparations/capabilities', (route) =>
    route.fulfill({ json: { enabled: false } }),
  );
  await page.goto('/');
  await page.getByRole('tab', { name: 'Discussion', exact: true }).click();
  await expect(
    page.getByRole('heading', { name: 'Review the discussion topic' }),
  ).toBeVisible();
  await expect(page.getByRole('textbox')).toHaveValue(
    'How did unemployment change?',
  );
  await expect(
    page.getByRole('button', { name: 'Use this topic' }),
  ).toBeEnabled();
  await expect(
    page.getByText('This topic is inferred from all selected comments.', {
      exact: false,
    }),
  ).toBeVisible();
});
