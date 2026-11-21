'use client';
import { useRef, useState, type SyntheticEvent } from 'react';
import { ArrowRight, Plus, RotateCcw } from 'lucide-react';
import { DISCUSSION_EXAMPLE } from './discussion-example';
import {
  isDiscussionRequest,
  type DiscussionCapabilities,
  type DiscussionRequest,
  type DiscussionSource,
} from '@/api/discussion-contracts';

export default function DiscussionLiveInput({
  capabilities,
  busy,
  initial,
  onSubmit,
}: {
  capabilities: DiscussionCapabilities | null;
  busy: boolean;
  initial: DiscussionRequest | null;
  onSubmit: (input: DiscussionRequest) => Promise<void>;
}) {
  const [post, setPost] = useState<DiscussionSource>(
    initial?.main_post ?? {
      id: 'post',
      author: 'Post author',
      text: '',
      reply_to: null,
    },
  );
  const [comments, setComments] = useState<DiscussionSource[]>(
    initial?.comments ?? [],
  );
  const [reference, setReference] = useState(initial?.reference_date ?? '');
  const [timeZone, setTimeZone] = useState(
    initial?.time_zone ?? new Intl.DateTimeFormat().resolvedOptions().timeZone,
  );
  const [error, setError] = useState('');
  const nextId = useRef(1);
  const errorRef = useRef<HTMLDivElement>(null);
  const maxSources = capabilities?.limits.max_sources ?? 5;
  const maxChars = capabilities?.limits.max_source_characters ?? 8000;
  const maxTotal = capabilities?.limits.max_total_characters ?? 16000;
  const total = [post, ...comments].reduce(
    (sum, s) => sum + Array.from(s.text).length,
    0,
  );
  function updateComment(id: string, patch: Partial<DiscussionSource>) {
    setComments((rows) =>
      rows.map((s) => (s.id === id ? { ...s, ...patch } : s)),
    );
    setError('');
  }
  function remove(id: string) {
    setComments((rows) =>
      rows
        .filter((s) => s.id !== id)
        .map((s) => (s.reply_to === id ? { ...s, reply_to: null } : s)),
    );
  }
  function loadExample() {
    const example = structuredClone(DISCUSSION_EXAMPLE);
    setPost(example.main_post);
    setComments(example.comments);
    setReference(example.reference_date ?? '');
    setTimeZone(example.time_zone);
    setError('');
  }
  async function submit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    const canonical = (s: DiscussionSource) => ({
      ...s,
      author: s.author.trim(),
      text: s.text.trim(),
    });
    const payload: DiscussionRequest = {
      schema_version: 'discussion-1.0',
      main_post: canonical(post),
      comments: comments.map(canonical),
      reference_date: reference || null,
      time_zone: timeZone,
    };
    if (
      !isDiscussionRequest(payload) ||
      total > maxTotal ||
      [post, ...comments].some((s) => Array.from(s.text).length > maxChars)
    ) {
      setError(
        'Enter text and an author for every source. Check source sizes, reply targets, the date and time zone.',
      );
      setTimeout(() => errorRef.current?.focus(), 0);
      return;
    }
    setError('');
    await onSubmit(payload);
  }
  return (
    <form className="discussion-input" onSubmit={(event) => void submit(event)}>
      <div className="row spread">
        <p className="small-label">
          Main post + up to {maxSources - 1} comments
        </p>
        <button
          type="button"
          className="text-button"
          disabled={busy}
          onClick={loadExample}
        >
          <RotateCcw size={14} /> Load example
        </button>
      </div>
      <p className="demo-note">
        Include who said what. Opinions and reactions stay in the review too.
        The example uses US FRED series and fills these fields; Analyze runs a
        new live check.
      </p>
      <fieldset disabled={busy || !capabilities?.enabled}>
        <section className="discussion-source-input">
          <h2>Main post</h2>
          <label className="field-label" htmlFor="discussion-post-author">
            Post author
          </label>
          <input
            id="discussion-post-author"
            value={post.author}
            maxLength={100}
            required
            onChange={(e) => setPost({ ...post, author: e.target.value })}
          />
          <label className="field-label" htmlFor="discussion-post-text">
            Main post text
          </label>
          <textarea
            id="discussion-post-text"
            value={post.text}
            required
            onChange={(e) => setPost({ ...post, text: e.target.value })}
            aria-describedby="discussion-source-limit"
          />
        </section>
        {comments.map((source, index) => (
          <section className="discussion-source-input" key={source.id}>
            <div className="row spread">
              <h2>Comment {index + 1}</h2>
              <button
                type="button"
                className="text-button"
                onClick={() => remove(source.id)}
              >
                Remove comment {index + 1}
              </button>
            </div>
            <label className="field-label" htmlFor={`author-${source.id}`}>
              Comment {index + 1} author
            </label>
            <input
              id={`author-${source.id}`}
              value={source.author}
              required
              maxLength={100}
              onChange={(e) =>
                updateComment(source.id, { author: e.target.value })
              }
            />
            <label className="field-label" htmlFor={`text-${source.id}`}>
              Comment {index + 1} text
            </label>
            <textarea
              id={`text-${source.id}`}
              value={source.text}
              required
              onChange={(e) =>
                updateComment(source.id, { text: e.target.value })
              }
            />
            <label className="field-label" htmlFor={`reply-${source.id}`}>
              Comment {index + 1} replies to
            </label>
            <select
              id={`reply-${source.id}`}
              value={source.reply_to ?? ''}
              onChange={(e) =>
                updateComment(source.id, { reply_to: e.target.value || null })
              }
            >
              <option value="">No explicit reply target</option>
              {[post, ...comments.slice(0, index)].map((s, i) => (
                <option value={s.id} key={s.id}>
                  {i === 0 ? 'Main post' : `Comment ${i}`} —{' '}
                  {s.author || 'Unnamed author'}
                </option>
              ))}
            </select>
          </section>
        ))}
        <button
          type="button"
          className="text-button discussion-add-comment"
          disabled={comments.length >= maxSources - 1}
          onClick={() => {
            let id = '';
            do {
              id = `comment_${nextId.current++}`;
            } while ([post, ...comments].some((s) => s.id === id));
            setComments([
              ...comments,
              { id, author: '', text: '', reply_to: post.id },
            ]);
          }}
        >
          <Plus size={15} /> Add comment
        </button>
        <details className="live-disclosure">
          <summary>Reference date and time zone</summary>
          <label className="field-label" htmlFor="discussion-reference-date">
            Original discussion date (optional)
          </label>
          <input
            id="discussion-reference-date"
            type="date"
            value={reference}
            onChange={(e) => setReference(e.target.value)}
          />
          <label className="field-label" htmlFor="discussion-time-zone">
            Named time zone
          </label>
          <input
            id="discussion-time-zone"
            value={timeZone}
            onChange={(e) => setTimeZone(e.target.value)}
            required
          />
          <p className="demo-note">
            Blank date uses submission time. This context is frozen for the job.
            Source observations use currently published data, including
            revisions; an undated comment is not automatically assigned another
            source’s dates.
          </p>
        </details>
        <details className="live-disclosure discussion-input-limits">
          <summary>Source labels and input limits</summary>
          <p id="discussion-source-limit" className="demo-note">
            Author labels are supplied by you, not verified identities. Up to{' '}
            {maxChars.toLocaleString()} characters and{' '}
            {capabilities?.limits.max_source_tokens ?? 240} extraction tokens
            per source; {capabilities?.limits.max_total_tokens ?? 600} tokens
            across the discussion. The server checks token limits; nothing is
            silently truncated. Leading and trailing whitespace is removed
            before submission.
          </p>
        </details>
        <div className="input-bottom">
          <span>
            {total.toLocaleString()} / {maxTotal.toLocaleString()} characters
          </span>
          <button
            type="submit"
            className="primary"
            disabled={busy || total > maxTotal || !post.text.trim()}
          >
            {busy ? 'Submitting discussion…' : 'Analyze live discussion'}
            <ArrowRight size={17} />
          </button>
        </div>
      </fieldset>
      {error && (
        <div ref={errorRef} tabIndex={-1} role="alert" className="notice error">
          {error}
        </div>
      )}
    </form>
  );
}
