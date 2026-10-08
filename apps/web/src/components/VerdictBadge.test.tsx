import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import FixtureBanner from './FixtureBanner';
import VerdictBadge from './VerdictBadge';
import { FailureNotice } from './AnalysisStatus';
import { failureFromResponse } from '../api/client';

describe('VerdictBadge', () => {
  it.each([
    ['SUPPORTED', 'in_scope', '✓', 'Supported'],
    ['REFUTED', 'in_scope', '×', 'Refuted'],
    ['INSUFFICIENT_EVIDENCE', 'in_scope', '!', 'Insufficient evidence'],
    [null, 'out_of_scope', '○', 'Not checkable by this method'],
    [null, 'not_verifiable', '○', 'Not a checkable factual claim'],
  ] as const)('%s / %s renders symbol and text, not color alone', (verdict, eligibility, symbol, label) => {
    const html = renderToStaticMarkup(<VerdictBadge verdict={verdict} eligibility={eligibility} />);
    expect(html).toContain(symbol);
    expect(html).toContain(label);
  });

  it('never shows a confidence percentage', () => {
    const html = renderToStaticMarkup(<VerdictBadge verdict="SUPPORTED" eligibility="in_scope" />);
    expect(html).not.toMatch(/%/);
  });
});

describe('FixtureBanner', () => {
  it('visibly says FIXTURE MODE and that data is synthetic', () => {
    const html = renderToStaticMarkup(
      <FixtureBanner scenarios={[{ id: 'a', label: 'A' }]} scenarioId="a" onScenarioChange={() => {}} />,
    );
    expect(html).toContain('FIXTURE MODE');
    expect(html).toContain('synthetic');
  });
});

describe('FailureNotice', () => {
  it('renders a 503 as a system state, not a verdict', () => {
    const failure = failureFromResponse(503, { error: { code: 'NOT_READY', message: 'Index missing.' } });
    const html = renderToStaticMarkup(<FailureNotice failure={failure} />);
    expect(html).toContain('Analysis isn’t available right now.');
    expect(html).toContain('not a verdict on your claim');
    expect(html).toContain('HTTP 503');
    expect(html).not.toMatch(/Refuted|Supported/);
  });
});
