import type {
  DiscussionRole,
  DiscussionResult,
} from '@/api/discussion-contracts';
import CaseCoverage from './CaseCoverage';

/** Option A: model prose and computed evidence have distinct visual roles. */
export default function FindingCase({
  role,
  title,
  coverage,
  sources,
  citationLabels,
  onCitation,
}: {
  role: DiscussionRole;
  title: string;
  coverage: NonNullable<DiscussionResult['case_coverage']>;
  sources: DiscussionResult['sources'];
  citationLabels: ReadonlyMap<string, string>;
  onCitation: (id: string) => void;
}) {
  const arbiter = role.role === 'arbiter';
  const complete = role.status === 'completed';
  const prose = [
    ...(role.headline ? [role.headline] : []),
    ...role.summary,
    ...role.conclusion,
  ];
  const citations = [...new Set(prose.flatMap((n) => n.citation_ids))];
  return (
    <section
      className={`panel discussion-role finding-card ${arbiter ? 'finding-lead arbiter' : 'finding-case'}`}
      aria-label={title}
    >
      <div className="finding-card-heading">
        <p className="finding-eyebrow">{title}</p>
        {!arbiter && (
          <span className="fact-pill">
            {role.model === 'deterministic-coverage'
              ? 'Unassigned side'
              : 'Participant case'}
          </span>
        )}
      </div>
      {!complete ? (
        <>
          <h2>
            {arbiter
              ? 'The comparison is not available yet.'
              : 'This case is not available yet.'}
          </h2>
          <p className="finding-copy">
            {role.status === 'pending'
              ? 'The report has not finished. Your evidence remains available.'
              : 'The report could not be generated. Completed factual checks remain available in Claims & evidence.'}
          </p>
        </>
      ) : (
        <>
          {role.headline && (
            <h2 className="finding-title">{role.headline.text}</h2>
          )}
          {!arbiter && !role.headline && (
            <h2 className="finding-title">{title}</h2>
          )}
          {role.summary.map((n, i) => (
            <p className="finding-copy" key={`summary-${i}`}>
              {n.text}
            </p>
          ))}
          {!arbiter && (
            <p className="finding-eyebrow finding-section-label">
              What the evidence supports
            </p>
          )}
          {role.conclusion.map((n, i) => (
            <p className="finding-copy" key={`conclusion-${i}`}>
              {n.text}
            </p>
          ))}
        </>
      )}
      <CaseCoverage
        coverage={coverage}
        side={role.role}
        sources={sources}
        onCitation={onCitation}
        compact
      />
      <details className="finding-details">
        <summary>
          {arbiter ? 'View the evidence and its limits' : 'View cited evidence'}
        </summary>
        <p className="small-label">
          This explanation is generated from the recorded evidence. It does not
          change factual results.
        </p>
        <div className="citation-row">
          {citations.map((id) => (
            <button
              type="button"
              className="id-link"
              key={id}
              onClick={() => onCitation(id)}
            >
              {citationLabels.get(id) ?? 'Cited evidence'}
            </button>
          ))}
        </div>
        <details className="live-disclosure finding-provenance">
          <summary>Report details</summary>
          <p>
            {role.model ?? 'Not generated'} ·{' '}
            {role.prompt_version ?? 'No prompt recorded'}
          </p>
          <p>Evidence revision: {role.evidence_revision ?? 'Not attached'}</p>
          <p>
            Automated acceptance is not a complete review of the report’s
            meaning.
          </p>
          {role.error_code && <p>Service outcome: {role.error_code}</p>}
        </details>
      </details>
    </section>
  );
}
