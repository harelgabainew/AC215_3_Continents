'use client';
import LiveWorkspace from '@/features/workspace/LiveWorkspace';
import LivePending from '@/features/workspace/LivePending';
import { AlertCircle, ArrowRight, Check } from 'lucide-react';

import DemoEvidenceDrawer from '@/demo/DemoEvidenceDrawer';
import DemoWorkspace from '@/demo/DemoWorkspace';
import AccountControl from '@/features/auth/AccountControl';
import InputScreen from '@/features/input/InputScreen';
import SingleClaimInput from '@/features/input/SingleClaimInput';
import DiscussionLiveWorkspace from '@/features/discussion/DiscussionLiveWorkspace';
import { useWorkspace } from '@/state/use-workspace';
import { useClaimReadiness } from '@/state/use-claim-readiness';
import { useEffect, useState } from 'react';
import { claimWorkflow } from '@/api/preparation-client';
import PreparationWorkspace from '@/features/input/PreparationWorkspace';
export default function Workspace() {
  const workspace = useWorkspace();
  const [preparation, setPreparation] = useState<
    'legacy' | 'prepared' | 'evidence' | null
  >(null);
  useEffect(() => {
    const controller = new AbortController();
    claimWorkflow(
      controller.signal,
      new URLSearchParams(window.location.search).has('preparation'),
    ).then(
      (value) => {
        if (!controller.signal.aborted) setPreparation(value);
      },
      () => {
        if (!controller.signal.aborted) setPreparation('legacy');
      },
    );
    return () => controller.abort();
  }, []);
  const {
    mode,
    step,
    analysis,
    busy,
    error,
    editId,
    liveAnalysis,
    liveContext,
    replaceLiveResult,
    newInvestigation,
    liveEditing,
    setLiveEditing,
    headingRef,
    go,
    stages,
    liveRequest,
    submitLiveClaim,
    cancelLiveClaim,
  } = workspace;
  const { connection, retryConnection } = useClaimReadiness(
    preparation === 'legacy' &&
      workspace.storageReady &&
      mode === 'claim' &&
      step === 0,
  );
  // On the input screen the steps sit under the Claim/Discussion switch.
  const stepper = (
    <nav className="workflow" aria-label="Analysis workflow">
      {stages.map((s, i) => (
        <button
          key={s}
          disabled={
            busy ||
            liveRequest.kind === 'loading' ||
            liveEditing ||
            !!editId ||
            (mode === 'claim' ? i > 0 && !liveAnalysis : i > 0 && !analysis)
          }
          onClick={() => {
            if (i === 0 || i === 1 || i === 2) go(i);
          }}
          className={`workflow-step ${i === step ? 'current' : ''} ${(mode === 'claim' ? liveAnalysis : analysis) && i < step ? 'done' : ''}`}
          aria-current={i === step ? 'step' : undefined}
        >
          <span aria-hidden="true">
            {(mode === 'claim' ? liveAnalysis : analysis) && i < step ? (
              <Check size={14} />
            ) : (
              i + 1
            )}
          </span>
          <b>{s}</b>
          {i < stages.length - 1 && <ArrowRight size={16} />}
        </button>
      ))}
    </nav>
  );
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand" aria-label="Antagonist">
          antagonist<span>.</span>
        </div>
        <AccountControl>{null}</AccountControl>
      </header>
      <main
        className={`workspace ${mode === 'discussion_live' ? 'discussion-workspace' : `step-${step}`}`}
        key={mode === 'claim' ? 'live' : step}
      >
        {mode !== 'discussion_live' &&
          mode !== 'claim' &&
          step !== 0 &&
          stepper}
        {error && (
          <div role="alert" className="notice error">
            <AlertCircle size={17} />
            {error}
          </div>
        )}
        {mode === 'discussion_live' ? (
          <DiscussionLiveWorkspace workspace={workspace} />
        ) : mode === 'claim' && preparation === null ? (
          <output>Connecting…</output>
        ) : mode === 'claim' && preparation !== 'legacy' ? (
          <PreparationWorkspace
            workspace={workspace}
            evidenceFirst={preparation === 'evidence'}
            onExit={() => {
              if (preparation !== 'evidence') setPreparation('legacy');
            }}
          />
        ) : step === 0 ? (
          <InputScreen
            workspace={workspace}
            stepper={stepper}
            claimContent={
              <SingleClaimInput
                connection={connection}
                onRetryConnection={retryConnection}
                text={workspace.liveText}
                referenceDate={workspace.liveReferenceDate}
                onReferenceDate={workspace.setLiveReferenceDate}
                onChange={workspace.setLiveText}
                onSubmit={(claim) => void submitLiveClaim(claim)}
              />
            }
          />
        ) : mode === 'claim' && liveAnalysis ? (
          <LiveWorkspace
            response={liveAnalysis}
            context={liveContext}
            headingRef={headingRef}
            onReplace={replaceLiveResult}
            onNavigate={go}
            onLockChange={setLiveEditing}
            onNew={() => newInvestigation('claim')}
            stepper={stepper}
          />
        ) : mode === 'claim' ? (
          <LivePending
            request={liveRequest}
            headingRef={headingRef}
            onCancel={cancelLiveClaim}
            onRetry={(claim) => void submitLiveClaim(claim)}
            stepper={stepper}
          />
        ) : (
          <DemoWorkspace workspace={workspace} />
        )}
      </main>
      <DemoEvidenceDrawer workspace={workspace} />
      <footer>
        <span>Antagonist</span>
        {mode !== 'claim' && mode !== 'discussion_live' && (
          <span>
            Illustrative data · scripted analysis · not live fact checks
          </span>
        )}
      </footer>
    </div>
  );
}
