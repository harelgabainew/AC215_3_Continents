'use client';
import { useState } from 'react';
import type { DiscussionJob } from '@/api/discussion-contracts';

export default function DiscussionPreparation({
  job,
  busy,
  onAction,
  onCancel,
}: {
  job: DiscussionJob;
  busy: boolean;
  onAction: (action: Record<string, unknown>) => Promise<void>;
  onCancel: () => Promise<void>;
}) {
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [topic, setTopic] = useState<string | null>(null);
  const hasQuestions =
    job.result?.sources.some((s) => s.preparation?.questions?.length) ?? false;
  const waiting =
    job.status === 'waiting' ||
    job.status === 'partial' ||
    job.status === 'completed';
  if (job.request.suggest_focus)
    return (
      <section className="panel" aria-label="Suggested discussion topic">
        <h2>
          {waiting
            ? 'Review the discussion topic'
            : 'Finding the topic across these comments'}
        </h2>
        <p>
          This topic is inferred from all selected comments. It is not a
          participant’s statement or a factual finding.
        </p>
        {waiting && (
          <>
            <label htmlFor="inferred-topic">
              {job.suggested_focus
                ? 'Suggested topic — edit if needed'
                : 'Topic suggestion unavailable. You can enter a topic or review facts only.'}
            </label>
            <textarea
              id="inferred-topic"
              maxLength={8000}
              value={topic ?? job.suggested_focus?.text ?? ''}
              onChange={(e) => setTopic(e.target.value)}
            />
            <button
              disabled={
                busy || !(topic ?? job.suggested_focus?.text ?? '').trim()
              }
              onClick={() =>
                void onAction({
                  kind: 'focus',
                  focus: {
                    text: (topic ?? job.suggested_focus?.text ?? '').trim(),
                    source_id: null,
                    kind: 'unclear',
                  },
                })
              }
            >
              Use this topic
            </button>
            <button
              disabled={busy}
              onClick={() => void onAction({ kind: 'focus', facts_only: true })}
            >
              Review facts only
            </button>
          </>
        )}
        <details>
          <summary>Selected comments</summary>
          {job.request.comments.map((s) => (
            <blockquote key={s.id}>
              <strong>{s.author}</strong>: {s.text}
            </blockquote>
          ))}
        </details>
        <button disabled={busy} onClick={() => void onCancel()}>
          Cancel
        </button>
      </section>
    );
  return (
    <section
      className="discussion-preparation"
      aria-label="Review discussion checks"
    >
      <h2>
        {waiting
          ? hasQuestions
            ? 'A little context before we check the facts'
            : 'Your discussion'
          : 'Understanding each contribution'}
      </h2>
      <p>
        {hasQuestions
          ? 'Answer only the questions you can clarify. Other comments keep their own results.'
          : 'No clarification is needed from you here. Review the available checks and any limitations on the evidence screen.'}
      </p>
      {job.result?.sources.map((source) => {
        const p = source.preparation;
        return (
          <article
            className="source-card preparation-source"
            key={source.source.id}
          >
            <h3>{source.source.author}</h3>
            <blockquote>{source.source.text}</blockquote>
            {!p ? (
              <p>
                {source.error_code
                  ? 'Preparation unavailable for this contribution.'
                  : 'Preparing this contribution…'}
              </p>
            ) : (
              <>
                <p>
                  {p.status === 'not_verifiable'
                    ? 'No numerical claim to check'
                    : p.status === 'failed'
                      ? 'Check unavailable'
                      : p.questions?.length
                        ? 'Needs clarification'
                        : 'Preparation complete'}{' '}
                  ·{' '}
                  {p.predicates?.filter((x) => x.status === 'ready').length ??
                    0}{' '}
                  checks ready
                </p>
                <details>
                  <summary>What will be checked</summary>
                  {p.predicates?.map((predicate) => (
                    <p key={predicate.id}>
                      {predicate.id}: {predicate.interpretation.description} ·{' '}
                      {predicate.interpretation.periods?.join(' → ') ||
                        'Period unresolved'}{' '}
                      ·{' '}
                      {predicate.status === 'ready'
                        ? 'Ready to check'
                        : predicate.status === 'needs_input'
                          ? 'Needs clarification'
                          : 'Not available for checking'}
                    </p>
                  ))}
                </details>
                {[
                  ...(p.issues ?? []),
                  ...(p.predicates ?? []).flatMap((x) => x.issues ?? []),
                ]
                  .filter(
                    (i) =>
                      !['missing_context', 'ambiguous_meaning'].includes(
                        i.kind,
                      ),
                  )
                  .map((issue, i) => (
                    <p className="notice" key={i}>
                      {issue.message}
                    </p>
                  ))}
                {p.questions?.map((question) => {
                  const key = `${p.id}:${p.revision}:${question.id}`;
                  const submit = (unknown: boolean) =>
                    onAction({
                      kind: 'answer',
                      source_id: source.source.id,
                      answer: {
                        preparation_id: p.id,
                        expected_revision: p.revision,
                        question_id: question.id,
                        text: unknown ? "I don't know" : answers[key]?.trim(),
                        unknown,
                      },
                    });
                  return (
                    <form
                      key={key}
                      onSubmit={(e) => {
                        e.preventDefault();
                        void submit(false);
                      }}
                    >
                      <label htmlFor={key}>
                        {question.predicate_id} · {question.text}
                      </label>
                      <textarea
                        id={key}
                        maxLength={2000}
                        value={answers[key] ?? ''}
                        onChange={(e) =>
                          setAnswers({ ...answers, [key]: e.target.value })
                        }
                        disabled={busy || !waiting}
                      />
                      <div className="row">
                        <button
                          type="submit"
                          disabled={busy || !waiting || !answers[key]?.trim()}
                        >
                          Use this context
                        </button>
                        <button
                          type="button"
                          disabled={busy || !waiting}
                          onClick={() => void submit(true)}
                        >
                          I don’t know
                        </button>
                      </div>
                    </form>
                  );
                })}
              </>
            )}
            {!!source.analysis?.claim_results.length && (
              <p>
                {source.analysis.claim_results.length} completed factual checks
                retained.
              </p>
            )}
          </article>
        );
      })}
      <div className="row">
        <button
          className="primary"
          disabled={busy || !waiting}
          onClick={() =>
            void onAction({ kind: 'execute', allow_partial: true })
          }
        >
          Review available evidence
        </button>
        <button
          type="button"
          disabled={
            busy ||
            ['cancelled', 'expired', 'completed', 'partial'].includes(
              job.status,
            )
          }
          onClick={() => void onCancel()}
        >
          Cancel
        </button>
      </div>
      <p className="demo-note">
        Unresolved parts stay marked. Preparation itself is not a factual
        verdict.
      </p>
    </section>
  );
}
