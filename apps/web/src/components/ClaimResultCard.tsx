import type { Ref } from 'react';
import type { AnalysisResponse, ClaimResult } from '../types/analysis';
import {
  formatPeriod,
  formatTimestamp,
  formatUnit,
  humanizeField,
  operatorLabel,
} from '../utils/formatting';
import EvidenceTable from './EvidenceTable';
import SourceBadge from './SourceBadge';
import VerdictBadge from './VerdictBadge';

export const FRED_NOTICE =
  'This product uses the FRED® API but is not endorsed or certified by the Federal Reserve Bank of St. Louis.';

const GROUNDING_LABELS = {
  rule_baseline: 'Rule baseline',
  trained_model: 'Trained grounding model',
  fixture: 'Fixture (no model)',
} as const;

interface ClaimResultCardProps {
  result: ClaimResult;
  response: AnalysisResponse;
  headingRef?: Ref<HTMLHeadingElement>;
}

/**
 * One claim result, rendered only from structured fields (REQ-EVD-001): wording vs
 * interpretation (REQ-IN-002), verdict or reasoned non-decision, evidence, calculation,
 * and provenance (REQ-UI-002). The UI never infers or recomputes anything.
 */
export default function ClaimResultCard({ result, response, headingRef }: ClaimResultCardProps) {
  const { claim, selected_series: series } = result;
  const frequency = series?.frequency ?? null;
  const annual = claim.aggregation?.startsWith('Calendar-year');
  const provider = series?.provider ?? result.observations[0]?.provider ?? null;
  const seriesId = series?.series_id ?? claim.series_id;
  const isFred = /\bFRED\b/i.test(`${provider ?? ''} ${result.observations[0]?.source ?? ''}`);

  const interpretation: { text: string; unresolved?: boolean }[] = [];
  if (seriesId) interpretation.push({ text: seriesId });
  if (frequency) interpretation.push({ text: frequency.toLowerCase() });
  if (annual) interpretation.push({ text: 'annual average · 12 months per year' });
  if (claim.comparison_basis === 'year_over_year') interpretation.push({ text: 'year-over-year' });
  if (claim.transformation === 'relative_percent_change') interpretation.push({ text: 'relative percentage change' });
  if (claim.period_a || claim.period_b) {
    interpretation.push({
      text: annual
        ? `${claim.period_a?.slice(0, 4)} → ${claim.period_b?.slice(0, 4)}`
        : `${formatPeriod(claim.period_a, frequency)} → ${formatPeriod(claim.period_b, frequency)}`,
    });
  }
  const operator = operatorLabel(claim.operator);
  if (operator) interpretation.push({ text: `comparison: ${operator}` });
  if (claim.claimed_quantity) {
    interpretation.push({ text: `claimed: ${claim.claimed_quantity} ${formatUnit(claim.claimed_quantity_unit ?? claim.unit)}`.trim() });
  }
  for (const field of claim.unresolved_fields) {
    interpretation.push({ text: `unresolved: ${humanizeField(field)}`, unresolved: true });
  }

  const firstObservation = result.observations[0];
  const snapshotId = firstObservation?.snapshot_id ?? response.snapshot_id;
  const provenance: [string, string, string?][] = [];
  if (seriesId) provenance.push(['Series', series?.title ? `${seriesId} — ${series.title}` : seriesId]);
  if (provider) provenance.push(['Provider', provider]);
  if (series?.units ?? firstObservation?.units) provenance.push(['Units', series?.units ?? firstObservation.units]);
  if (frequency) provenance.push(['Frequency', frequency]);
  if (series?.seasonal_adjustment) provenance.push(['Seasonal adjustment', series.seasonal_adjustment]);
  if (claim.aggregation) provenance.push(['Comparison policy', claim.aggregation]);
  if (snapshotId) provenance.push(['Data snapshot', snapshotId]);
  if (firstObservation) provenance.push(['Acquired', formatTimestamp(firstObservation.acquired_at)]);
  if (firstObservation?.realtime_start && firstObservation.realtime_end) {
    provenance.push(['FRED realtime interval', `${firstObservation.realtime_start} to ${firstObservation.realtime_end}`]);
  }
  if (response.verifier_version) provenance.push(['Verifier version', response.verifier_version]);
  if (response.catalog_version) provenance.push(['Catalog version', response.catalog_version]);
  if (series) {
    provenance.push(['Retrieval score', String(series.score), `${series.score_type}; a ranking score, not a probability`]);
    provenance.push(['Embedding revision', series.embedding_revision]);
  }
  if (result.grounding) {
    provenance.push(['Grounded by', `${GROUNDING_LABELS[result.grounding.implementation] ?? result.grounding.implementation} · ${result.grounding.version}`]);
  }
  if (result.verdict_model) {
    provenance.push(['Verdict model (evaluation only)', `${result.verdict_model.verdict} · ${result.verdict_model.model_version}`, 'The deterministic verifier supplies the displayed verdict.']);
  }
  provenance.push(['Parser version', claim.parser_version]);
  provenance.push(['Analysis ID', response.analysis_id]);
  provenance.push(['Schema version', response.schema_version]);

  const headingId = `claim-title-${claim.claim_id}`;

  return (
    <article className="claim-review" aria-labelledby={headingId}>
      <div className="claim-review-meta">
        <span className="small-label">{claim.claim_id} / single claim</span>
        <SourceBadge mode={response.execution_mode} provider={provider} seriesId={seriesId} />
      </div>

      <span className="field-caption">You wrote</span>
      <h2 id={headingId} ref={headingRef} tabIndex={-1}>
        “{claim.claim_text || response.submitted_text}”
      </h2>

      <div className="claim-conclusion">
        <VerdictBadge verdict={result.verdict} eligibility={result.eligibility} />
        {result.explanation && <p>{result.explanation}</p>}
      </div>
      {result.reasons.length > 0 && (
        <ul className="reasons" aria-label="Reasons">
          {result.reasons.map((reason) => (
            <li key={reason.code + reason.message}>
              {reason.message}
              <code>{reason.code}</code>
            </li>
          ))}
        </ul>
      )}

      <div className="interpretation">
        <span className="small-label">Interpreted as</span>
        <div className="interpretation-line">
          {interpretation.length ? (
            interpretation.map((item) => (
              <span key={item.text} className={item.unresolved ? 'unresolved' : undefined}>
                {item.text}
              </span>
            ))
          ) : (
            <span>No executable interpretation</span>
          )}
        </div>
      </div>

      <EvidenceTable
        observations={result.observations}
        calculation={result.calculation}
        series={series}
        operator={claim.operator}
      />

      <details className="provenance">
        <summary>
          Definition &amp; provenance
          <span className="chevron" aria-hidden="true">
            ›
          </span>
        </summary>
        <dl className="metadata">
          {provenance.map(([label, value, note]) => (
            <div key={label} style={{ display: 'contents' }}>
              <dt>{label}</dt>
              <dd>
                {value}
                {note && <small>{note}</small>}
              </dd>
            </div>
          ))}
        </dl>
      </details>

      {(provider || seriesId) && (
        <div className="source-line">
          <span>
            Source: {[provider, seriesId].filter(Boolean).join(' · ')}
          </span>
          {series?.source_url && (
            <a href={series.source_url} target="_blank" rel="noreferrer">
              View series ↗
            </a>
          )}
          {isFred && <span className="attribution">{FRED_NOTICE}</span>}
        </div>
      )}
    </article>
  );
}
