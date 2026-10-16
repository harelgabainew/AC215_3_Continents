import type { Calculation, Observation, SeriesCandidate } from '../types/analysis';
import { formatPeriod, formatUnit, formatValue, operatorLabel, toNumber } from '../utils/formatting';

interface EvidenceTableProps {
  observations: Observation[];
  calculation: Calculation | null;
  series?: SeriesCandidate | null;
  operator?: string | null;
}

/**
 * Evidence card in the MVP style: the observed values side by side with proportional
 * tracks, then the reproducible calculation. Missing values are shown as missing, never 0.
 */
export default function EvidenceTable({ observations, calculation, series, operator }: EvidenceTableProps) {
  if (!observations.length) return null;

  const numbers = observations.map((o) => toNumber(o.value));
  const allPositive = numbers.every((n) => n === null || n > 0);
  const max = Math.max(...numbers.map((n) => n ?? 0));
  const usedIds = new Set(calculation?.evidence_ids ?? []);
  const frequency = series?.frequency;
  const providers = [...new Set(observations.map((o) => o.provider))].join(', ');

  return (
    <article className="evidence-card" aria-label="Evidence">
      <span className="evidence-id">
        {observations[0].series_id} / {providers}
      </span>
      {series?.title && <h3>{series.title}</h3>}

      <div className="value-pair">
        {observations.map((o, i) => {
          const value = formatValue(o.value);
          const n = numbers[i];
          return (
            <div key={o.observation_id}>
              <span>
                {formatPeriod(o.date, frequency)}
                {usedIds.size > 0 && !usedIds.has(o.observation_id) ? ' · not used in calculation' : ''}
              </span>
              {value === null ? (
                <strong className="missing">Missing observation</strong>
              ) : (
                <strong>
                  {value}
                  <small>{formatUnit(o.units)}</small>
                </strong>
              )}
              <div className="value-track" aria-hidden="true">
                {allPositive && n !== null && max > 0 && <div style={{ width: `${(n / max) * 100}%` }} />}
              </div>
            </div>
          );
        })}
      </div>

      {calculation && (
        <div className="calculation">
          <span>REPRODUCIBLE CALCULATION</span>
          <code>
            {calculation.expression} = {calculation.result} {calculation.unit}
          </code>
          <code>
            {operatorLabel(operator) ?? calculation.operation} · inputs: {calculation.evidence_ids.join(', ')}
          </code>
          {calculation.interpretation && <p>{calculation.interpretation}</p>}
        </div>
      )}
    </article>
  );
}
