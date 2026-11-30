import assert from 'node:assert/strict';
import test from 'node:test';
import { discussionCitationLabel } from '../features/discussion/citation-labels.ts';
import { completedDiscussion } from './discussion-fixtures.mjs';

test('citation labels retain ownership with repeated author names and opaque registry IDs', () => {
  const { sources, citations } = completedDiscussion().result;
  sources[0].source.author = 'Alex';
  sources[1].source.author = 'Alex';
  assert.equal(
    discussionCitationLabel(citations[0], sources),
    'Alex · Main post · Original statement',
  );
  assert.equal(
    discussionCitationLabel(citations[1], sources),
    'Alex · Comment 1 · Original statement',
  );
  const claim = {
    ...citations.find((c) => c.kind === 'claim'),
    id: 'opaque-reference',
  };
  assert.equal(
    discussionCitationLabel(claim, sources),
    'Alex · Main post · Check 1',
  );
  const link = citations.find((c) => c.kind === 'relationship');
  assert.equal(
    discussionCitationLabel(link, sources),
    'Alex · Main post · Relationship 1',
  );
});

test('a label never invents a check number when the graph is unavailable', () => {
  const { sources, citations } = completedDiscussion().result;
  sources[0].analysis = null;
  const claim = citations.find((c) => c.kind === 'claim');
  assert.equal(
    discussionCitationLabel(claim, sources),
    'Post author · Main post · Check',
  );
});
