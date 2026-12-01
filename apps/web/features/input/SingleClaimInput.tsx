'use client';

import { LIVE_EXAMPLE, MAX_CLAIM_LENGTH } from '@/api/client';
import StatusBadge from '@/features/input/StatusBadge';
import { ArrowRight, Quote, RotateCcw } from 'lucide-react';
import type { ClaimConnection } from '@/state/use-claim-readiness';
import { useRef } from 'react';

type SingleClaimInputProps = {
  text: string;
  onChange: (text: string) => void;
  /** Starts the request; the workspace owns it and shows its progress. */
  onSubmit: (text: string) => void;
  referenceDate: string;
  onReferenceDate: (value: string) => void;
} & (
  | { preparation: true; connection?: never; onRetryConnection?: never }
  | {
      preparation?: false;
      connection: ClaimConnection;
      onRetryConnection: () => void;
    }
);

/** Keeps live requests separate from the existing demo's Analysis state. */
export default function SingleClaimInput({
  text,
  onChange,
  onSubmit,
  referenceDate,
  onReferenceDate,
  preparation = false,
  connection = { kind: 'ready' },
  onRetryConnection,
}: SingleClaimInputProps) {
  const textarea = useRef<HTMLTextAreaElement>(null);
  const canSubmit = !!text.trim() && text.length <= MAX_CLAIM_LENGTH;

  function updateText(value: string) {
    onChange(value);
  }

  function submit() {
    if (canSubmit) onSubmit(text);
  }

  return (
    <div className="live-claim">
      <div className="live-connection row spread">
        <div className="row status-badges">
          <StatusBadge
            live
            tone={
              connection.kind === 'ready'
                ? 'on'
                : connection.kind === 'unavailable'
                  ? 'off'
                  : undefined
            }
            label={
              connection.kind === 'checking'
                ? 'Checking…'
                : connection.kind === 'ready'
                  ? preparation
                    ? 'Preparation enabled'
                    : 'Analysis ready'
                  : 'Analysis unavailable'
            }
            detail={
              connection.kind === 'checking'
                ? 'Checking live analysis…'
                : connection.kind === 'ready'
                  ? preparation
                    ? 'Interpretation and evidence checks begin after submission.'
                    : 'Live analysis ready'
                  : connection.message
            }
          />
        </div>
        {connection.kind === 'unavailable' && (
          <button
            type="button"
            className="text-button"
            onClick={onRetryConnection}
          >
            Retry connection
          </button>
        )}
      </div>
      <section className="source-card is-main">
        <div className="source-card-head">
          <span className="source-avatar is-main" aria-hidden="true">
            <Quote size={14} />
          </span>
          <div className="source-card-who">
            <label className="source-card-label" htmlFor="live-claim">
              Economic claim
            </label>
          </div>
          <button
            type="button"
            className="text-button source-card-action"
            onClick={() => {
              updateText(LIVE_EXAMPLE);
              textarea.current?.focus();
            }}
          >
            <RotateCcw size={13} /> Load example
          </button>
        </div>
        <textarea
          ref={textarea}
          id="live-claim"
          className="source-text"
          placeholder="Paste one person’s argument…"
          value={text}
          onChange={(event) => updateText(event.target.value)}
          maxLength={MAX_CLAIM_LENGTH}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
              event.preventDefault();
              submit();
            }
          }}
        />
      </section>
      <div className="input-options">
        <details className="live-disclosure input-option">
          <summary>Reference date for a historical claim</summary>
          <div className="input-option-grid">
            <div>
              <label className="field-label" htmlFor="live-reference-date">
                Original claim date (optional)
              </label>
              <input
                id="live-reference-date"
                type="date"
                value={referenceDate}
                onChange={(event) => onReferenceDate(event.target.value)}
              />
            </div>
          </div>
          <p className="demo-note">
            Words such as “today” or “last month” are read from this date in
            your browser’s time zone. Leave it blank to use today. Missing
            observations are never replaced with a nearby date.
          </p>
        </details>
      </div>
      <div className="input-bottom input-submit">
        <button
          type="button"
          className="primary"
          disabled={!canSubmit}
          onClick={submit}
        >
          Analyze claim <ArrowRight size={17} />
        </button>
      </div>
    </div>
  );
}
