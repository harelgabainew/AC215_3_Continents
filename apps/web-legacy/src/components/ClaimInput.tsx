import type { KeyboardEvent } from 'react';

/** Contract limit for AnalyzeRequest.text (SRS REQ-IN-001). The API remains the authority. */
export const MAX_CLAIM_LENGTH = 8000;

interface ClaimInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit?: () => void;
  onLoadExample: () => void;
  disabled?: boolean;
  /** Shown instead of the submit button's normal behavior when submitting isn't available. */
  unavailableReason?: string;
}

export default function ClaimInput({
  value,
  onChange,
  onSubmit,
  onLoadExample,
  disabled = false,
  unavailableReason,
}: ClaimInputProps) {
  const length = value.length;
  const overLimit = length > MAX_CLAIM_LENGTH;
  const canSubmit = !!onSubmit && !disabled && value.trim().length > 0 && !overLimit;

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && (event.ctrlKey || event.metaKey) && canSubmit) {
      event.preventDefault();
      onSubmit?.();
    }
  }

  return (
    <>
      <div className="panel-title">
        <span className="small-label">Compare two observations, or choose a FRED example below.</span>
        <button type="button" className="text-button" onClick={onLoadExample} disabled={disabled}>
          <span aria-hidden="true">↺</span>
          Load example
        </button>
      </div>
      <label className="sr-only" htmlFor="claim">
        Claim
      </label>
      <textarea
        id="claim"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
        disabled={disabled}
        placeholder="e.g. The U.S. unemployment rate increased from May 2024 to June 2024."
        aria-invalid={overLimit}
        aria-describedby="claim-count"
      />
      <div className="input-bottom">
        <span id="claim-count" className={overLimit ? 'over-limit' : undefined}>
          {length.toLocaleString('en-US')} / {MAX_CLAIM_LENGTH.toLocaleString('en-US')} characters
          {overLimit ? ' · too long' : ' · Ctrl/⌘ + Enter to analyze'}
        </span>
        <button
          type="button"
          className="primary"
          onClick={onSubmit}
          disabled={!canSubmit}
          title={!onSubmit ? unavailableReason : undefined}
        >
          Analyze claim
          <span className="arrow" aria-hidden="true">
            →
          </span>
        </button>
      </div>
    </>
  );
}
