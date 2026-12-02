import test from 'node:test';
import assert from 'node:assert/strict';

import {
  chatSegments,
  countTokens,
  parseDiscussion,
  rawProblem,
  reviewedRequest,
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

test('chat segments mark each contribution and its name exactly as typed', () => {
  const raw =
    'The original post, unlabeled.\n\nAlex: I agree.\nStill Alex.\n\n**Sam**:  I see it differently.';
  const segments = chatSegments(raw);
  assert.deepEqual(
    segments?.map((s) => [s.author, raw.slice(s.start, s.end)]),
    [
      ['', 'The original post, unlabeled.'],
      ['Alex', 'Alex: I agree.\nStill Alex.'],
      ['Sam', '**Sam**:  I see it differently.'],
    ],
  );
  assert.deepEqual(
    segments?.map((s) => raw.slice(s.start, s.labelEnd)),
    ['', 'Alex:', '**Sam**:'],
  );
  // Every non-empty text is drawn as a chat, split as it will be submitted:
  // unlabeled blank-line paragraphs are separate, nameless contributions.
  assert.equal(chatSegments('Alex: Only one so far.')?.length, 1);
  assert.deepEqual(
    chatSegments('Prices rose.\n\nI disagree.')?.map((s) => s.author),
    ['', ''],
  );
  assert.equal(chatSegments('Just one paragraph.')?.[0].labelEnd, 0);
  assert.equal(chatSegments(''), null);
  assert.equal(chatSegments('   '), null);
});
