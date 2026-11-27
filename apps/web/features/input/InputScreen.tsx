'use client';
import { Progress } from '@/components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import SingleClaimInput from '@/features/input/SingleClaimInput';
import type { ReactNode } from 'react';
import { isDemoMode } from '@/state/workflow';
import { ArrowRight, FileText, Link2, MessageSquare } from 'lucide-react';

import type { WorkspaceState } from '@/state/use-workspace';

export default function InputScreen({
  workspace,
  discussionContent,
  stepper,
}: {
  workspace: WorkspaceState;
  discussionContent?: ReactNode;
  /** Step navigation, shown under the mode switch. */
  stepper?: ReactNode;
}) {
  const {
    storageReady,
    text,
    setText,
    question,
    setQuestion,
    sourceUrl,
    setSourceUrl,
    mode,
    busy,
    phase,
    liveText,
    liveReferenceDate,
    setLiveReferenceDate,
    setLiveText,
    submitLiveClaim,
    headingRef,
    run,
    cancel,
    changeMode,
    phaseLabels,
  } = workspace;

  return (
    <>
      <div className="page-heading input-hero">
        <div>
          <h1 ref={headingRef} tabIndex={-1} className="brand brand-hero">
            antagonist<span>.</span>
          </h1>
          <p className="input-explainer">
            Antagonist checks the numbers behind economic arguments. Paste one
            person’s claim or a whole discussion: it pulls out each factual
            statement, keeps opinions and reasoning apart, tests every fact
            against published FRED data and shows the evidence behind each
            verdict.
          </p>
        </div>
      </div>
      <div className="input-grid">
        <section className="panel input-panel">
          <fieldset disabled={busy}>
            <Tabs value={mode} onValueChange={changeMode}>
              <TabsList className="input-tabs">
                <TabsTrigger
                  value="claim"
                  aria-describedby="input-tab-claim-tip"
                >
                  <FileText />
                  Claim
                  <span
                    className="tab-tooltip"
                    id="input-tab-claim-tip"
                    aria-hidden="true"
                  >
                    Check one person’s argument. Each factual claim is verified
                    against FRED data, and any link they draw between claims is
                    shown separately.
                  </span>
                </TabsTrigger>
                <TabsTrigger
                  value="discussion_live"
                  aria-describedby="input-tab-discussion-tip"
                >
                  <MessageSquare />
                  Discussion
                  <span
                    className="tab-tooltip"
                    id="input-tab-discussion-tip"
                    aria-hidden="true"
                  >
                    Analyze a post and its replies. Every contribution keeps its
                    author, and each factual statement gets its own evidence.
                  </span>
                </TabsTrigger>
              </TabsList>
              {stepper}
              <TabsContent value="discussion">
                <label className="field-label" htmlFor="discussion">
                  Discussion text
                </label>
                <textarea
                  id="discussion"
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  maxLength={15000}
                />
              </TabsContent>
              <TabsContent value="claim">
                {mode === 'claim' && storageReady && (
                  <SingleClaimInput
                    text={liveText}
                    referenceDate={liveReferenceDate}
                    onReferenceDate={setLiveReferenceDate}
                    onChange={setLiveText}
                    onSubmit={(claim) => void submitLiveClaim(claim)}
                  />
                )}
              </TabsContent>
              <TabsContent value="discussion_live">
                {mode === 'discussion_live' && discussionContent}
              </TabsContent>
            </Tabs>
            {isDemoMode(mode) && (
              <details className="context-options">
                <summary>
                  Question & source <span>optional</span>
                </summary>
                <label className="field-label" htmlFor="question">
                  Central question <span>optional</span>
                </label>
                <input
                  id="question"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  maxLength={500}
                />
                <details className="source-option">
                  <summary>
                    <Link2 size={14} />
                    Add original source URL <span>optional</span>
                  </summary>
                  <label className="sr-only" htmlFor="source-url">
                    Original source URL
                  </label>
                  <input
                    id="source-url"
                    type="url"
                    placeholder="https://…"
                    value={sourceUrl}
                    onChange={(e) => setSourceUrl(e.target.value)}
                    maxLength={2000}
                  />
                  <p className="small-label">
                    Saved as a reference; this demo does not fetch the page.
                  </p>
                </details>
              </details>
            )}
          </fieldset>
          {isDemoMode(mode) &&
            (busy ? (
              <div className="processing" aria-live="polite">
                <div className="row spread">
                  <span>{phaseLabels[phase]}</span>
                  <button className="text-button" onClick={cancel}>
                    Cancel
                  </button>
                </div>
                <Progress
                  value={((phase + 1) / phaseLabels.length) * 100}
                  aria-label="Demo analysis progress"
                />
                <p>Walking through the demo workflow…</p>
              </div>
            ) : (
              <div className="input-bottom">
                <span>{text.length.toLocaleString()} / 15,000 characters</span>
                <button
                  className="primary"
                  disabled={!text.trim()}
                  onClick={run}
                >
                  Analyze discussion
                  <ArrowRight size={17} />
                </button>
              </div>
            ))}
        </section>
      </div>
    </>
  );
}
