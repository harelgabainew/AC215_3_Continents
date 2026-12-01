'use client';
import { useState } from 'react';
import type { DiscussionJob, SourceRecord } from '@/api/discussion-contracts';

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
  return (
    <section
      className="source-card preparation-source recovery-review"
      aria-label="Optional recovery"
    >
      <h2>Some checks need another look</h2>
      <p>
        Your available evidence is below. Continue now, or add a correction and
        try the selected comments once. After that attempt, the cases will use
        whatever evidence is available.
      </p>
      {sources.map((s) => (
        <details
          className="live-disclosure"
          key={s.source.id}
          open={sources.length === 1}
        >
          <summary>{s.source.author}: unresolved checks</summary>
          <blockquote>{s.source.text}</blockquote>
          {s.error_code && (
            <p>
              The factual check could not be completed. You can retry it once or
              continue with the available evidence.
            </p>
          )}
          <ul>
            {s.analysis?.executions
              ?.filter((e) =>
                ['needs_clarification', 'provider_error'].includes(e.status),
              )
              .map((e) => (
                <li key={e.statement_id}>
                  {e.statement_id}: {e.reason}
                </li>
              ))}
            {s.analysis?.claim_results
              .filter((r) => r.verdict === 'INSUFFICIENT_EVIDENCE')
              .map((r) => (
                <li key={r.claim.claim_id}>
                  {r.claim.claim_id}: {r.explanation}
                </li>
              ))}
          </ul>
          <label className="recovery-selection">
            <input
              type="checkbox"
              checked={!excluded.includes(s.source.id)}
              onChange={(e) =>
                setExcluded(
                  e.target.checked
                    ? excluded.filter((id) => id !== s.source.id)
                    : [...excluded, s.source.id],
                )
              }
            />
            <span>Try this comment once</span>
          </label>
          <label htmlFor={`recovery-${s.source.id}`}>
            Correction or context for {s.source.author} (optional)
          </label>
          <textarea
            id={`recovery-${s.source.id}`}
            maxLength={2000}
            value={answers[s.source.id] ?? ''}
            onChange={(e) =>
              setAnswers({ ...answers, [s.source.id]: e.target.value })
            }
            placeholder="For example, the intended measure, dates or calculation..."
          />
          <p className="small-label">
            This is your interpretation. The original comment and completed
            factual checks stay unchanged.
          </p>
        </details>
      ))}
      <div className="row">
        <button
          className="primary"
          disabled={busy}
          onClick={() => void onAction({ kind: 'continue' })}
        >
          Continue with available evidence
        </button>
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
          Try selected comments once
        </button>
      </div>
    </section>
  );
}
