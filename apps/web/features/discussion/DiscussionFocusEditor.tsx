'use client';
import { useState } from 'react';
import type { DiscussionJob } from '@/api/discussion-contracts';

export default function DiscussionFocusEditor({
  job,
  busy,
  onAction,
}: {
  job: DiscussionJob;
  busy: boolean;
  onAction: (action: Record<string, unknown>) => Promise<void>;
}) {
  const [selection, setSelection] = useState(
    job.request.facts_only
      ? 'facts'
      : job.request.focus?.source_id
        ? `source:${job.request.focus.source_id}`
        : 'topic',
  );
  const [text, setText] = useState(job.request.focus?.text ?? '');
  const sources = [
    ...(job.request.main_post ? [job.request.main_post] : []),
    ...job.request.comments,
  ];
  const source = sources.find((s) => `source:${s.id}` === selection);
  return (
    <details className="live-disclosure input-option">
      <summary>Change comparison topic</summary>
      <p>
        Changing the topic rebuilds positions and cases. Unchanged factual
        checks can be reused; the topic is never used to fill missing factual
        context.
      </p>
      <label htmlFor="comparison-choice">Compare against</label>
      <select
        id="comparison-choice"
        value={selection}
        onChange={(e) => setSelection(e.target.value)}
        disabled={busy}
      >
        <option value="topic">A title or topic</option>
        <option value="facts">Check facts only</option>
        {sources.map((s, i) => (
          <option key={s.id} value={`source:${s.id}`}>
            Contribution {i + 1} — {s.author}
          </option>
        ))}
      </select>
      {selection === 'topic' && (
        <>
          <label htmlFor="comparison-text">Comparison topic</label>
          <textarea
            id="comparison-text"
            maxLength={8000}
            value={text}
            onChange={(e) => setText(e.target.value)}
            disabled={busy}
          />
        </>
      )}
      {source && <blockquote>{source.text}</blockquote>}
      <button
        type="button"
        disabled={busy || (selection === 'topic' && !text.trim())}
        onClick={() =>
          void onAction(
            selection === 'facts'
              ? { kind: 'focus', facts_only: true }
              : {
                  kind: 'focus',
                  focus: {
                    text: source?.text ?? text.trim(),
                    source_id: source?.id ?? null,
                    kind: 'unclear',
                  },
                },
          )
        }
      >
        Update comparison
      </button>
    </details>
  );
}
