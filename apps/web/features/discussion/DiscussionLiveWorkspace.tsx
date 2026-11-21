'use client';
import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Check, RefreshCw } from 'lucide-react';
import { terminalDiscussion } from '@/api/discussion-contracts';
import DiscussionLiveInput from '@/features/input/DiscussionLiveInput';
import InputScreen from '@/features/input/InputScreen';
import { useDiscussionWorkspace } from '@/state/use-discussion-workspace';
import type { WorkspaceState } from '@/state/use-workspace';
import DiscussionResultView from './DiscussionResultView';

export default function DiscussionLiveWorkspace({
  workspace,
}: {
  workspace: WorkspaceState;
}) {
  const state = useDiscussionWorkspace();
  const { capabilities, job, error, busy, jobId } = state;
  const [view, setView] = useState<'evidence' | 'perspectives'>('evidence');
  const heading = useRef<HTMLHeadingElement>(null);
  const stopped = !!job && terminalDiscussion(job.status);
  const step = job ? (view === 'evidence' ? 1 : 2) : 0;
  useEffect(() => {
    heading.current?.focus({ preventScroll: true });
  }, [job?.job_id, view]);
  function edit() {
    state.edit();
    setView('evidence');
  }
  const connection = (
    <div className="live-connection row spread">
      <output className="small-label">
        {capabilities
          ? capabilities.enabled
            ? 'Live discussion service enabled'
            : 'Live discussion is disabled'
          : 'Checking discussion capabilities…'}
      </output>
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
      {capabilities && !capabilities.synthesis_enabled && (
        <p className="notice">
          Case generation and arbiter synthesis are disabled. Available factual
          evidence can still be reviewed; this does not produce a complete
          generated report.
        </p>
      )}
      {error && (
        <div role="alert" className="notice error">
          <strong>Discussion request could not be completed.</strong>
          <p>{error}</p>
          <p>
            A request failure is not a factual verdict. Refresh status to
            reconnect to the same job.
          </p>
          <button
            type="button"
            className="text-button"
            disabled={busy}
            onClick={state.reconnect}
          >
            Refresh status
          </button>
        </div>
      )}
    </>
  );
  return (
    <>
      <nav className="workflow" aria-label="Discussion workflow">
        {['Your input', 'Claims & evidence', 'Perspectives'].map(
          (label, index) => (
            <button
              key={label}
              className={`workflow-step ${step === index ? 'current' : ''} ${job && index < step ? 'done' : ''}`}
              aria-current={step === index ? 'step' : undefined}
              disabled={
                busy || (index === 0 ? !!job && !stopped : !job?.result)
              }
              onClick={() =>
                index === 0
                  ? edit()
                  : setView(index === 1 ? 'evidence' : 'perspectives')
              }
            >
              <span>
                {job && index < step ? <Check size={14} /> : index + 1}
              </span>
              <b>{label}</b>
              {index < 2 && <ArrowRight size={16} />}
            </button>
          ),
        )}
      </nav>
      {!job ? (
        <div className="step-0">
          <InputScreen
            workspace={workspace}
            discussionContent={
              <div className="discussion-live">
                {connection}
                {notices}
                {jobId ? (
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
              <p className="eyebrow">
                {view === 'evidence'
                  ? 'Claims & evidence'
                  : 'One discussion · One shared evidence pool'}
              </p>
              <h1 ref={heading} tabIndex={-1}>
                {view === 'evidence'
                  ? 'What does the evidence say?'
                  : 'Compare the cases'}
              </h1>
              <p>
                {view === 'evidence'
                  ? 'Review each contribution, its factual checks and the original source.'
                  : 'Supporting and opposing readings, grounded in the same recorded evidence.'}
              </p>
            </div>
          </div>
          {notices}
          <section
            className="discussion-status"
            aria-label="Discussion processing"
          >
            <div className="row spread discussion-status-heading">
              <div>
                <h2>Discussion {job.status.replaceAll('_', ' ')}</h2>
                <output aria-live="polite" className="small-label">
                  {stopped
                    ? 'Processing has stopped. Review the recorded results and limitations.'
                    : 'Processing on the server. Completed evidence appears as it is available.'}
                </output>
              </div>
              <button
                type="button"
                className="text-button"
                disabled={busy}
                onClick={state.reconnect}
              >
                <RefreshCw size={14} /> Refresh status
              </button>
            </div>
            <details className="live-disclosure discussion-processing-details">
              <summary>
                Processing details ·{' '}
                {job.stages.filter((s) => s.status === 'completed').length} of{' '}
                {job.stages.length} stages completed
              </summary>
              <p className="demo-note">
                Stage completion records processing. Report acceptance is shown
                separately and does not certify semantic correctness.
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
          <DiscussionResultView key={job.job_id} job={job} view={view} />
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
            {view === 'evidence' ? (
              <button
                type="button"
                className="primary"
                disabled={!job.result}
                onClick={() => setView('perspectives')}
              >
                Compare the cases <ArrowRight size={16} />
              </button>
            ) : (
              <button
                type="button"
                className="text-button"
                disabled={!stopped}
                onClick={edit}
              >
                Edit discussion and start a new job
              </button>
            )}
          </div>
        </div>
      )}
    </>
  );
}
