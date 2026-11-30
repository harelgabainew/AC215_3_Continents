import test from 'node:test';
import assert from 'node:assert/strict';

import {
  countTokens,
  parseDiscussion,
  rawProblem,
  reviewedRequest,
  splitSource,
  mergeNext,
  tokenProblem,
} from '../features/input/discussion-import.ts';
import { isDiscussionRequest } from '../api/discussion-contracts.ts';

test('named multiline paste preserves repeated authors, quotations, Unicode and original offsets', () => {
  const raw =
    '  Alice: Prices rose.\r\nSecond paragraph.\r\n\r\n> Bob: quoted, not a participant 😊\r\n\r\nBob: I disagree.\r\n\r\nAlice: Why?  ';
  const rows = parseDiscussion(raw);
  assert.deepEqual(
    rows.map((row) => row.author),
    ['Alice', 'Bob', 'Alice'],
  );
  assert.equal(
    rows[0].text,
    'Prices rose.\r\nSecond paragraph.\r\n\r\n> Bob: quoted, not a participant 😊',
  );
  assert.equal(rows[2].text, 'Why?');
  assert.equal(new Set(rows.map((row) => row.id)).size, 3);
  assert.equal(
    rows
      .flatMap((row) =>
        row.origins.map(({ start, end }) => raw.slice(start, end)),
      )
      .join(''),
    raw,
  );
  assert.ok(rows.every((row) => row.reply_to === null && row.included));
});

test('blank paragraphs and line mode do not silently delete unlabeled text or URLs', () => {
  const raw = 'Prices rose.\nhttps://example.com/data\n\nI disagree.\nWhy?';
  const rows = parseDiscussion(raw);
  assert.equal(rows.length, 2);
  assert.equal(rows[0].text, 'Prices rose.\nhttps://example.com/data');
  assert.equal(rows[1].author, 'Unnamed contributor 2');
  assert.equal(parseDiscussion(raw, 'lines').length, 4);
  assert.equal(
    parseDiscussion('12:30 prices rose.')[0].text,
    '12:30 prices rose.',
  );
});

test('markdown author labels work, fenced text stays with its speaker and preamble is retained', () => {
  const rows = parseDiscussion(
    'Original post.\n\n**Alex:** First point.\n```text\nSam: quoted code\n\nStill code\n```\nSam: Reply.',
  );
  assert.deepEqual(
    rows.map((row) => row.author),
    ['Unnamed contributor 1', 'Alex', 'Sam'],
  );
  assert.match(rows[1].text, /Sam: quoted code/);
  assert.match(rows[1].text, /Still code/);
});

test('large imports remain complete; reviewed selection and original main post determine the payload', () => {
  const rows = parseDiscussion(
    Array.from({ length: 7 }, (_, i) => `Person ${i}: Text ${i}.`).join('\n\n'),
  );
  assert.equal(rows.length, 7);
  assert.ok(rows.every((row) => row.included));
  const all = reviewedRequest(rows, 'post', '', 'UTC');
  assert.equal(isDiscussionRequest(all), false);
  rows[1].included = false;
  rows[5].included = false;
  const request = reviewedRequest(rows, 'comment_3', '2026-11-30', 'UTC');
  assert.equal(request.main_post.text, 'Text 3.');
  assert.deepEqual(
    request.comments.map((source) => source.text),
    ['Text 0.', 'Text 2.', 'Text 4.', 'Text 6.'],
  );
  assert.equal(isDiscussionRequest(request), true);
  assert.equal(rows.length, 7);
  assert.ok(
    request.comments.every(
      (source) => !('origins' in source) && !('included' in source),
    ),
  );
});

test('excluding a referenced reply or changing the main post cannot silently repair attribution', () => {
  const rows = parseDiscussion('Alex: Post.\nBob: Reply.\nCam: Nested reply.');
  rows[2].reply_to = rows[1].id;
  assert.equal(
    isDiscussionRequest(reviewedRequest(rows, 'post', '', 'UTC')),
    true,
  );
  rows[1].included = false;
  assert.equal(
    isDiscussionRequest(reviewedRequest(rows, 'post', '', 'UTC')),
    false,
  );
  assert.equal(rows[2].reply_to, rows[1].id);
  assert.throws(
    () => reviewedRequest(rows, 'comment_1', '', 'UTC'),
    /main post/,
  );
});

test('split and merge preserve text and raw provenance without inventing the second author', () => {
  const rows = parseDiscussion('Alex: First 😊. Second.');
  const split = splitSource(rows, 'post', 9, 'split_1');
  assert.equal(split.length, 2);
  assert.equal(split[0].text, 'First 😊.');
  assert.equal(split[1].text, 'Second.');
  assert.equal(split[1].author, 'Unnamed contributor');
  assert.deepEqual(split[1].origins, rows[0].origins);
  assert.equal(splitSource(rows, 'post', 0, 'split_1'), rows);
  const merged = mergeNext(split, 'post');
  assert.equal(merged[0].text, 'First 😊.\n\nSecond.');
  assert.equal(merged[0].author, 'Unnamed contributor');
  split[1].included = false;
  assert.throws(() => mergeNext(split, 'post'), /inclusion/);
});

test('merging a source that other comments reply to requires explicit correction', () => {
  const rows = parseDiscussion('A: First.\nB: Second.\nC: Third.');
  rows[2].reply_to = rows[1].id;
  assert.throws(() => mergeNext(rows, 'post'), /Change replies/);
});

test('raw bounds reject without truncation and selected classifier bounds are checked independently', () => {
  const raw = '😀'.repeat(16385);
  assert.match(rawProblem(raw), /64 KB/);
  assert.throws(() => parseDiscussion(raw), /still here/);
  assert.equal(raw.length, 32770);
  assert.throws(
    () => parseDiscussion('A\n'.repeat(101), 'lines'),
    /100 contributions/,
  );
  assert.match(rawProblem('a '.repeat(10001)), /10,000/);
  const rows = parseDiscussion('A: ' + 'word '.repeat(240));
  assert.equal(tokenProblem(rows), null);
  rows[0].text += ' more';
  assert.match(tokenProblem(rows), /240/);
  const total = parseDiscussion(
    ['A', 'B', 'C', 'D']
      .map((name) => `${name}: ${'word '.repeat(200)}`)
      .join('\n'),
  );
  assert.match(tokenProblem(total), /600/);
});

test('token counting matches production lexical semantics including Unicode and punctuation', () => {
  assert.equal(
    countTokens("US inflation is 3.8% year-over-year; don't guess."),
    10,
  );
  assert.equal(countTokens('é e\u0301 中文 😊'), 5);
  assert.equal(countTokens('a\u001cb\u0085c\ufeffd'), 5);
});
