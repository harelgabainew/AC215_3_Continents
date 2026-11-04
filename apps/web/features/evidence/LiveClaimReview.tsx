import {
  sourceUrl,
  verdictDisplay,
  type LiveAnalysis,
  type Observation,
} from '@/api/contracts';
import { Fragment } from 'react';

const FRED_NOTICE =
  'This product uses the FRED® API but is not endorsed or certified by the Federal Reserve Bank of St. Louis.';
const observationAnchor = (id: string) =>
  `live-observation-${encodeURIComponent(id)}`;
const fieldLabels: Record<string, string> = {
  interpretation: 'claim wording',
  series_id: 'economic measure',
  metric: 'economic measure',
  period_a: 'starting date',
  period_b: 'ending date',
  aggregation: 'comparison basis',
  claimed_quantity_unit: 'unit of the claimed change',
  retrieval_candidate: 'source series',
};

function Metadata({ rows }: { rows: [string, string | null | undefined][] }) {
  return (
    <dl className="metadata live-metadata">
      {rows
        .filter(([, value]) => value != null && value !== '')
        .map(([label, value]) => (
          <Fragment key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </Fragment>
        ))}
    </dl>
  );
}

function ObservationSource({ observation }: { observation: Observation }) {
  const href = sourceUrl(observation.source_url);
  return href ? (
    <a href={href} target="_blank" rel="noreferrer">
      {observation.provider} ↗
    </a>
  ) : (
    <span>{observation.provider}</span>
  );
}

/** Displays the validated API response. No fixture matching, arithmetic or inferred verdicts. */
export default function LiveClaimReview({
  response,
  selectedResult,
}: {
  response: LiveAnalysis;
  selectedResult?: LiveAnalysis['claim_results'][number];
}) {
  const result = selectedResult ?? response.claim_results[0];
  const { claim, observations, calculation, selected_series: series } = result;
  const verdict = verdictDisplay(result);
  const isFred = /\bFRED\b/i.test(
    [
      series?.provider,
      ...observations.map((o) => `${o.provider} ${o.source}`),
    ].join(' '),
  );
  const explanation =
    result.explanation || 'The service did not provide an explanation.';
  const reasons = result.reasons.filter(
    (reason) => reason.message !== result.explanation,
  );
  const selectedSource = sourceUrl(series?.source_url);
  const interpreted =
    claim.unresolved_fields.length === 0 && claim.series_id !== null;
  return (
    <article
      className="claim-review live-review"
      aria-labelledby="live-claim-title"
    >
      <div className="claim-review-meta">
        <span className="small-label">
          {selectedResult
            ? `${result.claim.claim_id} · factual check`
            : 'Single claim · live analysis'}
        </span>
        <span className="small-label">{series?.provider}</span>
      </div>
      <h2 id="live-claim-title">
        “{selectedResult ? result.claim.claim_text : response.submitted_text}”
      </h2>
      <div className="claim-conclusion">
        <span className={`verdict ${verdict.tone}`}>
          <span aria-hidden="true">{verdict.symbol}</span>
          {verdict.label}
        </span>
        <p>{explanation}</p>
      </div>
      {reasons.length > 0 && (
        <ul className="live-reasons" aria-label="Reasons">
          {reasons.map((reason, index) => (
            <li key={`${reason.code}-${index}`}>{reason.message}</li>
          ))}
        </ul>
      )}
      {claim.unresolved_fields.length > 0 && (
        <p className="live-clarification">
          Clarify:{' '}
          {claim.unresolved_fields
            .map((field) => fieldLabels[field] || field.replaceAll('_', ' '))
            .join(', ')}
          . Revise the claim and analyze it again.
        </p>
      )}

      <details className="live-disclosure">
        <summary>How the claim was interpreted</summary>
        {!interpreted && (
          <p>
            The service could not fully interpret this claim. Any resolved
            fields are shown below.
          </p>
        )}
        <Metadata
          rows={[
            ['Reference date', response.time_context?.reference_date],
            ['Time zone', response.time_context?.time_zone],
            ['Analyzed at', response.time_context?.analyzed_at],
            ['Measure', series?.title ?? claim.metric],
            ['Series', claim.series_id],
            ['Geography', claim.geography],
            [
              claim.verification_check?.periods.length === 1
                ? 'Observation period'
                : 'Starting period',
              claim.period_a,
            ],
            [
              'Ending period',
              claim.verification_check?.periods.length === 1
                ? null
                : claim.period_b,
            ],
            [
              'Requested periods',
              claim.verification_check?.periods.join(' → '),
            ],
            [
              'Reviewed series',
              claim.verification_check
                ? [
                    ...claim.verification_check.left.series,
                    ...(claim.verification_check.right?.series ?? []),
                  ].join(', ')
                : null,
            ],
            ['Aggregation', claim.aggregation],
            ['Comparison', claim.operator],
            [
              'Comparison basis',
              claim.verification_check
                ? {
                    value: 'Observation against threshold',
                    cross: 'Two economic measures',
                    compare: 'Dated observations',
                    change: 'Change between observations',
                  }[claim.verification_check.kind]
                : interpreted
                  ? claim.comparison_basis === 'year_over_year'
                    ? 'Year-over-year'
                    : 'Point comparison'
                  : null,
            ],
            [
              'Change',
              claim.verification_check
                ? claim.verification_check.kind === 'change'
                  ? {
                      absolute: 'Absolute amount',
                      percent: 'Relative percentage change',
                      pp: 'Percentage points',
                      percent_or_pp:
                        'Relative percent and percentage-point readings',
                    }[claim.verification_check.measure ?? 'absolute']
                  : null
                : interpreted
                  ? claim.transformation === 'relative_percent_change'
                    ? 'Relative percentage change'
                    : 'Absolute change'
                  : null,
            ],
            ['Claimed amount', claim.claimed_quantity],
            [
              'Claimed amount unit',
              claim.verification_check
                ? {
                    absolute: 'As stated in the claim',
                    percent: 'Percent',
                    pp: 'Percentage points',
                    percent_or_pp: 'Percent or percentage points',
                  }[claim.verification_check.measure ?? 'absolute']
                : claim.claimed_quantity_unit,
            ],
            [
              'Rate transformation',
              claim.verification_check?.left.transform === 'yoy'
                ? 'Monthly year-over-year rate'
                : null,
            ],
            ['Units', claim.unit],
          ]}
        />
        {claim.resolved_periods.length > 0 && (
          <ul aria-label="Resolved dates">
            {claim.resolved_periods.map((period, index) => (
              <li key={`${index}-${period.expression}`}>
                {period.expression}: {period.start}
                {period.end !== period.start ? ` to ${period.end}` : ''} (
                {period.granularity.replaceAll('_', ' ')})
              </li>
            ))}
          </ul>
        )}
        {response.time_context && (
          <p className="demo-note">
            Dates are interpreted using the recorded reference date. Weeks start
            on Monday. Evidence uses currently published observations, including
            revisions; unavailable dates are never replaced with the latest
            available value.
          </p>
        )}
      </details>

      <section
        className="evidence-card live-evidence"
        aria-labelledby="live-evidence-title"
      >
        <div className="row spread">
          <h3 id="live-evidence-title">Evidence</h3>
          <span className="small-label">
            {observations.length} observations
          </span>
        </div>
        {series && (
          <p className="live-source-title">
            {series.series_id} · {series.title}
          </p>
        )}
        {observations.length === 0 ? (
          <p className="demo-note">
            No observations were returned for this claim.
          </p>
        ) : observations.length === 2 ? (
          <div className="value-pair">
            {observations.map((observation) => (
              <div
                key={observation.observation_id}
                id={observationAnchor(observation.observation_id)}
              >
                <span>
                  {observations[0].series_id !== observations[1].series_id
                    ? `${observation.series_id} · `
                    : ''}
                  {observation.date}
                </span>
                <strong>
                  {observation.value ?? 'Missing observation'}
                  {observation.value !== null && (
                    <small>{observation.units}</small>
                  )}
                </strong>
                <div className="live-observation-source">
                  <ObservationSource observation={observation} />
                </div>
              </div>
            ))}
          </div>
        ) : (
          // oxlint-disable jsx-a11y/no-noninteractive-tabindex -- Keyboard users need to focus this horizontal scroll region.
          <section
            className="live-table-scroll"
            tabIndex={0}
            aria-label="Observation table, scroll horizontally if needed"
          >
            <table className="live-observations">
              <caption>
                All returned observations; values are shown as supplied by the
                source.
              </caption>
              <thead>
                <tr>
                  <th scope="col">Date</th>
                  <th scope="col">Value</th>
                  <th scope="col">Units</th>
                  <th scope="col">Source</th>
                </tr>
              </thead>
              <tbody>
                {observations.map((observation) => (
                  <tr
                    key={observation.observation_id}
                    id={observationAnchor(observation.observation_id)}
                  >
                    <th scope="row">{observation.date}</th>
                    <td>{observation.value ?? 'Missing observation'}</td>
                    <td>{observation.units}</td>
                    <td>
                      <ObservationSource observation={observation} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
          // oxlint-enable jsx-a11y/no-noninteractive-tabindex
        )}
        {calculation ? (
          <details className="live-disclosure">
            <summary>Calculation</summary>
            <div className="calculation">
              <span>Calculation returned by the analysis service</span>
              <code>
                {calculation.expression} = {calculation.result}{' '}
                {calculation.unit}
              </code>
              <code>Comparison: {calculation.operation}</code>
              <p>{calculation.interpretation}</p>
              <div className="live-input-references">
                <span>Observations used: </span>
                {calculation.evidence_ids.map((id) => (
                  <a key={id} href={`#${observationAnchor(id)}`}>
                    {id}
                  </a>
                ))}
              </div>
            </div>
          </details>
        ) : (
          <p className="demo-note">No calculation was returned.</p>
        )}
      </section>

      <details className="live-disclosure">
        <summary>Definition &amp; provenance</summary>
        {selectedSource && (
          <p>
            <a href={selectedSource} target="_blank" rel="noreferrer">
              View source series ↗
            </a>
          </p>
        )}
        <Metadata
          rows={[
            ['Series', series?.series_id ?? claim.series_id],
            ['Provider', series?.provider],
            ['Units', series?.units],
            ['Frequency', series?.frequency],
            ['Seasonal adjustment', series?.seasonal_adjustment],
            ['Analysis ID', response.analysis_id],
            ['Verifier version', response.verifier_version],
            ['Catalog version', response.catalog_version],
            ['Parser version', claim.parser_version],
            [
              'Grounding method',
              result.grounding?.implementation.replaceAll('_', ' '),
            ],
            ['Grounding version', result.grounding?.version],
            ['Model version', response.model_version],
            ['Schema version', response.schema_version],
            ['Snapshot', response.snapshot_id],
            [
              'Retrieval score',
              series
                ? `${series.score} (${series.score_type}; ranking score, not confidence)`
                : null,
            ],
            ['Candidate reranking', series?.reranking?.status],
            ['Reranking model', series?.reranking?.model_version],
            ['Ranking policy', series?.reranking?.policy_version],
            [
              'Candidate position',
              series?.reranking
                ? `${series.reranking.original_rank} to ${series.reranking.rank}`
                : null,
            ],
            [
              'Reranking score',
              series?.reranking?.score != null
                ? `${series.reranking.score} (relevance logit, not confidence)`
                : null,
            ],
            ['Embedding revision', series?.embedding_revision],
          ]}
        />
        {observations.map((observation) => (
          <details className="live-disclosure" key={observation.observation_id}>
            <summary>
              {observation.series_id} · {observation.date}
            </summary>
            <Metadata
              rows={[
                ['Observation ID', observation.observation_id],
                ['Provider', observation.provider],
                ['Source', observation.source],
                ['Acquired at', observation.acquired_at],
                ['Realtime start', observation.realtime_start],
                ['Realtime end', observation.realtime_end],
                ['Frequency', observation.frequency],
                ['Seasonal adjustment', observation.seasonal_adjustment],
                ['Geography', observation.geography],
                ['Vintage date', observation.vintage_date],
                ['Snapshot', observation.snapshot_id],
              ]}
            />
            <p>
              <ObservationSource observation={observation} />
            </p>
          </details>
        ))}
      </details>
      {response.warnings.length > 0 && (
        <details className="live-disclosure">
          <summary>Analysis notes &amp; limitations</summary>
          <ul>
            {response.warnings.map((warning, index) => (
              <li key={index}>{warning}</li>
            ))}
          </ul>
        </details>
      )}
      {isFred && <p className="live-attribution">{FRED_NOTICE}</p>}
    </article>
  );
}
