import { readFileSync } from 'node:fs';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import type { AnalysisResponse } from '../types/analysis';
import ClaimResultCard from './ClaimResultCard';

// Captured by the real Docker smoke test. This is evidence for rendering tests,
// never imported by the application or used as an API fallback.
const evidencePath = new URL('../../../../docs/milestones/ms2/evidence/unrate-live.json', import.meta.url);

describe('live FRED evidence', () => {
  it('keeps the verifier verdict when the evaluation model disagrees', () => {
    const { comparisons } = JSON.parse(readFileSync(evidencePath, 'utf8')) as { comparisons: AnalysisResponse[] };
    const response = structuredClone(comparisons.find(r => r.claim_results[0].verdict === 'SUPPORTED')!);
    const result = response.claim_results[0];
    result.verdict_model = { verdict: 'REFUTED', model_version: 'test-tree', mode: 'shadow' };
    const html = renderToStaticMarkup(<ClaimResultCard result={result} response={response} />);
    expect(html).toContain('Supported');
    expect(html).toContain('Verdict model (evaluation only)');
    expect(html).toContain('REFUTED');
    expect(html).toContain('The deterministic verifier supplies the displayed verdict.');
  });
  it('renders annual, percent and trained-model results from the real expanded pipeline', () => {
    const path = new URL('../../../../docs/milestones/ms2/evidence/calculations-model-live.json', import.meta.url);
    const { responses } = JSON.parse(readFileSync(path, 'utf8')) as { responses: AnalysisResponse[] };
    for (const response of responses) {
      const result = response.claim_results[0];
      const html = renderToStaticMarkup(<ClaimResultCard result={result} response={response} />);
      if (result.claim.aggregation?.startsWith('Calendar-year')) expect(html).toContain('annual average · 12 months per year');
      if (result.claim.transformation === 'relative_percent_change') expect(html).toContain('relative percentage change');
      if (result.grounding?.implementation === 'trained_model') expect(html).toContain('Trained grounding model');
      if (result.calculation) expect(html).toContain(result.calculation.result);
    }
  });
  it('renders the expanded series units and quantity claims from real responses', () => {
    const path = new URL('../../../../docs/milestones/ms2/evidence/fred-1000-live.json', import.meta.url);
    const evidence = JSON.parse(readFileSync(path, 'utf8')) as { comparisons: AnalysisResponse[]; amount_claims: AnalysisResponse[] };
    for (const response of [...evidence.comparisons, ...evidence.amount_claims]) {
      const result = response.claim_results[0];
      const html = renderToStaticMarkup(<ClaimResultCard result={result} response={response} />);
      expect(html).toContain(result.claim.series_id!);
      expect(html).toContain(result.calculation!.unit);
      expect(html).toContain('Live');
      if (result.claim.claimed_quantity !== null) {
        expect(html).toContain(`claimed: ${result.claim.claimed_quantity} ${result.claim.claimed_quantity_unit}`);
      }
      expect(html).not.toContain('FIXTURE');
    }
  });
  it('renders the real response with its live mode, arithmetic and provenance', () => {
    const evidence = JSON.parse(readFileSync(evidencePath, 'utf8')) as { comparisons: AnalysisResponse[] };
    for (const response of evidence.comparisons) {
      const result = response.claim_results[0];
      const html = renderToStaticMarkup(<ClaimResultCard result={result} response={response} />);
      expect(html).toContain('Live');
      expect(html).toContain('UNRATE');
      expect(html).toContain('FRED realtime interval');
      expect(html).toContain(result.calculation!.expression);
      expect(html).toContain('percentage points');
      expect(html).toContain('Rule baseline');
      expect(html).toContain('Verifier version');
      expect(html).not.toContain('Data snapshot');
      expect(html).not.toContain('FIXTURE');
    }
  });
});
