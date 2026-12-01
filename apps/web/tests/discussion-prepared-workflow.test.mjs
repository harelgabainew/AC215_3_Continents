import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  isDiscussionJob,
  acceptDiscussionRevision,
} from '../api/discussion-contracts.ts';
import { loadComponent } from './render-component.mjs';

const fixture = async (name) =>
  JSON.parse(
    await readFile(
      new URL(
        `../../../packages/contracts/examples/discussion_job.${name}.json`,
        import.meta.url,
      ),
      'utf8',
    ),
  );
const Component = await loadComponent(
  new URL('../features/discussion/DiscussionPreparation.tsx', import.meta.url),
  'default',
);

test('real durable workflow snapshots satisfy the browser contract', async () => {
  for (const name of ['waiting', 'partial', 'clarified', 'reused', 'focus'])
    assert.equal(isDiscussionJob(await fixture(name)), true, name);
  const old = await fixture('partial'),
    current = await fixture('reused');
  assert.equal(acceptDiscussionRevision(current, old), current);
  assert.equal(acceptDiscussionRevision(old, current), current);
  const bad = structuredClone(current);
  bad.result.sources[0].preparation.request.source.id = 'foreign';
  assert.equal(isDiscussionJob(bad), false);
  const stale = structuredClone(current);
  stale.result.sources[0].preparation.id += '-stale';
  assert.equal(isDiscussionJob(stale), false);
  const fakeAuthor = await fixture('focus');
  fakeAuthor.result.target.author = 'Invented author';
  assert.equal(isDiscussionJob(fakeAuthor), false);
});

test('clarification names the original author and offers unknown and partial review', async () => {
  const job = await fixture('waiting');
  const html = renderToStaticMarkup(
    React.createElement(Component, {
      job,
      busy: false,
      onAction: async () => {},
      onCancel: async () => {},
    }),
  );
  assert.match(html, /Review available evidence/);
  assert.match(html, /I don’t know/);
  assert.match(html, />B<\/h3>/);
  assert.match(html, /February 2024/);
});
