interface ProcessingProps {
  onCancel: () => void;
}

/** Loading state while a request is in flight. No scripted stage messages: the API doesn't report stages. */
export function Processing({ onCancel }: ProcessingProps) {
  return (
    <div className="processing" aria-live="polite">
      <div className="row spread">
        <span>Analyzing claim…</span>
        <button type="button" className="text-button" onClick={onCancel}>
          Cancel
        </button>
      </div>
      <div className="progress-track" role="progressbar" aria-label="Analysis in progress" />
      <p>Retrieving candidate series, interpreting the claim, and checking the observations.</p>
    </div>
  );
}
