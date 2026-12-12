'use client';
import { useEffect, useRef, useState } from 'react';
import { Check, CircleHelp } from 'lucide-react';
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

type ClaimView = 'input' | 'evidence';
const assessmentReadyStatuses = [
  'completed',
  'partial_evidence',
  'failed',
  'cancelled',
  'not_verifiable',
];

function savedView(key: string): ClaimView {
  try {
    if (sessionStorage.getItem(`antagonist.claim-view:${key}`) === 'input')
      return 'input';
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
  const { session, busy, error, assess } = state;
  const [context, setContext] = useState('');
  const [dismissed, setDismissed] = useState<string | null>(null);
  const [cancelPhase, setCancelPhase] = useState<'idle' | 'pending' | 'failed'>(
    'idle',
  );
  const [choice, setChoice] = useState<{
    key: string;
    view: ClaimView;
  } | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const restoredDraft = useRef<string | null>(null);
  const assessmentAttempt = useRef<string | null>(null);
  const working = !!session && ['queued', 'running'].includes(session.status);
  const analysis = session?.analysis as LiveAnalysis | null | undefined;
  const sessionId = session?.id ?? '';
  const viewKey = session ? `${sessionId}:${session.revision}` : '';
  const view =
    choice?.key === sessionId
      ? choice.view
      : !session
        ? 'input'
        : savedView(viewKey);
  const setView = (view: ClaimView) => {
    setChoice({ key: sessionId, view });
    try {
      sessionStorage.setItem(`antagonist.claim-view:${viewKey}`, view);
    } catch {
      /* Optional navigation preference, not server evidence. */
    }
  };
  const unresolved =
    !analysis ||
    analysis.argument?.status === 'error' ||
    analysis.executions?.some((e) =>
      ['needs_clarification', 'provider_error'].includes(e.status),
    ) ||
    analysis.claim_results.some((f) => f.verdict === 'INSUFFICIENT_EVIDENCE');
  const eligible =
    !!session &&
    !session.recovery_attempted &&
    ['partial_evidence', 'failed'].includes(session.status) &&
    unresolved;
  const waitingForRecovery = eligible && dismissed !== session.id;
  // The checks the panel offers to retry, named by the claim's own words.
  const openChecks = [
    ...(analysis?.executions ?? [])
      .filter((e) =>
        ['needs_clarification', 'provider_error'].includes(e.status),
      )
      .map((e) => ({
        id: e.statement_id,
        claim:
          analysis?.argument?.statements.find((s) => s.id === e.statement_id)
            ?.text ?? e.statement_id,
        reason: e.reason,
      })),
    ...(analysis?.claim_results ?? [])
      .filter((f) => f.verdict === 'INSUFFICIENT_EVIDENCE')
      .map((f) => ({
        id: f.claim.claim_id,
        claim: f.claim.claim_text,
        reason: f.explanation,
      })),
  ];
  const assessmentEnabled =
    !!session?.assessment_enabled &&
    session.request.evidence_first === true &&
    !!(analysis || session.preparation);
  const assessmentRunning = working && session.work === 'assess';
  const cancelling = cancelPhase === 'pending';
  const showPending =
    cancelPhase !== 'idle' ||
    (!session && busy) ||
    state.restoring ||
    (working && !assessmentRunning && !analysis && !session.recovery_attempted);
  const step =
    (showPending && !state.restoring) || (session && view === 'evidence')
      ? 1
      : 0;
  const { setLiveText, setLiveReferenceDate } = workspace;
  useEffect(() => {
    if (!state.resuming || !session || restoredDraft.current === session.id)
      return;
    restoredDraft.current = session.id;
    setLiveText(session.request.source.text);
    setLiveReferenceDate(session.request.reference_date);
  }, [session, setLiveReferenceDate, setLiveText, state.resuming]);
  useEffect(() => {
    (heading.current ?? workspace.headingRef.current)?.focus({
      preventScroll: true,
    });
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, [showPending, sessionId, view, workspace.headingRef]);
  const shouldStartAssessment =
    assessmentEnabled &&
    !session.assessment &&
    !waitingForRecovery &&
    assessmentReadyStatuses.includes(session.status);
  const assessmentError =
    assessmentRunning || shouldStartAssessment ? error : '';
  // Reopening a saved result must not start new model work.
  const autoStartAssessment = shouldStartAssessment && !state.resuming;
  useEffect(() => {
    if (
      view !== 'evidence' ||
      !autoStartAssessment ||
      cancelPhase !== 'idle' ||
      busy ||
      error ||
      assessmentAttempt.current === viewKey
    )
      return;
    assessmentAttempt.current = viewKey;
    void assess();
  }, [assess, busy, cancelPhase, error, autoStartAssessment, view, viewKey]);
  const reset = () => {
    state.reset();
    assessmentAttempt.current = null;
    setContext('');
    setDismissed(null);
    setChoice(null);
    setCancelPhase('idle');
  };
  async function leavePending() {
    if (state.restoring) {
      reset();
      return;
    }
    setCancelPhase('pending');
    const stopped = await state.cancelCalculations();
    if (stopped === null) {
      setCancelPhase('idle');
      return;
    }
    if (!stopped) {
      setCancelPhase('failed');
      return;
    }
    workspace.setLiveText(stopped.request.source.text);
    if (state.resuming)
      workspace.setLiveReferenceDate(stopped.request.reference_date);
    reset();
  }
  const stepper = (
    <nav className="workflow" aria-label="Analysis workflow">
      <button
        className={`workflow-step ${step === 0 ? 'current' : 'done'}`}
        aria-current={step === 0 ? 'step' : undefined}
        disabled={showPending}
        onClick={() => setView('input')}
      >
        <span aria-hidden="true">{step > 0 ? <Check size={14} /> : 1}</span>
        <b>Your input</b>
      </button>
      <button
        className={`workflow-step ${step === 1 ? 'current' : ''}`}
        aria-current={step === 1 ? 'step' : undefined}
        disabled={showPending || !session}
        onClick={() => setView('evidence')}
      >
        <span aria-hidden="true">2</span>
        <b>Results</b>
      </button>
    </nav>
  );
  if (showPending)
    return (
      <LivePending
        request={
          error && cancelPhase === 'idle'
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
        onCancel={() => void leavePending()}
        onRetry={state.reconnect}
        stepper={stepper}
        showScreening={!state.resuming && cancelPhase === 'idle'}
        restoring={state.restoring}
        cancelling={cancelling}
        cancelFailed={cancelPhase === 'failed'}
        status={
          cancelling
            ? 'Cancelling calculations'
            : state.restoring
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
              disabled={busy || working}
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
  const actions = (
    <>
      {error && !assessmentError && (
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
      {waitingForRecovery && (
        <section
          className="recovery-review"
          aria-label="Optional claim recovery"
        >
          <div className="recovery-head">
            <span className="recovery-icon" aria-hidden="true">
              <CircleHelp size={18} />
            </span>
            <div>
              <h2>
                {openChecks.length === 1
                  ? 'One check couldn’t be finished'
                  : openChecks.length
                    ? `${openChecks.length} checks couldn’t be finished`
                    : 'Some checks couldn’t be finished'}
              </h2>
              <p>
                Everything else is ready below. Re-check{' '}
                {openChecks.length === 1 ? 'it' : 'them'} once, with an optional
                hint, or keep the results as they are.
              </p>
            </div>
          </div>
          {openChecks.length > 0 && (
            <ul className="recovery-checks">
              {openChecks.map((c) => (
                <li key={c.id}>
                  <q>{c.claim}</q> <span>{c.reason}</span>
                </li>
              ))}
            </ul>
          )}
          <textarea
            id="claim-recovery-context"
            aria-label="Hint for the unresolved checks (optional)"
            maxLength={2000}
            value={context}
            onChange={(e) => setContext(e.target.value)}
            placeholder="Optional hint, such as the measure or dates meant…"
          />
          <div className="recovery-actions">
            <button
              className="secondary"
              disabled={busy}
              onClick={() => void state.recover(context)}
            >
              Re-check once
            </button>
            <button
              className="primary"
              disabled={busy}
              onClick={() => setDismissed(session.id)}
            >
              Keep these results
            </button>
          </div>
          <p className="recovery-note">
            A hint only guides the re-check. Finished checks stay as they are.
          </p>
        </section>
      )}
      {eligible && dismissed === session.id && (
        <button className="text-button" onClick={() => setDismissed(null)}>
          Review unresolved checks
        </button>
      )}
      {session.recovery_attempted && (!working || assessmentRunning) && (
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
      {assessmentEnabled && (
        <ClaimAssessmentView
          key={viewKey}
          session={session}
          response={response}
          loading={assessmentRunning || (autoStartAssessment && !error)}
          waitingForChecks={
            waitingForRecovery || (working && !assessmentRunning)
          }
          error={assessmentError}
          busy={busy}
          onCancel={assessmentRunning ? () => void state.cancel() : undefined}
          onRetry={assessmentRunning ? state.reconnect : () => void assess()}
          onGenerate={
            shouldStartAssessment && state.resuming
              ? () => void assess()
              : undefined
          }
        />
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
        onEdit: () => setView('input'),
        emptyMessage: !response.argument?.statements.length
          ? 'No factual result is available yet. Your original argument is preserved.'
          : undefined,
      }}
    />
  );
}
