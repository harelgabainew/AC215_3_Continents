'use client';
import { useState } from 'react';
import ArgumentWorkspace from '@/features/workspace/ArgumentWorkspace';
import {
  defaultPreparationView,
  preparationView,
} from '@/features/evidence/preparation-view';
import type { WorkspaceState } from '@/state/use-workspace';
import { usePreparation } from '@/state/use-preparation';
import SingleClaimInput from './SingleClaimInput';
import InputScreen from './InputScreen';
import ClaimRecoveryWorkspace from './ClaimRecoveryWorkspace';

export default function PreparationWorkspace({
  workspace,
  onExit,
  evidenceFirst = false,
}: {
  workspace: WorkspaceState;
  onExit?: () => void;
  evidenceFirst?: boolean;
}) {
  const state = usePreparation();
  const { session, busy, error } = state;
  const [answer, setAnswer] = useState('');
  const [choice, setChoice] = useState<{
    key: string;
    view: 'input' | 'evidence';
  } | null>(null);
  const viewKey = session
    ? `${session.id}:${session.revision}:${session.work}`
    : '';
  const view =
    choice?.key === viewKey ? choice.view : defaultPreparationView(session);
  const setView = (view: 'input' | 'evidence') =>
    setChoice({ key: viewKey, view });
  const p = session?.preparation;
  const working = session?.status === 'queued' || session?.status === 'running';
  const evidence = session?.evidence ?? [];
  const question = p?.questions?.[0];
  const partial = session?.status === 'partial_ready';
  const canReview = !!session && (!!p || !working);
  const canExecute =
    !working && ['ready', 'partial_ready'].includes(session?.status ?? '');
  const hasEvidence = evidence.length > 0;
  const showEvidence = view === 'evidence' && canReview;
  const stepper = (
    <nav className="workflow" aria-label="Analysis workflow">
      <button
        className={`workflow-step ${!showEvidence ? 'current' : ''}`}
        aria-current={!showEvidence ? 'step' : undefined}
        onClick={() => setView('input')}
      >
        <span>1</span>
        <b>Input & clarification</b>
      </button>
      <button
        className={`workflow-step ${showEvidence ? 'current' : ''}`}
        aria-current={showEvidence ? 'step' : undefined}
        disabled={!canReview}
        onClick={() => setView('evidence')}
      >
        <span>2</span>
        <b>Claim & evidence</b>
      </button>
    </nav>
  );
  const notices = (
    <>
      {error && (
        <div className="notice error" role="alert">
          {error}{' '}
          <button className="text-button" onClick={state.reconnect}>
            Reconnect
          </button>
        </div>
      )}
      {session?.error && (
        <p role="alert">
          Processing stopped ({session.error.toLowerCase().replaceAll('_', ' ')}
          ). Any completed evidence remains available.
        </p>
      )}
    </>
  );
  const reset = () => {
    state.reset();
    setChoice(null);
    setAnswer('');
    onExit?.();
  };
  if (session ? session.request.evidence_first : evidenceFirst)
    return <ClaimRecoveryWorkspace workspace={workspace} state={state} />;
  const content = (
    <div className="live-claim preparation-flow">
      {notices}
      {!session && !state.restoring ? (
        <SingleClaimInput
          preparation
          text={workspace.liveText}
          onChange={workspace.setLiveText}
          referenceDate={workspace.liveReferenceDate}
          onReferenceDate={workspace.setLiveReferenceDate}
          onSubmit={(text) =>
            void state.start(text, workspace.liveReferenceDate)
          }
        />
      ) : null}
      {state.restoring && <output>Restoring your claim…</output>}
      {state.restoring && error && (
        <button className="text-button" onClick={reset}>
          New argument
        </button>
      )}
      {session && (
        <>
          <section className="source-card is-main">
            <span className="eyebrow">Your original argument</span>
            <p>{session.request.source.text}</p>
          </section>
          {(session.request.context ?? []).map((c) => (
            <div className="source-card" key={c.id}>
              <span className="eyebrow">Your clarification</span>
              <p style={{ whiteSpace: 'pre-line' }}>{c.text}</p>
            </div>
          ))}
          {!!p?.predicates?.length && (
            <details className="context-options">
              <summary>
                {session.revision > 0
                  ? 'Updated interpretation'
                  : 'How we interpreted your argument'}
              </summary>
              {p.predicates.map((c) => (
                <p key={c.id}>
                  <b>{c.interpretation.description}</b>
                  <br />
                  {c.interpretation.metric ?? 'Measure unresolved'} ·{' '}
                  {c.interpretation.periods?.join(' to ') || 'Dates unresolved'}{' '}
                  · {c.status === 'ready' ? 'Ready to check' : 'Needs review'}
                </p>
              ))}
            </details>
          )}
          {working ? (
            <div className="processing" aria-live="polite">
              <p>
                {session.work === 'prepare'
                  ? 'Understanding your argument and identifying what can be checked…'
                  : 'Checking the available claims against published data…'}
              </p>
              <button
                className="text-button"
                disabled={busy}
                onClick={() => void state.cancel()}
              >
                Cancel
              </button>
            </div>
          ) : (
            <>
              {question &&
                ['needs_input', 'partial_ready', 'partial_evidence'].includes(
                  session.status,
                ) && (
                  <section
                    className="source-card"
                    aria-label="Clarify your claim"
                  >
                    <h2>One detail before we check</h2>
                    <blockquote>
                      {
                        p?.predicates?.find(
                          (c) => c.id === question.predicate_id,
                        )?.evidence.text
                      }
                    </blockquote>
                    <label className="field-label" htmlFor="claim-answer">
                      {question.text}
                    </label>
                    <textarea
                      id="claim-answer"
                      value={answer}
                      maxLength={2000}
                      onChange={(e) => setAnswer(e.target.value)}
                    />
                    <div className="row">
                      <button
                        className="primary"
                        disabled={busy || !answer.trim()}
                        onClick={() => {
                          void state.answer(question.id, answer);
                          setAnswer('');
                        }}
                      >
                        Continue with this answer
                      </button>
                      <button
                        className="text-button"
                        disabled={busy}
                        onClick={() =>
                          void state.answer(question.id, "I don't know", true)
                        }
                      >
                        I don’t know
                      </button>
                    </div>
                  </section>
                )}
              {p?.predicates
                ?.filter(
                  (c) => c.status === 'blocked' || c.status === 'skipped',
                )
                .map((c) => (
                  <div className="notice" key={c.id}>
                    <b>{c.interpretation.description}</b>
                    <p>
                      {c.status === 'skipped'
                        ? 'Quoted statement; not treated as your assertion.'
                        : c.issues?.map((i) => i.message).join(' ')}
                    </p>
                  </div>
                ))}
              {p?.issues?.map((i) => (
                <p className="notice" key={i.code}>
                  {i.message}
                </p>
              ))}
              {session.status === 'ready' && (
                <div className="source-card">
                  <h2>Ready to check</h2>
                  <p>
                    {p?.predicates?.length} factual checks are ready. Each will
                    keep its own result.
                  </p>
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() => {
                      setChoice(null);
                      void state.execute();
                    }}
                  >
                    Check the evidence
                  </button>
                </div>
              )}
              {partial && (
                <div className="source-card">
                  <p>
                    Some claims are ready. You can review their evidence while
                    the remaining parts stay unresolved.
                  </p>
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() => {
                      setChoice(null);
                      void state.execute(true);
                    }}
                  >
                    Review available evidence
                  </button>
                </div>
              )}
              {hasEvidence && (
                <button className="primary" onClick={() => setView('evidence')}>
                  View available evidence
                </button>
              )}
              {session.status === 'not_verifiable' && (
                <p>
                  No independently testable numerical assertion was identified.
                </p>
              )}
              {session.status === 'failed' && (
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => void state.retry()}
                >
                  Retry preparation
                </button>
              )}
              <button className="text-button" disabled={busy} onClick={reset}>
                New argument
              </button>
            </>
          )}
        </>
      )}
    </div>
  );
  if (!showEvidence)
    return (
      <InputScreen
        workspace={workspace}
        stepper={stepper}
        claimContent={<fieldset disabled={busy}>{content}</fieldset>}
      />
    );
  if (!session) return null;
  const { response, checks } = preparationView(session);
  const actions = (
    <section className="preparation-actions" aria-label="Review actions">
      {notices}
      {working ? (
        <output>Checking the available claims against published data...</output>
      ) : null}
      {canExecute && (
        <div className="notice">
          <p>
            {partial
              ? 'Some statements could not be prepared. Check the available statements; the others will remain marked as unavailable.'
              : 'The statements are ready for numerical checking.'}
          </p>
          <button
            className="primary"
            disabled={busy}
            onClick={() => {
              setChoice(null);
              void state.execute(partial);
            }}
          >
            {partial ? 'Review available evidence' : 'Check the evidence'}
          </button>
        </div>
      )}
      {!!p?.questions?.length && (
        <button
          className="secondary"
          disabled={busy || working}
          onClick={() => setView('input')}
        >
          Clarify unresolved claims
        </button>
      )}
      {!working && session.status === 'failed' && (
        <button
          className="secondary"
          disabled={busy}
          onClick={() => {
            setChoice(null);
            void state.retry();
          }}
        >
          Retry preparation
        </button>
      )}
      {working && (
        <button
          className="text-button"
          disabled={busy}
          onClick={() => void state.cancel()}
        >
          Cancel
        </button>
      )}
      {(p?.issues?.length ?? 0) > 0 && (
        <details className="live-disclosure input-option">
          <summary>Why some checks are unavailable</summary>
          {p?.issues?.map((issue, i) => (
            <p key={i}>{issue.message}</p>
          ))}
        </details>
      )}
      {!!session.request.context?.length && (
        <details className="live-disclosure input-option">
          <summary>Your clarifications</summary>
          {session.request.context.map((c) => (
            <p key={c.id}>{c.text}</p>
          ))}
        </details>
      )}
    </section>
  );
  const emptyMessage = !p?.argument?.statements.length
    ? session.status === 'not_verifiable'
      ? 'No independently testable numerical assertion was identified. This is not a false verdict.'
      : 'No factual result is available. The system could not complete this check; your original argument is preserved.'
    : undefined;
  return (
    <ArgumentWorkspace
      key={`${session.id}:${session.revision}`}
      response={response}
      context={{
        question: '',
        sourceUrl: '',
        originalText: session.request.source.text,
      }}
      step={1}
      included
      onInclude={() => {}}
      onReplace={() => {}}
      onLockChange={() => {}}
      onNavigate={() => setView('input')}
      onNew={reset}
      stepper={stepper}
      preparationControls={{
        checks,
        actions,
        emptyMessage,
        busy: busy || working,
        onEdit: () => {
          workspace.setLiveText(session.request.source.text);
          reset();
        },
      }}
    />
  );
}
