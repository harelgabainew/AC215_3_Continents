import test from 'node:test';
import assert from 'node:assert/strict';
import {
  main,
  selectCaseInput,
  uiRequest,
} from '../scripts/evaluate-discussion-live.mjs';

test('live browser evaluation cannot forward labels or prior answers from a case file', () => {
  const document = {
    cases: [
      {
        id: 'chosen',
        expected: 'ANSWER MUST NOT REACH THE MODEL',
        input: {
          main_post: {
            id: 'original-post',
            author: 'A',
            text: 'A claim.',
            expected: 'secret label',
          },
          comments: [
            {
              id: 'c1',
              author: 'A',
              text: 'A reply.',
              reply_to: 'original-post',
              verdict: 'secret verdict',
            },
          ],
          reference_date: '2026-11-19',
          time_zone: 'UTC',
          reference_output: 'secret output',
        },
      },
    ],
  };
  const input = selectCaseInput(document, 'chosen');
  const mapped = uiRequest(input);
  assert.equal(JSON.stringify({ input, mapped }).includes('secret'), false);
  assert.equal(JSON.stringify({ input, mapped }).includes('ANSWER'), false);
  assert.deepEqual(mapped.source_id_mapping, {
    'original-post': 'post',
    c1: 'comment_1',
  });
  assert.equal(mapped.request.comments[0].reply_to, 'post');
  assert.equal(
    mapped.request.main_post.author,
    mapped.request.comments[0].author,
  );
  assert.notEqual(mapped.request.main_post.id, mapped.request.comments[0].id);
});

test('live browser evaluation requires an explicit opt-in and rejects remote targets before browser launch', async () => {
  await assert.rejects(main(['--case', 'chosen']), /requires --allow-live/);
  await assert.rejects(
    main([
      '--allow-live',
      '--case',
      'chosen',
      '--base-url',
      'https://external.example',
    ]),
    /local evaluation origins only/,
  );
  await assert.rejects(
    main(['--allow-live', '--case', 'chosen', '--timeout-seconds', '1201']),
    /1–1200/,
  );
  await assert.rejects(
    main([
      '--allow-live',
      '--case',
      'chosen',
      '--load-example',
      '--inspect-job',
      'a'.repeat(32),
    ]),
    /cannot inspect an existing job/,
  );
});

test('live browser case selection rejects ambiguous identities and forward reply links', () => {
  assert.throws(
    () => selectCaseInput({ cases: [{ id: 'x' }, { id: 'x' }] }, 'x'),
    /unique case ID/,
  );
  assert.throws(
    () =>
      selectCaseInput(
        {
          cases: [
            {
              id: 'x',
              input: {
                main_post: { id: 'post', author: 'A', text: 'Post' },
                comments: [
                  { id: 'c1', author: 'B', text: 'Reply', reply_to: 'c2' },
                ],
                time_zone: 'UTC',
              },
            },
          ],
        },
        'x',
      ),
    /reply targets must precede/,
  );
});
