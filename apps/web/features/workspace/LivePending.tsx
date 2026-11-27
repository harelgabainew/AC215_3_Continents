'use client';
import type { ReactNode, RefObject } from 'react';
import { ArrowLeft, Quote, RotateCcw } from 'lucide-react';
import type { LiveRequest } from '@/state/use-workspace';

/**
 * Claims & evidence while a Single claim request is in flight or has failed.
 * The service returns the whole result at once, so the bar is indeterminate,
 * and the number of claims is unknown until it arrives: one placeholder card
 * signals waiting without implying a count.
 */
export default function LivePending({
  request,
  headingRef,
  onCancel,
  onRetry,
  stepper,
}: {
  request: LiveRequest;
  headingRef: RefObject<HTMLHeadingElement | null>;
  onCancel: () => void;
  onRetry: (text: string) => void;
  stepper?: ReactNode;
}) {
  const loading = request.kind === 'loading';
  const failed = request.kind === 'failed';
  return (
    <div className="argument-workspace live-pending" aria-busy={loading}>
      <div className="page-heading">
        <div>
          <h1 ref={headingRef} tabIndex={-1}>
            {failed ? 'The analysis did not finish' : 'Checking the evidence…'}
          </h1>
        </div>
      </div>
      {stepper}
      {request.kind !== 'idle' && (
        <section className="panel argument-parent source-card is-main">
          <div className="source-card-head">
            <span className="source-avatar is-main" aria-hidden="true">
              <Quote size={14} />
            </span>
            <div className="source-card-who">
              <p className="source-card-label">One person&apos;s argument</p>
            </div>
          </div>
          <blockquote>{request.text}</blockquote>
          {loading && (
            <div className="pending-progress">
              <span className="pending-progress-label">
                Extracting claims and checking them against source data…
              </span>
              {/* No value: the service reports no intermediate progress. */}
              <progress className="sr-only" aria-label="Analyzing claim" />
              <span className="pending-bar" aria-hidden="true">
                <span />
              </span>
            </div>
          )}
        </section>
      )}
      {loading && (
        <div className="argument-claims" aria-hidden="true">
          <article className="claim-review source-card claim-placeholder">
            <div className="source-card-head">
              <span className="source-avatar placeholder-block" />
              <span className="placeholder-line" style={{ width: '62%' }} />
              <span className="placeholder-pill" />
            </div>
            <span className="placeholder-line" style={{ width: '78%' }} />
            <span className="placeholder-line" style={{ width: '46%' }} />
            <p className="placeholder-note">Waiting for results to arrive</p>
          </article>
        </div>
      )}
      {failed && (
        <div className="notice" role="alert">
          <strong>Analysis could not be received.</strong>
          <p>{request.message}</p>
          <p>This is a request failure, not a verdict on your claim.</p>
        </div>
      )}
      <div className="argument-perspectives input-bottom pending-actions">
        <button type="button" className="text-button" onClick={onCancel}>
          <ArrowLeft size={15} />
          {loading ? 'Cancel request' : 'Back to your input'}
        </button>
        {failed && (
          <button
            type="button"
            className="primary"
            onClick={() => onRetry(request.text)}
          >
            <RotateCcw size={15} /> Try again
          </button>
        )}
      </div>
    </div>
  );
}
