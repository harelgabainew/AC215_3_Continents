import type { DiscussionResult } from '@/api/discussion-contracts';

export default function CaseCoverage({
  coverage,
  side,
  sources,
  onCitation,
  compact = false,
  counts = true,
}: {
  coverage: NonNullable<DiscussionResult['case_coverage']>;
  side: 'support' | 'oppose' | 'arbiter';
  sources: DiscussionResult['sources'];
  onCitation: (id: string) => void;
  compact?: boolean;
  /** The arbiter's check pills; off where the counts are already shown. */
  counts?: boolean;
}) {
  const group = side === 'arbiter' ? 'discussion' : side;
  const metric = (name: string) =>
    coverage.metrics.find((m) => m.id === `${group}.${name}`);
  const count = (name: string) => metric(name)?.numerator ?? 0;
  const checks = metric('checks.SUPPORTED')?.denominator ?? 0;
  const people = coverage.memberships.filter(
    (m) => side === 'arbiter' || m.sides?.some((s) => s === side),
  );
  return (
    <div className="case-coverage">
      {counts && (!compact || side === 'arbiter') && (
        <div className="case-check-summary" aria-label="Factual check coverage">
          <span className="fact-pill">
            {count('checks.SUPPORTED')} supported
          </span>
          <span className="fact-pill">{count('checks.REFUTED')} refuted</span>
          <span className="fact-pill">
            {count('checks.INSUFFICIENT_EVIDENCE') + count('checks.unexecuted')}{' '}
            unresolved
          </span>
        </div>
      )}
      <details className="live-disclosure input-option">
        <summary>
          {side === 'arbiter'
            ? 'Discussion coverage'
            : 'Contributions to this case'}
        </summary>
        <p className="review-note">
          {people.length}{' '}
          {people.length === 1 ? 'contribution' : 'contributions'} · {checks}{' '}
          factual checks · {count('checks.withheld')} attribution withheld
        </p>
        {compact && side !== 'arbiter' && (
          <p className="review-note">
            {count('checks.SUPPORTED')} supported · {count('checks.REFUTED')}{' '}
            refuted ·{' '}
            {count('checks.INSUFFICIENT_EVIDENCE') + count('checks.unexecuted')}{' '}
            unresolved checks
          </p>
        )}
        <p className="review-note">
          Among {metric('tone.flagged')?.denominator ?? 0} comments:{' '}
          {count('tone.flagged')} flagged for inflammatory language ·{' '}
          {count('tone.unknown')} tone unknown
          {' · '}
          {count('content.opinion')} include opinion.
        </p>
        <p className="review-note">
          {count('statistical_context')} of{' '}
          {metric('statistical_context')?.denominator ?? 0} relationships have
          recorded statistical context. Untested relationships do not establish
          absence of association.
        </p>
        {side !== 'arbiter' && !people.length && (
          <p>No clear participant position was assigned to this side.</p>
        )}
        <p className="review-note">
          Counts describe this submitted discussion, not public opinion or a
          vote on truth. Content labels overlap. Mixed contributions may appear
          on both sides. Original-post evidence is included in contributions and
          checks, but excluded from comment tone counts.
        </p>
        {people.map((m) => {
          const source = sources.find((s) => s.source.id === m.source_id);
          return (
            <div key={m.source_id} className="review-section">
              <button
                className="text-button"
                onClick={() => onCitation(`source:${m.source_id}`)}
              >
                {source?.source.author ?? m.source_id}
                {m.is_main_post ? ' · original post' : ''}
              </button>
              <p>
                {m.stance} · {m.reason}
              </p>
              <p>{source?.source.text}</p>
            </div>
          );
        })}
      </details>
    </div>
  );
}
