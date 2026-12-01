'use client';
import { useRef, useState, type SyntheticEvent } from 'react';
import { ArrowRight, CornerDownRight, Plus, RotateCcw, X } from 'lucide-react';
import { DISCUSSION_EXAMPLE } from './discussion-example';
import AuthorAvatar from './AuthorAvatar';
import { tokenProblem } from './discussion-import';
import {
  isDiscussionRequest,
  type DiscussionCapabilities,
  type DiscussionRequest,
  type DiscussionSource,
} from '@/api/discussion-contracts';

export default function DiscussionStructuredInput({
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
    setPost(example.main_post!);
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
    const tooLong = tokenProblem(
      [payload.main_post!, ...payload.comments],
      capabilities
        ? {
            sourceTokens: capabilities.limits.max_source_tokens,
            totalTokens: capabilities.limits.max_total_tokens,
          }
        : undefined,
    );
    if (tooLong) {
      setError(tooLong);
      setTimeout(() => errorRef.current?.focus(), 0);
      return;
    }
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
    await onSubmit(
      capabilities?.preparation_enabled
        ? {
            ...payload,
            schema_version: 'discussion-2.0',
            evidence_first: true,
            focus: {
              text: payload.main_post!.text,
              source_id: payload.main_post!.id,
              kind: 'unclear',
            },
            facts_only: false,
            suggest_focus: false,
            context: [],
          }
        : payload,
    );
  }
  return (
    <form className="discussion-input" onSubmit={(event) => void submit(event)}>
      <fieldset disabled={busy || !capabilities?.enabled}>
        <section className="source-card is-main">
          <header className="source-card-head">
            <AuthorAvatar name={post.author} main />
            <div className="source-card-who">
              <h2>Main post</h2>
              <label className="sr-only" htmlFor="discussion-post-author">
                Post author
              </label>
              <input
                id="discussion-post-author"
                className="source-author"
                placeholder="Author name"
                value={post.author}
                maxLength={100}
                required
                onChange={(e) => setPost({ ...post, author: e.target.value })}
              />
            </div>
            <button
              type="button"
              className="text-button source-card-action"
              disabled={busy}
              onClick={loadExample}
            >
              <RotateCcw size={14} /> Load example
            </button>
          </header>
          <label className="sr-only" htmlFor="discussion-post-text">
            Main post text
          </label>
          <textarea
            id="discussion-post-text"
            className="source-text"
            placeholder="Paste the post that started the discussion…"
            value={post.text}
            required
            onChange={(e) => setPost({ ...post, text: e.target.value })}
          />
          <SourceCount text={post.text} max={maxChars} />
        </section>
        <div className="discussion-thread">
          {comments.map((source, index) => (
            <section className="source-card" key={source.id}>
              <header className="source-card-head">
                <AuthorAvatar name={source.author} />
                <div className="source-card-who">
                  <h2>Comment {index + 1}</h2>
                  <label className="sr-only" htmlFor={`author-${source.id}`}>
                    Comment {index + 1} author
                  </label>
                  <input
                    id={`author-${source.id}`}
                    className="source-author"
                    placeholder="Author name"
                    value={source.author}
                    required
                    maxLength={100}
                    onChange={(e) =>
                      updateComment(source.id, { author: e.target.value })
                    }
                  />
                </div>
                <button
                  type="button"
                  className="source-card-remove"
                  title="Remove comment"
                  onClick={() => remove(source.id)}
                >
                  <X size={15} aria-hidden="true" />
                  <span className="sr-only">Remove comment {index + 1}</span>
                </button>
              </header>
              <label className="sr-only" htmlFor={`text-${source.id}`}>
                Comment {index + 1} text
              </label>
              <textarea
                id={`text-${source.id}`}
                className="source-text"
                placeholder="Paste the reply…"
                value={source.text}
                required
                onChange={(e) =>
                  updateComment(source.id, { text: e.target.value })
                }
              />
              <div className="source-card-foot">
                <span className="source-reply-text" aria-hidden="true">
                  <CornerDownRight size={13} /> Replies to
                </span>
                <label className="sr-only" htmlFor={`reply-${source.id}`}>
                  Comment {index + 1} replies to
                </label>
                <select
                  id={`reply-${source.id}`}
                  className="source-reply-select"
                  value={source.reply_to ?? ''}
                  onChange={(e) =>
                    updateComment(source.id, {
                      reply_to: e.target.value || null,
                    })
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
                <SourceCount text={source.text} max={maxChars} />
              </div>
            </section>
          ))}
          <button
            type="button"
            className="discussion-add-comment"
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
        </div>
        <div className="input-options">
          <details className="live-disclosure input-option">
            <summary>Reference date and time zone</summary>
            <div className="input-option-grid">
              <div>
                <label
                  className="field-label"
                  htmlFor="discussion-reference-date"
                >
                  Original discussion date (optional)
                </label>
                <input
                  id="discussion-reference-date"
                  type="date"
                  value={reference}
                  onChange={(e) => setReference(e.target.value)}
                />
              </div>
              <div>
                <label className="field-label" htmlFor="discussion-time-zone">
                  Named time zone
                </label>
                <input
                  id="discussion-time-zone"
                  value={timeZone}
                  onChange={(e) => setTimeZone(e.target.value)}
                  required
                />
              </div>
            </div>
            <p className="demo-note">
              Relative phrases such as “last month” are read from this date.
              Leave it blank to use today.
            </p>
          </details>
        </div>
        <div className="input-bottom input-submit">
          <div className="input-budget">
            <span>
              {total.toLocaleString()} / {maxTotal.toLocaleString()} characters
            </span>
            <span
              className={`budget-bar${total > maxTotal ? ' over' : ''}`}
              aria-hidden="true"
            >
              <span
                style={{ width: `${Math.min(100, (total / maxTotal) * 100)}%` }}
              />
            </span>
          </div>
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

/** Per-source size, shown only as a source approaches its limit. */
function SourceCount({ text, max }: { text: string; max: number }) {
  const used = Array.from(text).length;
  if (used < max * 0.8) return null;
  return (
    <span className={`source-count${used > max ? ' over' : ''}`}>
      {used.toLocaleString()} / {max.toLocaleString()}
    </span>
  );
}
