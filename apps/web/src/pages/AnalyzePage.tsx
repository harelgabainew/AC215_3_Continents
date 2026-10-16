import { useEffect, useRef, useState } from 'react';
import { isAbortError, type AnalyzeOutcome, type ApiFailure } from '../api/client';
import { FailureNotice, Processing } from '../components/AnalysisStatus';
import ClaimInput from '../components/ClaimInput';
import ExamplePicker from '../components/ExamplePicker';
import ClaimResultCard from '../components/ClaimResultCard';
import type { AnalysisResponse } from '../types/analysis';

type Phase =
  | { kind: 'idle' }
  | { kind: 'loading' }
  | { kind: 'done'; response: AnalysisResponse }
  | { kind: 'failed'; failure: ApiFailure };

interface AnalyzePageProps {
  /** Performs one analysis. Absent when analysis isn't available in this build/mode. */
  analyze?: (text: string, signal: AbortSignal) => Promise<AnalyzeOutcome>;
  exampleText: string;
  /** Fixture mode: keep the textarea in sync with the selected scenario's claim. */
  followExample?: boolean;
  unavailableReason?: string;
  onFailure?: (failure: ApiFailure) => void;
}

/**
 * The single MS2 page: one claim in, one sourced result (or honest failure) out.
 * The input stays editable after a result, so a reworded claim can be checked again.
 */
export default function AnalyzePage({
  analyze,
  exampleText,
  followExample = false,
  unavailableReason,
  onFailure,
}: AnalyzePageProps) {
  const [text, setText] = useState(followExample ? exampleText : '');
  const [phase, setPhase] = useState<Phase>({ kind: 'idle' });
  const controller = useRef<AbortController | null>(null);
  const resultHeading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (followExample) setText(exampleText);
  }, [followExample, exampleText]);

  useEffect(() => {
    if (phase.kind !== 'done') return;
    const heading = resultHeading.current;
    if (!heading) return;
    heading.focus({ preventScroll: true });
    const reduceMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    heading.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'center' });
  }, [phase]);

  useEffect(() => () => controller.current?.abort(), []);

  async function submit() {
    if (!analyze) return;
    controller.current?.abort();
    const current = new AbortController();
    controller.current = current;
    setPhase({ kind: 'loading' });
    try {
      const outcome = await analyze(text, current.signal);
      if (current.signal.aborted) return;
      if (outcome.ok) {
        setPhase({ kind: 'done', response: outcome.response });
      } else {
        setPhase({ kind: 'failed', failure: outcome.failure });
        onFailure?.(outcome.failure);
      }
    } catch (error) {
      if (isAbortError(error)) return;
      throw error;
    }
  }

  function cancel() {
    controller.current?.abort();
    setPhase({ kind: 'idle' });
  }

  const busy = phase.kind === 'loading';

  return (
    <>
      <div className="page-heading">
        <p className="eyebrow">A new investigation</p>
        <h1>What’s the claim?</h1>
        <p>One claim. Checked against the data.</p>
      </div>

      <div className="input-grid">
        <section className="panel input-panel" aria-label="Claim input">
          <ClaimInput
            value={text}
            onChange={setText}
            onSubmit={analyze ? submit : undefined}
            onLoadExample={() => setText(exampleText)}
            disabled={busy}
            unavailableReason={unavailableReason}
          />
          {!followExample && <ExamplePicker onSelect={setText} disabled={busy} />}
          {busy && <Processing onCancel={cancel} />}
          {!analyze && unavailableReason && (
            <div className="notice">
              <span className="notice-symbol" aria-hidden="true">
                ○
              </span>
              <div>
                <strong>Analysis is not connected.</strong>
                <p>{unavailableReason}</p>
              </div>
            </div>
          )}
          {phase.kind === 'failed' && <FailureNotice failure={phase.failure} />}
        </section>
      </div>

      {phase.kind === 'done' && (
        <section className="result" aria-label="Result" aria-live="polite">
          <div className="result-divider">Result</div>
          {phase.response.warnings.map((warning) => (
            <p key={warning} className="small-label" style={{ marginTop: 12 }}>
              {warning}
            </p>
          ))}
          {phase.response.claim_results.length ? (
            phase.response.claim_results.map((result, i) => (
              <ClaimResultCard
                key={result.claim.claim_id}
                result={result}
                response={phase.response}
                headingRef={i === 0 ? resultHeading : undefined}
              />
            ))
          ) : (
            <div className="notice">
              <div>
                <strong>No claim results were returned.</strong>
                <p>The analysis finished without any checkable claim.</p>
              </div>
            </div>
          )}
        </section>
      )}
    </>
  );
}
