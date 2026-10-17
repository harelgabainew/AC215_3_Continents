'use client';
import LiveWorkspace from '@/features/workspace/LiveWorkspace';
import { AlertCircle, ArrowRight, Check } from 'lucide-react';

import DemoEvidenceDrawer from '@/demo/DemoEvidenceDrawer';
import DemoWorkspace from '@/demo/DemoWorkspace';
import InputScreen from '@/features/input/InputScreen';
import { useWorkspace } from '@/state/use-workspace';
export default function Workspace() {
  const workspace = useWorkspace();
  const {
    setText,
    setQuestion,
    setSourceUrl,
    mode,
    setMode,
    step,
    analysis,
    setAnalysis,
    busy,
    error,
    editId,
    setImage,
    setImageName,
    setLiveText,
    liveAnalysis,
    setLiveAnalysis,
    liveContext,
    setLiveContext,
    liveIncluded,
    setLiveIncluded,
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
        <details className="demo-info">
          <summary>{mode === 'claim' ? 'Live single claim' : 'Demo'}</summary>
          <p>
            {mode === 'claim'
              ? 'Single claims use live analysis and source observations. The full review, evidence map and Perspectives workspace are available. Live case generation and synthesis are not built yet. Discussion, screenshot, Opinion and Context-dependent still use the demo.'
              : 'Illustrative data and scripted cases. No live fact checking or automatic OCR in this mode. Your input stays in this page and clears on refresh.'}
          </p>
        </details>
      </header>
      <main
        className={`workspace step-${step}`}
        key={mode === 'claim' ? 'live' : step}
      >
        <nav className="workflow" aria-label="Analysis workflow">
          {stages.map((s, i) => (
            <button
              key={s}
              disabled={
                busy ||
                liveEditing ||
                !!editId ||
                (mode === 'claim' ? i > 0 && !liveAnalysis : i > 0 && !analysis)
              }
              onClick={() => go(i)}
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
        {error && (
          <div role="alert" className="notice error">
            <AlertCircle size={17} />
            {error}
          </div>
        )}
        {step === 0 ? (
          <InputScreen workspace={workspace} />
        ) : mode === 'claim' && liveAnalysis ? (
          <LiveWorkspace
            response={liveAnalysis}
            context={liveContext}
            included={liveIncluded}
            step={step}
            headingRef={headingRef}
            onInclude={setLiveIncluded}
            onReplace={(response) => {
              setLiveAnalysis(response);
              setLiveText(response.submitted_text);
            }}
            onNavigate={go}
            onLockChange={setLiveEditing}
            onNew={() => {
              setLiveText('');
              setLiveAnalysis(null);
              setLiveContext({ question: '', sourceUrl: '', originalText: '' });
              setLiveIncluded(true);
              setText('');
              setQuestion('');
              setSourceUrl('');
              setAnalysis(null);
              setMode('claim');
              setImage(null);
              setImageName('');
              go(0);
            }}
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
            : 'Illustrative data · scripted analysis · not live fact checks'}
        </span>
      </footer>
    </div>
  );
}
