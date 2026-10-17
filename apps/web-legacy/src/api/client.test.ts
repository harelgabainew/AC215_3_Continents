import { describe, expect, it } from 'vitest';
import { failureFromResponse, isAnalysisResponse } from './client';

describe('failureFromResponse', () => {
  it('maps status codes to distinct failure kinds', () => {
    expect(failureFromResponse(422, null).kind).toBe('validation');
    expect(failureFromResponse(501, null).kind).toBe('unsupported');
    expect(failureFromResponse(503, null).kind).toBe('not_ready');
    expect(failureFromResponse(502, null).kind).toBe('network');
    expect(failureFromResponse(500, null).kind).toBe('http');
  });

  it('reads the proposed {error:{code,message}} body', () => {
    const f = failureFromResponse(503, { error: { code: 'NOT_READY', message: 'Index missing.' } });
    expect(f).toMatchObject({ kind: 'not_ready', status: 503, code: 'NOT_READY', message: 'Index missing.' });
  });

  it("reads FastAPI's default 422 detail array", () => {
    const f = failureFromResponse(422, { detail: [{ msg: 'String should have at least 1 character' }] });
    expect(f.message).toBe('String should have at least 1 character');
  });

  it('falls back to a default message when the body is empty', () => {
    expect(failureFromResponse(500, null).message).toContain('HTTP 500');
  });
});

describe('isAnalysisResponse', () => {
  it('rejects malformed 2xx bodies so they never render as results', () => {
    expect(isAnalysisResponse(null)).toBe(false);
    expect(isAnalysisResponse({ verdict: 'SUPPORTED' })).toBe(false);
    expect(
      isAnalysisResponse({ schema_version: '0.1.0', analysis_id: 'x', execution_mode: 'snapshot', claim_results: [] }),
    ).toBe(true);
  });
});
