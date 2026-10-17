'use client';
/* oxlint-disable nextjs/no-img-element -- Uploaded screenshot previews are local blob URLs, not remote images for a server optimizer. */
import { Progress } from '@/components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { demoQuestion, demoText } from '@/demo/analysis';
import SingleClaimInput from '@/features/input/SingleClaimInput';
import {
  ArrowRight,
  FileText,
  ImageIcon,
  Link2,
  MessageSquare,
  RotateCcw,
} from 'lucide-react';

import type { WorkspaceState } from '@/state/use-workspace';

export default function InputScreen({
  workspace,
}: {
  workspace: WorkspaceState;
}) {
  const {
    text,
    setText,
    question,
    setQuestion,
    sourceUrl,
    setSourceUrl,
    mode,
    setMode,
    busy,
    phase,
    setError,
    image,
    imageName,
    liveText,
    setLiveText,
    setLiveAnalysis,
    liveContext,
    setLiveContext,
    setLiveIncluded,
    headingRef,
    go,
    run,
    cancel,
    changeMode,
    upload,
    phaseLabels,
  } = workspace;

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">A new investigation</p>
          <h1 ref={headingRef} tabIndex={-1}>
            What’s the claim?
          </h1>
          <p>One question. Every side of the evidence.</p>
        </div>
      </div>
      <div className="input-grid">
        <section className="panel input-panel">
          <div className="panel-title">
            <span className="small-label">
              {mode === 'claim'
                ? 'Check one claim against source evidence.'
                : 'Illustrative demo · try a discussion or screenshot transcript.'}
            </span>
            {mode !== 'claim' && (
              <button
                className="text-button"
                disabled={busy}
                onClick={() => {
                  setMode('discussion');
                  setText(demoText);
                  setQuestion(demoQuestion);
                  setSourceUrl('');
                  setError('');
                }}
              >
                <RotateCcw size={14} />
                Load example
              </button>
            )}
          </div>
          <fieldset disabled={busy}>
            <Tabs value={mode} onValueChange={changeMode}>
              <TabsList className="input-tabs">
                <TabsTrigger value="discussion">
                  <MessageSquare />
                  Discussion · Demo
                </TabsTrigger>
                <TabsTrigger value="claim">
                  <FileText />
                  Single claim
                </TabsTrigger>
                <TabsTrigger value="image">
                  <ImageIcon />
                  Screenshot · Demo
                </TabsTrigger>
              </TabsList>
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
                {mode === 'claim' && (
                  <SingleClaimInput
                    text={liveText}
                    onChange={(value) => {
                      setLiveText(value);
                      setLiveAnalysis(null);
                    }}
                    onStart={() => setLiveAnalysis(null)}
                    onResult={(response) => {
                      setLiveAnalysis(response);
                      setLiveContext((current) => ({
                        ...current,
                        originalText: response.submitted_text,
                      }));
                      setLiveIncluded(true);
                      go(1);
                    }}
                  />
                )}
              </TabsContent>
              <TabsContent value="image">
                <label className="upload-box" htmlFor="screenshot">
                  <ImageIcon size={25} />
                  <strong>{imageName || 'Choose a screenshot'}</strong>
                  <span>
                    PNG, JPEG or WebP · up to 5 MB · stays in this page
                  </span>
                  <input
                    id="screenshot"
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={(e) => upload(e.target.files?.[0])}
                  />
                </label>
                {image && (
                  <img
                    className="screenshot-preview"
                    src={image}
                    alt="Uploaded discussion for transcription"
                  />
                )}
                <p className="demo-note">
                  Manual transcription in this prototype. Paste the visible text
                  below and correct any numbers before analyzing; automatic OCR
                  is not connected.
                </p>
                <label className="field-label" htmlFor="transcript">
                  Screenshot transcript
                </label>
                <textarea
                  id="transcript"
                  placeholder="Paste or type the text from the screenshot…"
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  maxLength={15000}
                />
              </TabsContent>
            </Tabs>
            {mode === 'claim' && (
              <details className="context-options">
                <summary>
                  Question &amp; source <span>optional</span>
                </summary>
                <label className="field-label" htmlFor="live-question">
                  Central question <span>optional</span>
                </label>
                <input
                  id="live-question"
                  value={liveContext.question}
                  maxLength={500}
                  onChange={(event) =>
                    setLiveContext((current) => ({
                      ...current,
                      question: event.target.value,
                    }))
                  }
                />
                <p className="small-label">
                  Organizes the review and Perspectives. Verification checks the
                  claim itself.
                </p>
                <details className="source-option">
                  <summary>
                    <Link2 size={14} /> Add original source URL{' '}
                    <span>optional</span>
                  </summary>
                  <label className="sr-only" htmlFor="live-source-url">
                    Original source URL
                  </label>
                  <input
                    id="live-source-url"
                    type="url"
                    placeholder="https://…"
                    value={liveContext.sourceUrl}
                    maxLength={2000}
                    onChange={(event) =>
                      setLiveContext((current) => ({
                        ...current,
                        sourceUrl: event.target.value,
                      }))
                    }
                  />
                  <p className="small-label">
                    Saved as your reference. The source page is not fetched or
                    verified.
                  </p>
                </details>
              </details>
            )}
            {mode !== 'claim' && (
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
          {mode !== 'claim' &&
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
