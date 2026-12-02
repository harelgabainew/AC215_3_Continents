import type { EvidenceView, PreparedCheckDisplay } from './preparation-view';
import type { SourceRecord } from '@/api/discussion-contracts';
import {
  contributionGaps,
  evidenceCoverage,
  statementChecks,
  sourceStatementChecks,
  type CheckStatus,
} from './coverage';

const labels: Record<CheckStatus, string> = {
  supported: 'supported',
  refuted: 'refuted',
  insufficient: 'insufficient evidence',
  clarification: 'need clarification',
  skipped: 'outside numerical verification',
  unavailable: 'unavailable',
  unattributed: 'attribution unresolved',
  not_checked: 'not checked',
};

export default function EvidenceCoverage(
  props:
    | {
        response: EvidenceView;
        sources?: never;
        preparedChecks?: Record<string, PreparedCheckDisplay>;
      }
    | {
        response?: never;
        sources: SourceRecord[];
        hasMainPost?: boolean;
        preparedChecks?: never;
      },
) {
  const { response, sources } = props;
  const checks = sources
    ? sources.flatMap(sourceStatementChecks)
    : statementChecks(response).map((check) => {
        const display = props.preparedChecks?.[check.statement.id];
        return display && !check.fact
          ? { ...check, status: display.status }
          : check;
      });
  const { total, numerical, counts } = evidenceCoverage(checks);
  const label = sources ? 'Evidence coverage' : 'At a glance';
  const progress = `${numerical} of ${total} extracted ${total === 1 ? 'statement' : 'statements'} ${numerical === 1 ? 'has' : 'have'} a completed numerical check.`;
  const allSupported = total > 0 && counts.supported === total;
  const heading = sources
    ? total
      ? progress
      : 'No extracted statements are available.'
    : !total
      ? 'No extracted statements to check.'
      : allSupported
        ? total === 1
          ? 'The factual claim is supported.'
          : total === 2
            ? 'Both factual claims are supported.'
            : 'All extracted factual claims are supported.'
        : counts.refuted
          ? `${counts.refuted === 1 ? 'One factual claim is' : `${counts.refuted} factual claims are`} refuted.`
          : counts.clarification
            ? 'Some claims still need clarification.'
            : 'Some factual checks remain unresolved.';
  // Analysis gaps only: low classifier confidence alone leaves nothing missing.
  const incomplete =
    sources?.filter((source) => {
      const gaps = contributionGaps(source);
      return gaps.incomplete || gaps.unavailable > 0;
    }).length ?? 0;
  const withoutStatements =
    sources?.filter(
      (source) =>
        (source.status === 'completed' || source.status === 'partial') &&
        !contributionGaps(source).incomplete &&
        !sourceStatementChecks(source).length &&
        (!source.analysis?.argument ||
          ['complete', 'no_claims'].includes(source.analysis.argument.status)),
    ).length ?? 0;
  return (
    <section className="evidence-coverage" aria-label={label}>
      <p className="coverage-label">{label}</p>
      <h2>{heading}</h2>
      <p>
        {sources
          ? `${sources.length} contributions${props.hasMainPost === false ? '' : `: the main post and ${Math.max(0, sources.length - 1)} comments`}. Counts refer to extracted statements, not whole comments.`
          : `${progress}${response.argument?.links.length ? ' This does not establish the asserted relationship.' : ''}`}
      </p>
      {!!incomplete && (
        <p>
          {incomplete}{' '}
          {incomplete === 1 ? 'contribution is' : 'contributions are'} not fully
          analyzed. Missing checks are not verdicts.
        </p>
      )}
      {!!withoutStatements && (
        <p>
          {withoutStatements}{' '}
          {withoutStatements === 1
            ? 'completed contribution has'
            : 'completed contributions have'}{' '}
          no extracted factual statements.
        </p>
      )}
      {!sources &&
        response.argument &&
        response.argument.status === 'partial' && (
          <p>
            Some wording needs review. See the original argument and its
            extraction status.
          </p>
        )}
      {!!total && (
        <ul className="coverage-counts" aria-label="Statement outcomes">
          {(Object.keys(counts) as CheckStatus[])
            .filter((key) => counts[key] > 0)
            .map((key) => (
              <li key={key}>
                <strong>{counts[key]}</strong> {labels[key]}
              </li>
            ))}
        </ul>
      )}
    </section>
  );
}
