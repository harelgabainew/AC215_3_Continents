/**
 * Synthetic fixture scenarios for UI development (VITE_ENABLE_FIXTURES=true only).
 * Payloads come from the shared contract examples in packages/contracts/examples.
 * Loaded through a dynamic import, so they are not part of the bundle when fixtures are off.
 */
import supported from '@contract-examples/analysis_response.supported.json';
import refuted from '@contract-examples/analysis_response.refuted.json';
import insufficient from '@contract-examples/analysis_response.insufficient.json';
import outOfScope from '@contract-examples/analysis_response.out_of_scope.json';
import error422 from '@contract-examples/error.422.json';
import error503 from '@contract-examples/error.503.json';
import { failureFromResponse, isAnalysisResponse, type AnalyzeOutcome } from '../api/client';
import type { AnalysisResponse } from '../types/analysis';

export interface FixtureScenario {
  id: string;
  label: string;
  claimText: string;
  outcome: AnalyzeOutcome;
}

function asResponse(payload: unknown): AnalysisResponse {
  if (!isAnalysisResponse(payload) || payload.execution_mode !== 'fixture') {
    throw new Error('Contract example is not a fixture-mode AnalysisResponse');
  }
  return payload;
}

const ok = (payload: unknown): AnalyzeOutcome => ({ ok: true, response: asResponse(payload) });

export const FIXTURE_SCENARIOS: FixtureScenario[] = [
  { id: 'supported', label: 'Supported', claimText: supported.submitted_text, outcome: ok(supported) },
  { id: 'refuted', label: 'Refuted', claimText: refuted.submitted_text, outcome: ok(refuted) },
  {
    id: 'insufficient',
    label: 'Insufficient evidence',
    claimText: insufficient.submitted_text,
    outcome: ok(insufficient),
  },
  {
    id: 'out_of_scope',
    label: 'Not checkable (causal)',
    claimText: outOfScope.submitted_text,
    outcome: ok(outOfScope),
  },
  {
    id: 'invalid',
    label: '422 · invalid request',
    claimText: supported.submitted_text,
    outcome: { ok: false, failure: failureFromResponse(422, error422) },
  },
  {
    id: 'not_ready',
    label: '503 · system not ready',
    claimText: supported.submitted_text,
    outcome: { ok: false, failure: failureFromResponse(503, error503) },
  },
];

/** Resolve a scenario after a short delay so the loading state is visible. Honors cancellation. */
export function runFixture(id: string, signal: AbortSignal): Promise<AnalyzeOutcome> {
  const scenario = FIXTURE_SCENARIOS.find((s) => s.id === id) ?? FIXTURE_SCENARIOS[0];
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => resolve(scenario.outcome), 450);
    signal.addEventListener('abort', () => {
      clearTimeout(timer);
      reject(new DOMException('Aborted', 'AbortError'));
    });
  });
}
