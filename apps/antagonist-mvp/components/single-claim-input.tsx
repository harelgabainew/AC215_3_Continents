'use client';

import { useEffect, useRef, useState } from 'react';
import { ArrowRight, RotateCcw } from 'lucide-react';
import {
  checkReadiness,
  isAbortError,
  LIVE_EXAMPLE,
  MAX_CLAIM_LENGTH,
  submitSingleClaim,
} from '@/lib/live-api';
import type { LiveAnalysis } from '@/lib/live-analysis';

type Submission =
  | { kind: 'idle' | 'loading' | 'cancelled' }
  | { kind: 'failed'; message: string };
type Connection =
  | { kind: 'checking' }
  | { kind: 'ready' }
  | { kind: 'unavailable'; message: string };

interface SingleClaimInputProps {
  text: string;
  onChange: (text: string) => void;
  onStart: () => void;
  onResult: (response: LiveAnalysis) => void;
}

/** Keeps live requests separate from the existing demo's Analysis state. */
export default function SingleClaimInput({
  text,
  onChange,
  onStart,
  onResult,
}: SingleClaimInputProps) {
  const [submission, setSubmission] = useState<Submission>({ kind: 'idle' });
  const [connection, setConnection] = useState<Connection>({
    kind: 'checking',
  });
  const [retry, setRetry] = useState(0);
  const active = useRef<AbortController | null>(null);
  const busy = submission.kind === 'loading';
  const canSubmit = !busy && !!text.trim() && text.length <= MAX_CLAIM_LENGTH;

  useEffect(() => {
    const controller = new AbortController();
    checkReadiness(controller.signal).then(
      () => {
        if (!controller.signal.aborted) setConnection({ kind: 'ready' });
      },
      (error: unknown) => {
        if (!controller.signal.aborted)
          setConnection({
            kind: 'unavailable',
            message:
              error instanceof Error
                ? error.message
                : 'The service could not be reached.',
          });
      },
    );
    return () => controller.abort();
  }, [retry]);

  useEffect(() => () => active.current?.abort(), []);

  function updateText(value: string) {
    active.current?.abort();
    onChange(value);
    setSubmission({ kind: 'idle' });
  }

  async function submit() {
    if (!canSubmit) return;
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    onStart();
    setSubmission({ kind: 'loading' });
    try {
      const response = await submitSingleClaim(text, controller.signal);
      if (!controller.signal.aborted && active.current === controller) {
        setSubmission({ kind: 'idle' });
        setConnection({ kind: 'ready' });
        onResult(response);
      }
    } catch (error) {
      if (
        controller.signal.aborted ||
        isAbortError(error) ||
        active.current !== controller
      )
        return;
      setSubmission({
        kind: 'failed',
        message:
          error instanceof Error
            ? error.message
            : 'The claim could not be submitted. Please retry.',
      });
    }
  }

  function cancel() {
    active.current?.abort();
    setSubmission({ kind: 'cancelled' });
  }

  return (
    <div className="live-claim">
      <div className="live-connection row spread">
        <output className="small-label">
          {connection.kind === 'checking'
            ? 'Checking live analysis…'
            : connection.kind === 'ready'
              ? 'Live analysis ready'
              : connection.message}
        </output>
        {connection.kind === 'unavailable' && (
          <button
            type="button"
            className="text-button"
            disabled={busy}
            onClick={() => {
              setConnection({ kind: 'checking' });
              setRetry((value) => value + 1);
            }}
          >
            Retry connection
          </button>
        )}
      </div>
      <div className="row spread">
        <label className="field-label" htmlFor="live-claim">
          Economic claim
        </label>
        <button
          type="button"
          className="text-button"
          disabled={busy}
          onClick={() => updateText(LIVE_EXAMPLE)}
        >
          <RotateCcw size={14} /> Load example
        </button>
      </div>
      <textarea
        id="live-claim"
        value={text}
        onChange={(event) => updateText(event.target.value)}
        maxLength={MAX_CLAIM_LENGTH}
        disabled={busy}
        aria-describedby="live-claim-help live-claim-count"
        onKeyDown={(event) => {
          if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
            event.preventDefault();
            void submit();
          }
        }}
      />
      <p id="live-claim-help" className="demo-note">
        Submit one economic claim with explicit dates to review its verdict and
        source evidence. Unclear claims may need clarification before they can
        be checked.
      </p>
      <div className="input-bottom">
        <span id="live-claim-count">
          {text.length.toLocaleString()} / 8,000 characters
        </span>
        {busy ? (
          <button type="button" className="secondary" onClick={cancel}>
            Cancel request
          </button>
        ) : (
          <button
            type="button"
            className="primary"
            disabled={!canSubmit}
            onClick={() => void submit()}
          >
            Analyze claim <ArrowRight size={17} />
          </button>
        )}
      </div>
      <div aria-live="polite" aria-atomic="true">
        {busy && <p className="live-request-status">Analyzing claim…</p>}
        {submission.kind === 'cancelled' && (
          <p className="live-request-status">Request cancelled.</p>
        )}
      </div>
      {submission.kind === 'failed' && (
        <div className="notice" role="alert">
          <strong>Analysis could not be received.</strong>
          <p>{submission.message}</p>
          <p>This is a request failure, not a verdict on your claim.</p>
        </div>
      )}
    </div>
  );
}
