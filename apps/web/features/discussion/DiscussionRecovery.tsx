'use client';
import { useState } from 'react';
import { CircleHelp } from 'lucide-react';
import type { DiscussionJob, SourceRecord } from '@/api/discussion-contracts';
import AuthorAvatar from '@/features/input/AuthorAvatar';

export function needsRecovery(source: SourceRecord) {
  return (
    !!source.error_code ||
    (!!source.analysis &&
      (source.analysis.executions?.some((e) =>
        ['needs_clarification', 'provider_error'].includes(e.status),
      ) ||
        source.analysis.claim_results.some(
          (r) => r.verdict === 'INSUFFICIENT_EVIDENCE',
        ) ||
        source.analysis.argument?.status === 'error'))
  );
}

/** What could not be finished, named by the claim's own words. */
function openChecks(s: SourceRecord) {
  const statements = s.analysis?.argument?.statements ?? [];
  const checks = [
    ...(s.analysis?.executions ?? [])
      .filter((e) =>
        ['needs_clarification', 'provider_error'].includes(e.status),
      )
      .map((e) => ({
        id: e.statement_id,
        claim:
          statements.find((st) => st.id === e.statement_id)?.text ??
          e.statement_id,
        reason: e.reason,
      })),
    ...(s.analysis?.claim_results ?? [])
      .filter((r) => r.verdict === 'INSUFFICIENT_EVIDENCE')
      .map((r) => ({
        id: r.claim.claim_id,
        claim: r.claim.claim_text,
        reason: r.explanation,
      })),
  ];
  // A failed request or unreadable argument has no claim to name.
  if (!checks.length)
    return [
      {
        id: 'error',
        claim: '',
        reason: s.error_code
          ? 'The factual check did not finish.'
          : 'The argument could not be read.',
      },
    ];
  return checks;
}

export default function DiscussionRecovery({
  job,
  busy,
  onAction,
}: {
  job: DiscussionJob;
  busy: boolean;
  onAction: (action: Record<string, unknown>) => Promise<void>;
}) {
  const sources = job.result?.sources.filter(needsRecovery) ?? [];
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [excluded, setExcluded] = useState<string[]>([]);
  const selected = sources.filter((s) => !excluded.includes(s.source.id));
  const count = sources.reduce((n, s) => n + openChecks(s).length, 0);
  const several = sources.length > 1;
  return (
    <section className="recovery-review" aria-label="Optional recovery">
      <div className="recovery-head">
        <span className="recovery-icon" aria-hidden="true">
          <CircleHelp size={18} />
        </span>
        <div>
          <h2>
            {count === 1
              ? 'One check couldn’t be finished'
              : `${count} checks couldn’t be finished`}
          </h2>
          <p>
            Everything else is ready below. Re-check{' '}
            {count === 1 ? 'it' : 'them'} once, with an optional hint, or
            continue without {count === 1 ? 'it' : 'them'}.
          </p>
        </div>
      </div>
      <ul className="recovery-items">
        {sources.map((s) => {
          const on = !excluded.includes(s.source.id);
          return (
            <li
              key={s.source.id}
              className="recovery-item"
              data-selected={on || undefined}
            >
              <div className="recovery-who">
                <AuthorAvatar name={s.source.author} />
                <strong>{s.source.author}</strong>
                {several && (
                  <label className="recovery-pick">
                    <input
                      type="checkbox"
                      checked={on}
                      onChange={(e) =>
                        setExcluded(
                          e.target.checked
                            ? excluded.filter((id) => id !== s.source.id)
                            : [...excluded, s.source.id],
                        )
                      }
                    />
                    Re-check
                  </label>
                )}
              </div>
              <ul className="recovery-checks">
                {openChecks(s).map((c) => (
                  <li key={c.id}>
                    {c.claim && <q>{c.claim}</q>} <span>{c.reason}</span>
                  </li>
                ))}
              </ul>
              {on && (
                <textarea
                  aria-label={`Hint for ${s.source.author} (optional)`}
                  maxLength={2000}
                  value={answers[s.source.id] ?? ''}
                  onChange={(e) =>
                    setAnswers({ ...answers, [s.source.id]: e.target.value })
                  }
                  placeholder="Optional hint, such as the measure or dates meant…"
                />
              )}
            </li>
          );
        })}
      </ul>
      <div className="recovery-actions">
        <button
          className="secondary"
          disabled={busy || !selected.length}
          onClick={() =>
            void onAction({
              kind: 'recover',
              corrections: selected.map((s, index) => ({
                id: `recovery_${index}`,
                source_id: s.source.id,
                origin: 'user_answer',
                text:
                  answers[s.source.id]?.trim() ||
                  'Retry the unresolved checks without adding factual context.',
              })),
            })
          }
        >
          Re-check once
        </button>
        <button
          className="primary"
          disabled={busy}
          onClick={() => void onAction({ kind: 'continue' })}
        >
          Continue without {count === 1 ? 'it' : 'them'}
        </button>
      </div>
      <p className="recovery-note">
        A hint only guides the re-check. Original comments and finished checks
        stay as they are, and the cases then use whatever evidence is available.
      </p>
    </section>
  );
}
