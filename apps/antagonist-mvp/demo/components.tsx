'use client';
import {
  calculation,
  verdictClass,
  type Claim,
  type Evidence,
} from '@/demo/analysis';
import { ChevronRight } from 'lucide-react';

export function Badge({ claim }: { claim: Claim }) {
  return (
    <span className={`verdict ${verdictClass(claim.verdict)}`}>
      <span aria-hidden="true">
        {claim.verdict === 'Supported'
          ? '✓'
          : claim.verdict === 'Refuted'
            ? '×'
            : claim.verdict === 'Opinion'
              ? '○'
              : '!'}
      </span>
      {claim.verdict}
    </span>
  );
}
export function EvidenceCard({ e }: { e: Evidence }) {
  const calc = calculation(e);
  return (
    <article className="evidence-card">
      <div className="row spread">
        <span className="evidence-id">
          {e.id} / {e.provider}
        </span>
        <span className="small-label">Illustrative fixture</span>
      </div>
      <h3>{e.title}</h3>
      <div className="value-pair">
        {e.values.map((v, i) => (
          <div key={i}>
            <span>{e.periods[i]}</span>
            <strong>
              {v.toLocaleString('en-US', { maximumFractionDigits: 2 })}
              <small>{e.unit}</small>
            </strong>
            <div className="value-track">
              <div style={{ width: `${(v / Math.max(...e.values)) * 100}%` }} />
            </div>
          </div>
        ))}
      </div>
      <div className="calculation">
        <span>REPRODUCIBLE CALCULATION</span>
        <code>
          {e.values[1].toLocaleString()} − {e.values[0].toLocaleString()} ={' '}
          {calc.difference.toLocaleString()} {calc.unit}
        </code>
        <code>
          {calc.expression} = {calc.percentChange?.toFixed(2) ?? 'undefined'}%
        </code>
      </div>
      <details>
        <summary>
          Definition & provenance <ChevronRight size={15} />
        </summary>
        <dl className="metadata">
          <dt>Metric ID</dt>
          <dd>{e.metric}</dd>
          <dt>Geography</dt>
          <dd>{e.geography}</dd>
          <dt>Population</dt>
          <dd>{e.population}</dd>
          <dt>Period</dt>
          <dd>2023–2024</dd>
          <dt>Definition</dt>
          <dd>{e.interpretation}</dd>
          <dt>Provenance</dt>
          <dd>
            Bundled demo fixture v1. No provider query or retrieval timestamp;
            these are not verified public statistics.
          </dd>
        </dl>
      </details>
    </article>
  );
}
