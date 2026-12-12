'use client';
import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Check, CircleStop } from 'lucide-react';
import { Progress } from '@/components/ui/progress';
import {
  terminalDiscussion,
  type DiscussionJob,
} from '@/api/discussion-contracts';
import DiscussionLiveInput from '@/features/input/DiscussionLiveInput';
import ChatTranscript from '@/features/input/ChatTranscript';
import InputScreen from '@/features/input/InputScreen';
import StatusBadge from '@/features/input/StatusBadge';
import { useDiscussionWorkspace } from '@/state/use-discussion-workspace';
import type { WorkspaceState } from '@/state/use-workspace';
import DiscussionResultView from './DiscussionResultView';
import DiscussionPreparation from './DiscussionPreparation';
import DiscussionRecovery from './DiscussionRecovery';
import DiscussionFocusEditor from './DiscussionFocusEditor';
import { slideBetweenViews } from './flight';
import DiscussionCheckpoint, {
  PerspectivesCheckpoint,
} from './DiscussionCheckpoint';
import {
  evidenceDone,
  finishedReports,
  opensPerspectives,
  processedIds,
} from './screening';
import {
  discussionDisplayStatus,
  discussionStatusSummary,
  discussionStatusTitle,
  failedStepsNotice,
} from './status-copy';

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
  // Results is complete once the evidence record is assembled;
  // Perspectives then follows on its own when its reports were attempted.
  const evidenceReady = !!job && evidenceDone(job);
  const hasPerspectives = !!job && opensPerspectives(job);
  // Reading Results when Perspectives began: stay there.
  const held = !!job && state.heldOnEvidence === job.job_id;
  const defaultView =
    modern &&
    !evidenceFirst &&
    !job.preparation_approved &&
    !stopped &&
    (job.request.suggest_focus || job.status !== 'waiting' || questions)
      ? 'input'
      : job?.recovery_review
        ? 'evidence'
        : (evidenceFirst &&
              job?.recovery_attempted &&
              stopped &&
              !job.request.facts_only) ||
            (hasPerspectives && !held)
          ? 'perspectives'
          : 'evidence';
  const viewKey = job
    ? `${job.job_id}:${job.evidence_revision ?? 0}:${job.recovery_attempted && stopped ? 'done' : 'active'}`
    : '';
  const [choice, setChoice] = useState<{
    key: string;
    view: 'input' | 'evidence' | 'perspectives';
  } | null>(null);
  const view =
    choice && choice.key === (choice.view === 'input' ? job?.job_id : viewKey)
      ? choice.view
      : defaultView;
  const setView = (view: 'input' | 'evidence' | 'perspectives') =>
    setChoice({ key: view === 'input' ? (job?.job_id ?? '') : viewKey, view });
  const preparing = !!job && modern && !evidenceFirst && view === 'input';
  const onInput = !job || view === 'input';
  // The checkpoint runs in Results until the evidence is assembled, then Perspectives until the
  // reports are done. Below it, only finished items get a result box.
  const running =
    !!job && ['queued', 'running', 'cancel_requested'].includes(job.status);
  // Without Perspectives (facts only, or case generation off) the evidence
  // checkpoint simply runs until the job ends.
  const evidenceScene = running && view === 'evidence' && !hasPerspectives;
  const perspectivesScene =
    running && view === 'perspectives' && hasPerspectives;
  // The Perspectives flow is its own scene: its cards are in place from the
  // start. Case-coverage reports keep the checkpoint and arrive one by one.
  const flowLive = perspectivesScene && !job.result?.case_coverage;
  const scene = evidenceScene || perspectivesScene;
  const arrived = !job
    ? null
    : evidenceScene
      ? new Set<string>(processedIds(job))
      : perspectivesScene && !flowLive
        ? new Set<string>(finishedReports(job))
        : null;
  // What the status copy shows; only read once a job exists.
  const displayStatus = job ? discussionDisplayStatus(job) : 'queued';
  // Finished with its evidence (all steps done, or with explained gaps).
  const finished =
    !!job?.result &&
    (displayStatus === 'completed' || job.status === 'partial');
  const failure = job ? failedStepsNotice(job) : null;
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
  const step = onInput ? 0 : view === 'evidence' ? 1 : 2;
  // Each step shows its phase: done (check) or being prepared (pulsing ring),
  // separately from which one is open, so the switch doubles as progress.
  const stepDone = (index: number) =>
    !!job &&
    (index === 0 ||
      (index === 1
        ? evidenceReady || (stopped && !!job.result)
        : stopped && evidenceReady));
  const stepLive = (index: number) =>
    !!job &&
    !preparing &&
    (index === 1
      ? running && !evidenceReady
      : index === 2 && running && hasPerspectives);
  // The switch sticks to the top; each view keeps its own scroll position.
  const sentinel = useRef<HTMLDivElement>(null);
  const [stuck, setStuck] = useState(false);
  const scrollMemory = useRef<{ evidence?: number; perspectives?: number }>({});
  const onResults = !onInput;
  useEffect(() => {
    const mark = sentinel.current;
    if (!mark) return;
    const observer = new IntersectionObserver(([entry]) =>
      setStuck(!entry.isIntersecting),
    );
    observer.observe(mark);
    return () => observer.disconnect();
  }, [onResults]);
  function switchView(next: 'evidence' | 'perspectives') {
    if (next === view) return;
    if (view === 'evidence' || view === 'perspectives')
      scrollMemory.current[view] = window.scrollY;
    // A view not seen yet opens at its start, under the switch.
    const top = sentinel.current
      ? sentinel.current.getBoundingClientRect().top + window.scrollY
      : 0;
    const target = scrollMemory.current[next] ?? Math.min(window.scrollY, top);
    slideBetweenViews(
      next === 'perspectives' ? 'forward' : 'back',
      () => setView(next),
      () => window.scrollTo({ top: target }),
    );
  }
  function showInput() {
    if (!job || view === 'input') return;
    scrollMemory.current[view] = window.scrollY;
    setView('input');
    window.scrollTo({ top: 0, behavior: 'instant' });
  }
  useEffect(() => {
    (heading.current ?? workspace.headingRef.current)?.focus({
      preventScroll: true,
    });
  }, [job?.job_id, view, workspace.headingRef]);
  function edit() {
    state.edit();
    setChoice(null);
  }
  // Cancelling works like Claim: the hook returns to the input once the job
  // confirms it stopped. This only remembers which job the reader cancelled.
  const [cancelTarget, setCancelTarget] = useState<string | null>(null);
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
                ? 'Discussion service enabled'
                : 'Discussion analysis is disabled'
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
  /*
   * A finished job needs no status block: its results speak; the stage
   * record moves under Details. The block (details, cancel) stays below a
   * running checkpoint, or below the Perspectives flow while its reports are
   * written, and for failed jobs.
   */
  const statusBlock = job &&
    (scene || (!finished && !running && (view === 'evidence' || !stopped))) && (
      <section
        className="discussion-status"
        aria-label="Discussion processing"
        data-discussion-status={job.status}
      >
        {/* While a checkpoint runs, it carries the live status. */}
        {!scene && (
          <div className="row spread discussion-status-heading">
            <div>
              <h2>{discussionStatusTitle(displayStatus)}</h2>
              <output aria-live="polite" className="small-label">
                {discussionStatusSummary({
                  ...job,
                  status: displayStatus,
                })}
              </output>
            </div>
          </div>
        )}
        <details className="live-disclosure input-option discussion-processing-details">
          <summary>Processing details</summary>
          <StageProgress stages={job.stages} status={displayStatus} />
          <p className="demo-note">
            Step counts describe completed work, not time remaining. Report
            acceptance is shown separately and does not certify semantic
            correctness.
          </p>
          <ProcessingStages job={job} />
          <p className="demo-note">
            Closing the tab stops status requests, not server work. Cancellation
            preserves completed evidence. This browser stores only the job ID;
            the service controls retention and access.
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
        {/* A running job has the Cancel calculations button instead. */}
        {!stopped && !running && (
          <button
            type="button"
            className="text-button"
            disabled={busy || job.status === 'cancel_requested'}
            onClick={() => void state.cancel()}
          >
            {job.status === 'cancel_requested'
              ? 'Cancellation requested'
              : 'Cancel and edit the discussion'}
          </button>
        )}
      </section>
    );
  const cancelling =
    !!job &&
    (job.status === 'cancel_requested' ||
      (cancelTarget === job.job_id && busy));
  const cancelBar = running && (
    <div className="pending-cancellation">
      <button
        type="button"
        className="cancel-calculations"
        disabled={busy || cancelling}
        onClick={() => {
          setCancelTarget(job.job_id);
          void state.cancel();
        }}
      >
        <CircleStop size={18} aria-hidden="true" />
        {cancelling ? 'Cancelling…' : 'Cancel calculations'}
      </button>
      <span aria-live="polite">
        {cancelling && 'Waiting for cancellation confirmation'}
      </span>
      {cancelTarget === job.job_id && !cancelling && error && (
        <p role="alert" className="pending-cancellation-error">
          Couldn’t confirm cancellation. Try again.
        </p>
      )}
    </div>
  );
  // Every screen shows the steps first, so they stay put between screens.
  const stepper = (
    <nav className="workflow" aria-label="Discussion workflow">
      {(job?.request.facts_only
        ? ['Your input', 'Results']
        : ['Your input', 'Results', 'Perspectives']
      ).map((label, index) => (
        <button
          key={label}
          className={`workflow-step ${step === index ? 'current' : ''} ${stepDone(index) ? 'done' : ''} ${stepLive(index) ? 'is-live' : ''}`}
          aria-current={step === index ? 'step' : undefined}
          disabled={
            busy ||
            (index === 2
              ? !evidenceReady ||
                (modern && !evidenceFirst && !job.preparation_approved) ||
                !!job?.recovery_review
              : index === 1 &&
                (!job || (modern && !evidenceFirst && !job.result)))
          }
          onClick={() =>
            index === 0
              ? showInput()
              : switchView(index === 1 ? 'evidence' : 'perspectives')
          }
        >
          <span aria-hidden="true">
            {stepDone(index) ? <Check size={13} /> : index + 1}
          </span>
          <b>
            {label}
            {stepLive(index) && <span className="sr-only"> (in progress)</span>}
          </b>
          {index < 2 && <ArrowRight size={16} />}
        </button>
      ))}
    </nav>
  );
  return (
    <>
      {onInput ? (
        <div className="step-0">
          <InputScreen
            workspace={workspace}
            stepper={stepper}
            discussionContent={
              <div className="discussion-live">
                {notices}
                {job && preparing ? (
                  <>
                    {job.result && (
                      <button
                        className="text-button"
                        onClick={() => setView('evidence')}
                      >
                        Back to Results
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
                ) : job ? (
                  <>
                    <ChatTranscript
                      sources={[
                        ...(job.request.main_post
                          ? [job.request.main_post]
                          : []),
                        ...job.request.comments,
                      ]}
                    />
                    <div className="input-bottom">
                      <button
                        type="button"
                        className="secondary"
                        disabled={busy || !stopped}
                        onClick={edit}
                      >
                        Edit discussion and start a new job
                      </button>
                    </div>
                  </>
                ) : jobId ? (
                  <output>Restoring your saved discussion job…</output>
                ) : (
                  <DiscussionLiveInput
                    status={connection}
                    capabilities={capabilities}
                    busy={busy}
                    initial={state.draft}
                    onSubmit={state.submit}
                  />
                )}
                {/* The empty composer shows the status beside its button. */}
                {(job || jobId) && connection}
              </div>
            }
          />
        </div>
      ) : (
        <div className="discussion-live discussion-review">
          <div className="dcp-switch-sentinel" ref={sentinel} aria-hidden />
          <div className={`dcp-switch${stuck ? ' is-stuck' : ''}`}>
            {stepper}
          </div>
          <div className="page-heading stage-heading">
            <div>
              <h1 ref={heading} tabIndex={-1}>
                {evidenceScene
                  ? 'Checking the discussion…'
                  : perspectivesScene
                    ? 'Preparing the cases…'
                    : view === 'evidence'
                      ? 'What does the evidence say?'
                      : 'Compare the cases'}
              </h1>
            </div>
          </div>
          <div className="dcp-view">
            {synthesisBadge && (
              <div className="row status-badges review-badges">
                {synthesisBadge}
              </div>
            )}
            {notices}
            {/* A finished job hides its status block; failed steps still say why. */}
            {finished && failure && (
              <div className="notice error dcp-failure" role="alert">
                <strong>{failure.title}</strong>
                <p>{failure.detail}</p>
              </div>
            )}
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
            {evidenceScene && <DiscussionCheckpoint job={job} />}
            {perspectivesScene && !flowLive && (
              <PerspectivesCheckpoint job={job} />
            )}
            {scene && !flowLive && cancelBar}
            {running && !scene && (
              <output className="dcp-elsewhere">
                {view === 'evidence' ? (
                  <>
                    <span>
                      Results are ready. The cases are being prepared in
                      Perspectives.
                    </span>
                    <button
                      type="button"
                      className="text-button"
                      onClick={() => switchView('perspectives')}
                    >
                      Watch Perspectives <ArrowRight size={14} />
                    </button>
                  </>
                ) : (
                  <>
                    <span>
                      {evidenceReady
                        ? 'No cases are being prepared for this discussion.'
                        : 'Perspectives starts when Results are ready.'}
                    </span>
                    <button
                      type="button"
                      className="text-button"
                      onClick={() => switchView('evidence')}
                    >
                      Watch Results <ArrowRight size={14} />
                    </button>
                  </>
                )}
              </output>
            )}
            {!flowLive && statusBlock}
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
              arrived={arrived}
              writing={flowLive}
              processing={finished ? <ProcessingStages job={job} /> : null}
              onShowEvidence={() => switchView('evidence')}
            />
            {flowLive && cancelBar}
            {flowLive && statusBlock}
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
                  onClick={() => switchView('evidence')}
                >
                  <ArrowLeft size={16} /> Back to Results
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
                    !evidenceReady ||
                    (modern && !evidenceFirst && !job.preparation_approved) ||
                    !!job?.recovery_review
                  }
                  onClick={() => switchView('perspectives')}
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

/** The server's stage record and report acceptance, one line per stage. */
function ProcessingStages({ job }: { job: DiscussionJob }) {
  return (
    <ol className="discussion-stages">
      {job.stages.map((s) => {
        const report =
          job.result &&
          (s.id === 'support' || s.id === 'oppose' || s.id === 'arbiter')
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
                {report.status === 'completed' ? 'accepted' : report.status}
                {report.error_code ? ` · ${report.error_code}` : ''}
              </span>
            )}
          </li>
        );
      })}
    </ol>
  );
}
