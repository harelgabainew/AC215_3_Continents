import { preparedCheckDisplay, type Preparation } from './preparation-view';

/** Explain missing checks without turning preparation into numerical evidence. */
export default function PreparationSummary({
  preparation: p,
  analyzed = false,
}: {
  preparation: Preparation;
  analyzed?: boolean;
}) {
  const pending = (p.predicates ?? []).filter(
    (c) => !analyzed || c.status !== 'ready',
  );
  return (
    <div className="preparation-summary">
      {p.status === 'not_verifiable' && (
        <p className="small-label">
          No independently testable numerical claim was identified. This
          contribution is not labeled false.
        </p>
      )}
      {p.status === 'failed' && !pending.length && (
        <p className="small-label">
          The system could not prepare this contribution for checking. No
          factual verdict is available.
        </p>
      )}
      {pending.length > 0 && (
        <ul className="discussion-checks review-cards">
          {pending.map((c) => {
            const display = preparedCheckDisplay(p, c.id);
            return (
              <li className="review-card" key={c.id}>
                <div className="review-card-head">
                  <span className="source-id-tag">{c.id}</span>
                  <span className="verdict insufficient">{display.label}</span>
                </div>
                <p className="review-card-text">{c.evidence.text}</p>
                <p className="small-label">{display.reason}</p>
              </li>
            );
          })}
        </ul>
      )}
      {!!p.issues?.length && (
        <details className="live-disclosure input-option">
          <summary>Why this check is unavailable</summary>
          {p.issues.map((issue, i) => (
            <p key={i}>{issue.message}</p>
          ))}
        </details>
      )}
    </div>
  );
}
