'use client';
import type { ReactNode, RefObject } from 'react';
import { ArrowLeft, CircleStop, Quote, RotateCcw } from 'lucide-react';
import type { LiveRequest } from '@/state/use-workspace';
import ClaimCheckpoint from './checkpoint/ClaimCheckpoint';

/**
 * Results while a Single claim request is in flight or has failed.
 * New requests show the submitted claim in the screening scene. Resumed
 * requests show a status heading. A failed request shows the claim and error.
 */
export default function LivePending({
  request,
  headingRef,
  onCancel,
  onRetry,
  stepper,
  status,
  showScreening = true,
  restoring = false,
  cancelling = false,
  cancelFailed = false,
}: {
  request: LiveRequest;
  headingRef: RefObject<HTMLHeadingElement | null>;
  onCancel: () => void;
  onRetry: (text: string) => void;
  stepper?: ReactNode;
  /** Server-reported state, when one exists; defaults to "Analyzing your claim". */
  status?: string;
  showScreening?: boolean;
  restoring?: boolean;
  cancelling?: boolean;
  cancelFailed?: boolean;
}) {
  const loading = request.kind === 'loading';
  const failed = request.kind === 'failed';
  const canCancel = loading && !restoring;
  const loadingTitle =
    !showScreening && status ? `${status}…` : 'Checking the evidence…';
  return (
    <div className="argument-workspace live-pending">
      {stepper}
      <div className="page-heading stage-heading">
        <div>
          <h1 ref={headingRef} tabIndex={-1}>
            {failed ? 'The analysis did not finish' : loadingTitle}
          </h1>
        </div>
      </div>
      {loading &&
        showScreening && (
          // Keyed by claim so a new submission restarts the scene from its entrance.
          <ClaimCheckpoint
            key={request.text}
            claim={request.text}
            status={status}
          />
        )}
      {canCancel && (
        <div className="pending-cancellation">
          <button
            type="button"
            className="cancel-calculations"
            disabled={cancelling}
            onClick={onCancel}
          >
            <CircleStop size={18} aria-hidden="true" />
            {cancelling ? 'Cancelling…' : 'Cancel calculations'}
          </button>
          <span aria-live="polite">
            {cancelling && 'Waiting for cancellation confirmation'}
          </span>
          {cancelFailed && (
            <p role="alert" className="pending-cancellation-error">
              Couldn’t confirm cancellation. Try again.
            </p>
          )}
        </div>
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
      {!canCancel && (
        <div className="argument-perspectives input-bottom pending-actions">
          <button type="button" className="text-button" onClick={onCancel}>
            <ArrowLeft size={15} aria-hidden="true" /> Back to your input
          </button>
          {failed && (
            <button
              type="button"
              className="primary"
              onClick={() => onRetry(request.text)}
            >
              <RotateCcw size={15} aria-hidden="true" /> Try again
            </button>
          )}
        </div>
      )}
    </div>
  );
}
