'use client';
import type { ReactNode, RefObject } from 'react';
import { ArrowLeft, Quote, RotateCcw } from 'lucide-react';
import type { LiveRequest } from '@/state/use-workspace';
import ClaimCheckpoint from './checkpoint/ClaimCheckpoint';

/**
 * Claims & evidence while a Single claim request is in flight or has failed.
 * While loading, the claim-screening scene shows the submitted claim and an
 * honest status line; the service returns the whole result at once, so there
 * is no progress to report. A failed request shows the claim and the error.
 */
export default function LivePending({
  request,
  headingRef,
  onCancel,
  onRetry,
  stepper,
  status,
}: {
  request: LiveRequest;
  headingRef: RefObject<HTMLHeadingElement | null>;
  onCancel: () => void;
  onRetry: (text: string) => void;
  stepper?: ReactNode;
  /** Server-reported state, when one exists; defaults to "Analyzing your claim". */
  status?: string;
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
      {loading && (
        // Keyed by claim so a new submission restarts the scene from its entrance.
        <ClaimCheckpoint
          key={request.text}
          claim={request.text}
          status={status}
        />
      )}
      {failed && (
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
        </section>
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
