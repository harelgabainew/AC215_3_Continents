'use client';
import LiveWorkspace from '@/features/workspace/LiveWorkspace';
import { AlertCircle, ArrowRight, Check } from 'lucide-react';

import DemoEvidenceDrawer from '@/demo/DemoEvidenceDrawer';
import DemoWorkspace from '@/demo/DemoWorkspace';
import AccountControl from '@/features/auth/AccountControl';
import InputScreen from '@/features/input/InputScreen';
import DiscussionLiveWorkspace from '@/features/discussion/DiscussionLiveWorkspace';
import { useWorkspace } from '@/state/use-workspace';
export default function Workspace() {
  const workspace = useWorkspace();
  const {
    mode,
    step,
    analysis,
    busy,
    error,
    editId,
    liveAnalysis,
    liveContext,
    liveIncluded,
    setLiveIncluded,
    replaceLiveResult,
    newInvestigation,
    liveEditing,
    setLiveEditing,
    headingRef,
    go,
    stages,
  } = workspace;
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand" aria-label="Antagonist">
          antagonist<span>.</span>
        </div>
        <AccountControl>
          <details className="demo-info">
            <summary>
              {mode === 'claim'
                ? 'Live single claim'
                : mode === 'discussion_live'
                  ? 'Live discussion'
                  : 'Demo'}
            </summary>
            <p>
              {mode === 'claim'
                ? 'Single claims use live analysis and source observations. The full review and evidence map are available; single-claim case generation is not connected. Discussion Live has its own workflow. Discussion Demo and Screenshot Demo remain illustrative.'
                : mode === 'discussion_live'
                  ? 'Main posts and attributed comments use the live discussion service. Facts, source positions, statistical context and generated reasoning remain separate. Saved jobs expire according to the service retention policy.'
                  : 'Illustrative data and scripted cases. No live fact checking or automatic OCR in this mode. Your input stays in this page and clears on refresh.'}
            </p>
          </details>
        </AccountControl>
      </header>
      <main
        className={`workspace ${mode === 'discussion_live' ? 'discussion-workspace' : `step-${step}`}`}
        key={mode === 'claim' ? 'live' : step}
      >
        {mode !== 'discussion_live' && (
          <nav className="workflow" aria-label="Analysis workflow">
            {stages.map((s, i) => (
              <button
                key={s}
                disabled={
                  busy ||
                  liveEditing ||
                  !!editId ||
                  (mode === 'claim'
                    ? i > 0 && !liveAnalysis
                    : i > 0 && !analysis)
                }
                onClick={() => {
                  if (i === 0 || i === 1 || i === 2) go(i);
                }}
                className={`workflow-step ${i === step ? 'current' : ''} ${(mode === 'claim' ? liveAnalysis : analysis) && i < step ? 'done' : ''}`}
                aria-current={i === step ? 'step' : undefined}
              >
                <span>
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
        )}
        {error && (
          <div role="alert" className="notice error">
            <AlertCircle size={17} />
            {error}
          </div>
        )}
        {mode === 'discussion_live' ? (
          <DiscussionLiveWorkspace workspace={workspace} />
        ) : step === 0 ? (
          <InputScreen workspace={workspace} />
        ) : mode === 'claim' && liveAnalysis ? (
          <LiveWorkspace
            response={liveAnalysis}
            context={liveContext}
            included={liveIncluded}
            step={step}
            headingRef={headingRef}
            onInclude={setLiveIncluded}
            onReplace={replaceLiveResult}
            onNavigate={go}
            onLockChange={setLiveEditing}
            onNew={() => newInvestigation('claim')}
          />
        ) : (
          <DemoWorkspace workspace={workspace} />
        )}
      </main>
      <DemoEvidenceDrawer workspace={workspace} />
      <footer>
        <span>Antagonist</span>
        <span>
          {mode === 'claim'
            ? 'Live claim analysis · full review workspace · case generation and synthesis pending'
            : mode === 'discussion_live'
              ? 'Live discussion · source attribution · independent factual checks'
              : 'Illustrative data · scripted analysis · not live fact checks'}
        </span>
      </footer>
    </div>
  );
}
