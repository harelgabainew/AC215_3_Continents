import assert from 'node:assert/strict';
import test from 'node:test';
import {
  clearLegacyDiscussion,
  restorableDiscussionId,
} from '../api/discussion-client.ts';
import { configureApiSession, resetApiSession } from '../api/session.ts';

test('legacy Discussion bookmarks respect explicit links, API scope and unavailable storage', () => {
  const oldWindow = globalThis.window;
  const oldStorage = globalThis.sessionStorage;
  const id = 'a'.repeat(32);
  const linked = 'b'.repeat(32);
  const values = new Map([['antagonist:discussion:/api/v1/discussions', id]]);
  globalThis.window = { location: { search: '' } };
  globalThis.sessionStorage = {
    getItem: (key) => values.get(key) ?? null,
    removeItem: (key) => values.delete(key),
  };
  try {
    assert.equal(restorableDiscussionId(), id);
    for (const search of [
      '?preparation=' + linked,
      '?preparation=bad',
      '?discussion=bad',
    ]) {
      window.location.search = search;
      assert.equal(restorableDiscussionId(), null);
    }
    window.location.search = '?discussion=' + linked;
    assert.equal(restorableDiscussionId(), linked);
    assert.equal(clearLegacyDiscussion(linked), false);
    window.location.search = '';
    configureApiSession({ apiBaseUrl: 'https://another-api.example' });
    assert.equal(restorableDiscussionId(), null);
    resetApiSession();
    assert.equal(clearLegacyDiscussion(id), true);
    assert.equal(restorableDiscussionId(), null);
    values.set('antagonist:discussion:/api/v1/discussions', 'malformed');
    assert.equal(restorableDiscussionId(), null);
    globalThis.sessionStorage.getItem = () => {
      throw new Error('blocked');
    };
    assert.equal(restorableDiscussionId(), null);
    assert.equal(clearLegacyDiscussion(id), false);
  } finally {
    resetApiSession();
    if (oldWindow === undefined) delete globalThis.window;
    else globalThis.window = oldWindow;
    if (oldStorage === undefined) delete globalThis.sessionStorage;
    else globalThis.sessionStorage = oldStorage;
  }
});
