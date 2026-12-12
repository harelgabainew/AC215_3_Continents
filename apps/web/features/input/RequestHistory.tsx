'use client';
import { useState } from 'react';
import { FileText, MessageSquare } from 'lucide-react';
import {
  clearHistory,
  formatHistoryTime,
  historyLocation,
  readHistory,
  type HistoryEntry,
} from '@/api/history';

const fullTime = (iso: string) =>
  new Date(iso).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  });

/** Reopens a job through its link, the same path a reload uses. */
function open(entry: HistoryEntry) {
  window.location.assign(historyLocation(entry, window.location.href));
}

export default function RequestHistory({
  at,
}: {
  /** Fixed in tests; otherwise the time the tab opened. The list does not tick. */
  at?: number;
}) {
  const [now] = useState(() => at ?? Date.now());
  const [entries, setEntries] = useState(() => readHistory(now));
  if (!entries.length)
    return (
      <div className="request-history is-empty">
        <p>No recent requests in this browser.</p>
        <p className="history-note">
          Claims and discussions you submit appear here until their results
          expire.
        </p>
      </div>
    );
  return (
    <div className="request-history">
      <div className="history-head">
        <span>
          Last {entries.length} request{entries.length === 1 ? '' : 's'}
        </span>
        <button
          type="button"
          className="text-button"
          onClick={() => {
            clearHistory();
            setEntries([]);
          }}
        >
          Clear
        </button>
      </div>
      <ol className="history-list">
        {entries.map((entry) => (
          <li key={`${entry.kind}:${entry.id}`}>
            <button
              type="button"
              className="history-item"
              title={`Submitted ${fullTime(entry.submittedAt)} · available until ${fullTime(entry.expiresAt)}`}
              onClick={() => open(entry)}
            >
              <span className={`history-kind is-${entry.kind}`}>
                {entry.kind === 'claim' ? (
                  <FileText aria-hidden="true" />
                ) : (
                  <MessageSquare aria-hidden="true" />
                )}
                {entry.kind === 'claim' ? 'Claim' : 'Discussion'}
              </span>
              <span className="history-text">
                {entry.preview || 'Untitled request'}
              </span>
              <span className="history-meta">
                {entry.posts && entry.posts > 1
                  ? `${entry.posts} posts · `
                  : ''}
                <time dateTime={entry.submittedAt}>
                  {formatHistoryTime(entry.submittedAt, now)}
                </time>
              </span>
            </button>
          </li>
        ))}
      </ol>
      <p className="history-note">
        Saved in this browser only. Entries disappear when their results expire.
      </p>
    </div>
  );
}
