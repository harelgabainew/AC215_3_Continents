'use client';
import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Check } from 'lucide-react';
import { Progress } from '@/components/ui/progress';
import { terminalDiscussion } from '@/api/discussion-contracts';
import DiscussionLiveInput from '@/features/input/DiscussionLiveInput';
import InputScreen from '@/features/input/InputScreen';
import StatusBadge from '@/features/input/StatusBadge';
import { useDiscussionWorkspace } from '@/state/use-discussion-workspace';
import type { WorkspaceState } from '@/state/use-workspace';
import DiscussionResultView from './DiscussionResultView';
import DiscussionPreparation from './DiscussionPreparation';
import DiscussionRecovery from './DiscussionRecovery';
import DiscussionFocusEditor from './DiscussionFocusEditor';
import { discussionStatusSummary, discussionStatusTitle } from './status-copy';

export default function DiscussionLiveWorkspace({
  workspace,
}: {
  workspace: WorkspaceState;
}) {
  const state = useDiscussionWorkspace();
  const { capabilities, job, error, busy, jobId } = state;
  const heading = useRef<HTMLHeadingElement>(null);
  const stopped = !!job && terminalDiscussion(job.status);
  const questions =
    job?.result?.sources.some((s) => s.preparation?.questions?.length) ?? false;
  const modern = job?.schema_version === 'discussion-2.0';
  const evidenceFirst = !!job?.request.evidence_first;
  const defaultView =
    modern &&
    !evidenceFirst &&
    !job.preparation_approved &&
    !stopped &&
    (job.request.suggest_focus || job.status !== 'waiting' || questions)
      ? 'input'
      : evidenceFirst &&
          job?.recovery_attempted &&
          stopped &&
          !job.request.facts_only
        ? 'perspectives'
        : 'evidence';
  const viewKey = job
    ? `${job.job_id}:${job.evidence_revision ?? 0}:${job.recovery_attempted && stopped ? 'done' : 'active'}`
    : '';
  const [choice, setChoice] = useState<{
    key: string;
    view: 'input' | 'evidence' | 'perspectives';
  } | null>(null);
  const view = choice?.key === viewKey ? choice.view : defaultView;
  const setView = (view: 'input' | 'evidence' | 'perspectives') =>
    setChoice({ key: viewKey, view });
  const preparing = !!job && modern && !evidenceFirst && view === 'input';
  const canExecute =
    modern &&
    !evidenceFirst &&
    job.status === 'waiting' &&
    !job.request.suggest_focus &&
    !job.preparation_approved;
  async function preparationAction(action: Record<string, unknown>) {
    const next = await state.preparationAction(action);
    if (!next) return;
    if (['execute', 'recover', 'continue'].includes(String(action.kind)))
      setChoice({
        key: `${next.job_id}:${next.evidence_revision ?? 0}:${next.recovery_attempted && terminalDiscussion(next.status) ? 'done' : 'active'}`,
        view:
          (action.kind === 'continue' ||
            (action.kind === 'recover' && terminalDiscussion(next.status))) &&
          !next.request.facts_only
            ? 'perspectives'
            : 'evidence',
      });
    else setChoice(null);
  }
  const step = job && !preparing ? (view === 'evidence' ? 1 : 2) : 0;
  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, [job?.job_id, view]);
  function edit() {
    state.edit();
    setChoice(null);
  }
  const synthesisBadge = !job?.request.facts_only &&
    capabilities &&
    !capabilities.synthesis_enabled && (
      <StatusBadge
        tone="off"
        label="Synthesis disabled"
        detail="Case generation and arbiter synthesis are disabled. Available factual evidence can still be reviewed; this does not produce a complete generated report."
      />
    );
  const connection = (
    <div className="live-connection row spread">
      <div className="row status-badges">
        <StatusBadge
          live
          tone={
            capabilities ? (capabilities.enabled ? 'on' : 'off') : undefined
          }
          label={
            capabilities
              ? capabilities.enabled
                ? 'Service enabled'
                : 'Service disabled'
              : 'Checking…'
          }
          detail={
            capabilities
              ? capabilities.enabled
                ? 'Live discussion service enabled'
                : 'Live discussion is disabled'
              : 'Checking discussion capabilities…'
          }
        />
        {synthesisBadge}
      </div>
      {!capabilities?.enabled && (
        <button
          type="button"
          className="text-button"
          disabled={busy}
          onClick={state.reconnect}
        >
          Retry connection
        </button>
      )}
    </div>
  );
  const notices = (
    <>
      {capabilities?.reason && <p className="notice">{capabilities.reason}</p>}
      {error && (
        <div role="alert" className="notice error">
          <strong>Discussion request could not be completed.</strong>
          <p>{error}</p>
          <p>
            A request failure is not a factual verdict. Status updates pause
            after an error; reconnect to resume the same job.
          </p>
          <button
            type="button"
            className="text-button"
            disabled={busy}
            onClick={state.reconnect}
          >
            Reconnect
          </button>
        </div>
      )}
    </>
  );
  // On the input screen the steps sit under the Claim/Discussion switch.
  const stepper = (
    <nav className="workflow" aria-label="Discussion workflow">
      {(job?.request.facts_only
        ? ['Your input', 'Claims & evidence']
        : ['Your input', 'Claims & evidence', 'Perspectives']
      ).map((label, index) => (
        <button
          key={label}
          className={`workflow-step ${step === index ? 'current' : ''} ${job && index < step ? 'done' : ''}`}
          aria-current={step === index ? 'step' : undefined}
          disabled={
            busy ||
            (index === 0
              ? !!job && (!modern || evidenceFirst) && !stopped
              : index === 2
                ? !job?.result ||
                  (modern && !evidenceFirst && !job.preparation_approved) ||
                  !!job?.recovery_review
                : !job?.result)
          }
          onClick={() =>
            index === 0
              ? modern && !evidenceFirst
                ? setView('input')
                : edit()
              : setView(index === 1 ? 'evidence' : 'perspectives')
          }
        >
          <span aria-hidden="true">
            {job && index < step ? <Check size={14} /> : index + 1}
          </span>
          <b>{label}</b>
          {index < 2 && <ArrowRight size={16} />}
        </button>
      ))}
    </nav>
  );
  return (
    <>
      {!job || preparing ? (
        <div className="step-0">
          <InputScreen
            workspace={workspace}
            stepper={stepper}
            discussionContent={
              <div className="discussion-live">
                {connection}
                {notices}
                {job && preparing ? (
                  <>
                    {job.result && (
                      <button
                        className="text-button"
                        onClick={() => setView('evidence')}
                      >
                        Back to claims &amp; evidence
                      </button>
                    )}
                    <DiscussionPreparation
                      job={job}
                      busy={busy}
                      onAction={preparationAction}
                      onCancel={state.cancel}
                    />
                    {stopped && (
                      <button className="secondary" onClick={edit}>
                        Edit discussion and start a new job
                      </button>
                    )}
                  </>
                ) : jobId ? (
                  <output>Restoring your saved discussion job…</output>
                ) : (
                  <DiscussionLiveInput
                    capabilities={capabilities}
                    busy={busy}
                    initial={state.draft}
                    onSubmit={state.submit}
                  />
                )}
              </div>
            }
          />
        </div>
      ) : (
        <div className="discussion-live discussion-review">
          <div className="page-heading">
            <div>
              <h1 ref={heading} tabIndex={-1}>
                {view === 'evidence'
                  ? 'What does the evidence say?'
                  : 'Compare the cases'}
              </h1>
            </div>
          </div>
          {stepper}
          {synthesisBadge && (
            <div className="row status-badges review-badges">
              {synthesisBadge}
            </div>
          )}
          {notices}
          {canExecute && (
            <section
              className="notice preparation-actions"
              aria-label="Review actions"
            >
              <p>
                {questions
                  ? 'Some comments need clarification. You can check the available statements now and leave the rest unresolved.'
                  : 'Preparation has finished. Available statements can be checked; system failures and nonfactual comments remain visible below.'}
              </p>
              <button
                className="primary"
                disabled={busy}
                onClick={() =>
                  void preparationAction({
                    kind: 'execute',
                    allow_partial: true,
                  })
                }
              >
                Review available evidence
              </button>
              {questions && (
                <button
                  className="secondary"
                  disabled={busy}
                  onClick={() => setView('input')}
                >
                  Clarify unresolved comments
                </button>
              )}
            </section>
          )}
          {(view === 'evidence' || !stopped) && (
            <section
              className="discussion-status"
              aria-label="Discussion processing"
              data-discussion-status={job.status}
            >
              <div className="row spread discussion-status-heading">
                <div>
                  <h2>{discussionStatusTitle(job.status)}</h2>
                  <output aria-live="polite" className="small-label">
                    {discussionStatusSummary(job)}
                  </output>
                </div>
              </div>
              <details className="live-disclosure input-option discussion-processing-details">
                <summary>Processing details</summary>
                <StageProgress stages={job.stages} status={job.status} />
                <p className="demo-note">
                  Step counts describe completed work, not time remaining.
                  Report acceptance is shown separately and does not certify
                  semantic correctness.
                </p>
                <ol className="discussion-stages">
                  {job.stages.map((s) => {
                    const report =
                      job.result &&
                      (s.id === 'support' ||
                        s.id === 'oppose' ||
                        s.id === 'arbiter')
                        ? job.result.roles[s.id]
                        : null;
                    return (
                      <li key={s.id}>
                        <span>{s.id.replace(':', ' · ')}</span>
                        <strong>{s.status}</strong>
                        {s.error_code && <span>{s.error_code}</span>}
                        {report && (
                          <span className="discussion-stage-report">
                            {s.id} report:{' '}
                            {report.status === 'completed'
                              ? 'accepted'
                              : report.status}
                            {report.error_code ? ` · ${report.error_code}` : ''}
                          </span>
                        )}
                      </li>
                    );
                  })}
                </ol>
                <p className="demo-note">
                  Closing the tab stops status requests, not server work.
                  Cancellation preserves completed evidence. This browser stores
                  only the job ID; the service controls retention and access.
                </p>
              </details>
              {job.error_code && (
                <p role="alert">Service outcome: {job.error_code}</p>
              )}
              {job.warnings.length > 0 && (
                <ul>
                  {job.warnings.map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              )}
              {!stopped && (
                <button
                  type="button"
                  className="text-button"
                  disabled={busy || job.status === 'cancel_requested'}
                  onClick={() => void state.cancel()}
                >
                  {job.status === 'cancel_requested'
                    ? 'Cancellation requested'
                    : 'Cancel server job'}
                </button>
              )}
            </section>
          )}
          {job.schema_version === 'discussion-2.0' &&
            !evidenceFirst &&
            ['partial', 'completed'].includes(job.status) && (
              <DiscussionFocusEditor
                key={`focus:${job.job_id}:${job.evidence_revision}`}
                job={job}
                busy={busy}
                onAction={preparationAction}
              />
            )}
          <DiscussionResultView
            key={`${job.job_id}:${job.evidence_revision}`}
            job={job}
            view={view === 'perspectives' ? 'perspectives' : 'evidence'}
          />
          {view === 'evidence' && evidenceFirst && job.recovery_review && (
            <DiscussionRecovery
              key={viewKey}
              job={job}
              busy={busy}
              onAction={preparationAction}
            />
          )}
          {job.schema_version === 'discussion-2.0' &&
            !evidenceFirst &&
            stopped &&
            job.result?.sources.some(
              (s) => s.preparation?.questions?.length,
            ) && (
              <button onClick={() => setView('input')}>
                Clarify unresolved comments
              </button>
            )}
          <div className="bottom-nav">
            {view === 'perspectives' ? (
              <button
                type="button"
                className="secondary"
                onClick={() => setView('evidence')}
              >
                <ArrowLeft size={16} /> Back to claims & evidence
              </button>
            ) : (
              <button
                type="button"
                className="secondary"
                disabled={!stopped}
                onClick={edit}
              >
                Edit discussion and start a new job
              </button>
            )}
            {view === 'evidence' && !job.request.facts_only ? (
              <button
                type="button"
                className="primary"
                disabled={
                  !job.result ||
                  (modern && !evidenceFirst && !job.preparation_approved) ||
                  !!job?.recovery_review
                }
                onClick={() => setView('perspectives')}
              >
                Compare the cases <ArrowRight size={16} />
              </button>
            ) : view === 'perspectives' ? (
              <button
                type="button"
                className="text-button"
                disabled={!stopped}
                onClick={edit}
              >
                Edit discussion and start a new job
              </button>
            ) : null}
          </div>
        </div>
      )}
    </>
  );
}

/** Server step completion as a bar; the per-step list stays in "Processing details". */
function StageProgress({
  stages,
  status,
}: {
  stages: readonly { status?: string }[];
  status: string;
}) {
  const total = stages.length;
  const done = stages.filter((s) => s.status === 'completed').length;
  const skipped = stages.filter((s) => s.status === 'skipped').length;
  const failed = stages.filter((s) => s.status === 'failed').length;
  const finished = terminalDiscussion(status);
  const value = [
    done === total
      ? `All ${total} steps done`
      : `${done} of ${total} steps done`,
    skipped ? `${skipped} skipped` : '',
    failed ? `${failed} failed` : '',
  ]
    .filter(Boolean)
    .join(' · ');
  return (
    <Progress
      className={`discussion-progress is-${status}`}
      value={total ? (done / total) * 100 : 0}
      aria-label={finished ? 'Steps done' : 'Processing steps done'}
      getAriaValueText={() => value}
    >
      <span className="discussion-progress-label">
        {finished ? 'Steps' : 'Processing'}
      </span>
      <span className="discussion-progress-value">{value}</span>
    </Progress>
  );
}
