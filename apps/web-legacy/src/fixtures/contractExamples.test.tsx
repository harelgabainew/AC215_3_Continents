/**
 * Guards the drafted contract (MS2-004): every shared example must parse, stay labeled
 * synthetic, keep its calculation consistent with its evidence (REQ-VER-002), and render.
 */
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import ClaimResultCard from '../components/ClaimResultCard';
import { verdictDisplay } from '../components/VerdictBadge';
import { FIXTURE_SCENARIOS } from './scenarios';

const responses = FIXTURE_SCENARIOS.flatMap((s) => (s.outcome.ok ? [[s.id, s.outcome.response] as const] : []));

describe('contract examples', () => {
  it('cover every display state', () => {
    expect(responses.map(([id]) => id)).toEqual(['supported', 'refuted', 'insufficient', 'out_of_scope']);
  });

  it.each(responses)('%s is labeled fixture and uses only fictional series IDs', (_id, response) => {
    expect(response.execution_mode).toBe('fixture');
    for (const result of response.claim_results) {
      for (const o of result.observations) expect(o.series_id).toMatch(/^SYNTH_/);
    }
  });

  it.each(responses)('%s: calculations cite only observations present in the response', (_id, response) => {
    for (const result of response.claim_results) {
      const ids = new Set(result.observations.map((o) => o.observation_id));
      for (const id of result.calculation?.evidence_ids ?? []) expect(ids.has(id)).toBe(true);
      if (result.verdict === 'SUPPORTED' || result.verdict === 'REFUTED') {
        expect(result.eligibility).toBe('in_scope');
        expect(result.calculation).not.toBeNull();
      }
      if (result.verdict === null) expect(result.reasons.length).toBeGreaterThan(0);
    }
  });

  it.each(responses)('%s renders its verdict and never shows a missing value as 0', (_id, response) => {
    const result = response.claim_results[0];
    const html = renderToStaticMarkup(<ClaimResultCard result={result} response={response} />);
    expect(html).toContain(verdictDisplay(result.verdict, result.eligibility).label);
    expect(html).toContain('FIXTURE · synthetic');
    if (result.observations.some((o) => o.value === null)) {
      expect(html).toContain('Missing observation');
    }
  });

  it('error examples map to validation and not-ready failures', () => {
    const failures = FIXTURE_SCENARIOS.flatMap((s) => (s.outcome.ok ? [] : [s.outcome.failure.kind]));
    expect(failures).toEqual(['validation', 'not_ready']);
  });
});
