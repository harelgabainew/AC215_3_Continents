import type { ApiFailure, FailureKind } from '../api/client';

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

const FAILURE_TITLES: Record<FailureKind, string> = {
  validation: 'That claim couldn’t be submitted.',
  unsupported: 'That isn’t supported yet.',
  not_ready: 'Analysis isn’t available right now.',
  http: 'Something went wrong on the server.',
  network: 'Couldn’t reach the analysis service.',
  invalid_response: 'The server sent an unexpected response.',
};

const FAILURE_HINTS: Partial<Record<FailureKind, string>> = {
  not_ready: 'This is a system state, not a verdict on your claim.',
  network: 'Check that the API is running, then try again. This is not a verdict on your claim.',
  http: 'This is not a verdict on your claim.',
  invalid_response: 'This is not a verdict on your claim.',
};

interface FailureNoticeProps {
  failure: ApiFailure;
}

/**
 * Operational and request failures. Each kind reads differently, and none is ever shown
 * as a verdict (REQ-VER-005, REQ-API-003).
 */
export function FailureNotice({ failure }: FailureNoticeProps) {
  const meta = [failure.status ? `HTTP ${failure.status}` : null, failure.code].filter(Boolean).join(' · ');
  return (
    <div role="alert" className={`notice ${failure.kind === 'validation' ? '' : 'error'}`}>
      <span className="notice-symbol" aria-hidden="true">
        !
      </span>
      <div>
        <strong>{FAILURE_TITLES[failure.kind]}</strong>
        <p>{failure.message}</p>
        {FAILURE_HINTS[failure.kind] && <p>{FAILURE_HINTS[failure.kind]}</p>}
        {meta && <p className="small-label">{meta}</p>}
      </div>
    </div>
  );
}
