'use client';
import { useEffect, useRef, useState } from 'react';
import { Check } from 'lucide-react';
import type { WorkspaceState } from '@/state/use-workspace';
import type { usePreparation } from '@/state/use-preparation';
import type { ClaimResult, LiveAnalysis } from '@/api/contracts';
import ArgumentWorkspace from '@/features/workspace/ArgumentWorkspace';
import LivePending from '@/features/workspace/LivePending';
import LiveClaimReview from '@/features/evidence/LiveClaimReview';
import { preparationView } from '@/features/evidence/preparation-view';
import InputScreen from './InputScreen';
import SingleClaimInput from './SingleClaimInput';
import ClaimAssessmentView from './ClaimAssessmentView';

type ClaimView = 'input' | 'evidence' | 'assessment';
function savedView(key: string): ClaimView {
  try {
    const view = sessionStorage.getItem(`antagonist.claim-view:${key}`);
    if (view === 'input' || view === 'assessment') return view;
  } catch {
    /* Navigation still works when storage is unavailable. */
  }
  return 'evidence';
}

export default function ClaimRecoveryWorkspace({
  workspace,
  state,
}: {
  workspace: WorkspaceState;
  state: ReturnType<typeof usePreparation>;
}) {
  const { session, busy, error } = state;
  const [context, setContext] = useState('');
  const [dismissed, setDismissed] = useState<string | null>(null);
  const [choice, setChoice] = useState<{
    key: string;
    view: ClaimView;
  } | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const working = !!session && ['queued', 'running'].includes(session.status);
  const analysis = session?.analysis as LiveAnalysis | null | undefined;
  const viewKey = session ? `${session.id}:${session.revision}` : '';
  const view =
    choice?.key === viewKey
      ? choice.view
      : !session
        ? 'input'
        : savedView(viewKey);
  const setView = (view: ClaimView) => {
    setChoice({ key: viewKey, view });
    try {
      sessionStorage.setItem(`antagonist.claim-view:${viewKey}`, view);
    } catch {
      /* Optional navigation preference, not server evidence. */
    }
  };
  const showingAssessment = !!session && view === 'assessment';
  const step = !session || view === 'input' ? 0 : showingAssessment ? 2 : 1;
  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, [viewKey, view]);
  const openAssessment = () => {
    setView('assessment');
    if (!session?.assessment) void state.assess();
  };
  const unresolved =
    !analysis ||
    analysis.argument?.status === 'error' ||
    analysis.executions?.some((e) =>
      ['needs_clarification', 'provider_error'].includes(e.status),
    ) ||
    analysis.claim_results.some((f) => f.verdict === 'INSUFFICIENT_EVIDENCE');
  const reset = () => {
    state.reset();
    setContext('');
    setDismissed(null);
    setChoice(null);
  };
  const stepper = (
    <nav className="workflow" aria-label="Analysis workflow">
      <button
        className={`workflow-step ${step === 0 ? 'current' : 'done'}`}
        aria-current={step === 0 ? 'step' : undefined}
        disabled={busy || working}
        onClick={() => {
          if (session) workspace.setLiveText(session.request.source.text);
          setView('input');
        }}
      >
        <span>{step > 0 ? <Check size={14} /> : 1}</span>
        <b>Your input</b>
      </button>
      <button
        className={`workflow-step ${step === 1 ? 'current' : step === 2 ? 'done' : ''}`}
        aria-current={step === 1 ? 'step' : undefined}
        disabled={!session}
        onClick={() => setView('evidence')}
      >
        <span>{step > 1 ? <Check size={14} /> : 2}</span>
        <b>Claims &amp; evidence</b>
      </button>
      {session?.assessment_enabled && (
        <button
          className={`workflow-step ${showingAssessment ? 'current' : ''}`}
          aria-current={showingAssessment ? 'step' : undefined}
          disabled={
            busy ||
            (working && session.work !== 'assess') ||
            (!analysis && !session.preparation)
          }
          onClick={openAssessment}
        >
          <span>3</span>
          <b>Assessment</b>
        </button>
      )}
    </nav>
  );
  if (session && showingAssessment)
    return (
      <ClaimAssessmentView
        session={session}
        stepper={stepper}
        onBack={() => setView('evidence')}
        headingRef={heading}
        onCancel={() => void state.cancel()}
        error={error}
      />
    );
  if (
    (!session && busy) ||
    state.restoring ||
    (working && !analysis && !session?.recovery_attempted)
  )
    return (
      <LivePending
        request={
          error
            ? {
                kind: 'failed',
                text: session?.request.source.text ?? workspace.liveText,
                message: error,
              }
            : {
                kind: 'loading',
                text: session?.request.source.text ?? workspace.liveText,
              }
        }
        headingRef={heading}
        onCancel={() => (session ? void state.cancel() : reset())}
        onRetry={state.reconnect}
        stepper={stepper}
        status={
          state.restoring
            ? 'Reopening your analysis'
            : session?.status === 'queued'
              ? 'Waiting to start'
              : undefined
        }
      />
    );
  if (!session || view === 'input')
    return (
      <InputScreen
        workspace={workspace}
        stepper={stepper}
        claimContent={
          <>
            {error && (
              <p role="alert" className="notice error">
                {error}
              </p>
            )}
            <SingleClaimInput
              preparation
              text={workspace.liveText}
              onChange={workspace.setLiveText}
              referenceDate={workspace.liveReferenceDate}
              onReferenceDate={workspace.setLiveReferenceDate}
              onSubmit={(text) => {
                reset();
                void state.start(text, workspace.liveReferenceDate, true);
              }}
            />
          </>
        }
      />
    );
  const prepared = preparationView(session);
  const response = analysis ?? prepared.response;
  const eligible =
    !session.recovery_attempted &&
    !working &&
    ['partial_evidence', 'failed'].includes(session.status) &&
    unresolved;
  const actions = (
    <>
      {error && (
        <div className="notice error" role="alert">
          {error}{' '}
          <button className="text-button" onClick={state.reconnect}>
            Reconnect
          </button>
        </div>
      )}
      {working && session.work !== 'assess' && (
        <section className="source-card" aria-label="Claim recovery progress">
          <output>
            Reviewing the unresolved checks and checking available source data.
            Your completed evidence remains below.
          </output>
          <button
            className="text-button"
            disabled={busy}
            onClick={() => void state.cancel()}
          >
            Cancel recovery
          </button>
        </section>
      )}
      {eligible && dismissed !== session.id && (
        <section
          className="source-card recovery-review"
          aria-label="Optional claim recovery"
        >
          <h2>Some checks need another look</h2>
          <p>
            Keep the evidence below, or clarify the unresolved checks and try
            them once. Completed checks will stay unchanged.
          </p>
          <ul>
            {analysis?.executions
              ?.filter((e) =>
                ['needs_clarification', 'provider_error'].includes(e.status),
              )
              .map((e) => (
                <li key={e.statement_id}>
                  <strong>
                    {analysis.argument?.statements.find(
                      (s) => s.id === e.statement_id,
                    )?.text ?? e.statement_id}
                  </strong>
                  <p>{e.reason}</p>
                </li>
              ))}
          </ul>
          <label htmlFor="claim-recovery-context">
            Clarification for unresolved checks (optional)
          </label>
          <textarea
            id="claim-recovery-context"
            maxLength={2000}
            value={context}
            onChange={(e) => setContext(e.target.value)}
            placeholder="For example, the intended measure, dates or calculation..."
          />
          <div className="row">
            <button
              className="primary"
              disabled={busy}
              onClick={() => setDismissed(session.id)}
            >
              Keep available evidence
            </button>
            <button
              className="secondary"
              disabled={busy}
              onClick={() => void state.recover(context)}
            >
              Try unresolved checks once
            </button>
          </div>
        </section>
      )}
      {eligible && dismissed === session.id && (
        <button className="text-button" onClick={() => setDismissed(null)}>
          Review unresolved checks
        </button>
      )}
      {session.recovery_attempted && !working && (
        <section
          className="source-card claim-recovery-outcome"
          aria-label="Claim recovery outcome"
        >
          <p>
            Recovery finished. Completed evidence is preserved. Any remaining
            unresolved checks are still marked; no further retry will run
            automatically.
          </p>
          {!!session.evidence?.length && (
            <p>
              <strong>
                Recovery produced {session.evidence.length} additional check
                result{session.evidence.length === 1 ? '' : 's'}.
              </strong>{' '}
              You can review them below.
            </p>
          )}
          {session.error && (
            <p>
              Recovery could not complete. Your earlier results remain
              available.
            </p>
          )}
          {!!session.preparation?.questions?.length && (
            <p>
              Still missing:{' '}
              {session.preparation.questions.map((q) => q.text).join(' ')}
            </p>
          )}
          {session.preparation?.issues?.map((i) => (
            <p key={i.code}>{i.message}</p>
          ))}
          <details className="live-disclosure">
            <summary>
              Recovery details ({session.evidence?.length ?? 0} numerical
              checks)
            </summary>
            <p>
              These checks use your clarification. A different breakdown is
              shown separately instead of silently changing the original
              argument.
            </p>
            {session.request.context
              ?.filter((c) => c.origin === 'user_answer')
              .map((c) => (
                <blockquote key={c.id}>{c.text}</blockquote>
              ))}
            {session.evidence?.map((e) => (
              <section className="source-card" key={e.predicate_id}>
                <h3>
                  {
                    session.preparation?.predicates?.find(
                      (p) => p.id === e.predicate_id,
                    )?.interpretation.description
                  }
                </h3>
                <LiveClaimReview
                  response={prepared.response}
                  selectedResult={e.result as ClaimResult}
                />
              </section>
            ))}
            {session.preparation?.predicates
              ?.filter((p) => p.status !== 'ready')
              .map((p) => (
                <p key={p.id}>
                  {p.interpretation.description}:{' '}
                  {p.issues?.map((i) => i.message).join(' ')}
                </p>
              ))}
          </details>
        </section>
      )}
    </>
  );
  return (
    <ArgumentWorkspace
      response={response}
      context={{
        question: '',
        sourceUrl: '',
        originalText: session.request.source.text,
      }}
      onReplace={() => {}}
      onLockChange={() => {}}
      onNew={reset}
      headingRef={heading}
      stepper={stepper}
      preparationControls={{
        checks: analysis ? {} : prepared.checks,
        actions,
        busy: busy || working,
        onAssessment:
          session.assessment_enabled && (analysis || session.preparation)
            ? openAssessment
            : undefined,
        onEdit: () => {
          workspace.setLiveText(session.request.source.text);
          setView('input');
        },
        emptyMessage: !response.argument?.statements.length
          ? 'No factual result is available yet. Your original argument is preserved.'
          : undefined,
      }}
    />
  );
}
