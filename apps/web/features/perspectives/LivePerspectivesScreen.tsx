'use client';

import { ArrowLeft, ArrowRight, ChevronRight, RotateCcw } from 'lucide-react';

import LiveVerdict from '@/features/claims/LiveVerdict';
import type { LiveWorkspaceState } from '@/state/use-live-workspace';
export default function LivePerspectivesScreen({
  state,
}: {
  state: LiveWorkspaceState;
}) {
  const {
    setEvidenceOpen,
    reverse,
    breakdownOpen,
    setBreakdownOpen,
    caseGridRef,
    result,
    summary,
    cases,
    hasEvidence,
    unresolved,
    showClaim,
    swapCases,
    response,
    included,
    onNavigate,
    onNew,
  } = state;
  const badge = <LiveVerdict result={result} />;
  return (
    <>
      <div className="comparison-toolbar">
        <button
          type="button"
          className="text-button"
          disabled={!included || !hasEvidence}
          onClick={() => setEvidenceOpen(true)}
        >
          {included && hasEvidence ? 1 : 0} shared sources{' '}
          <ArrowRight size={14} />
        </button>
        <span className="small-label">
          Live evidence · case generation not connected
        </span>
        <button type="button" className="text-button" onClick={swapCases}>
          <RotateCcw size={14} /> Swap sides
        </button>
      </div>
      <div className="cases-grid" ref={caseGridRef}>
        {(reverse ? ['refute', 'support'] : ['support', 'refute']).map(
          (side) => (
            <section
              key={side}
              data-side={side}
              className={`panel case-panel ${side}`}
            >
              <div className="case-title">
                <p className="side-label">
                  <span aria-hidden="true" />
                  {side === 'support' ? 'Supporting case' : 'Opposing case'}
                </p>
                <h2>Awaiting case generation.</h2>
              </div>
              <p className="argument-empty">
                The {side === 'support' ? 'Support' : 'Refute'} agent is not
                implemented in the backend yet. No argument has been generated
                for this question.
              </p>
              <span className="citation-row">
                {included && hasEvidence && (
                  <button
                    type="button"
                    className="id-link"
                    onClick={() => setEvidenceOpen(true)}
                  >
                    {summary.title}
                    <ArrowRight size={12} />
                  </button>
                )}
              </span>
              <details className="case-caveat">
                <summary>
                  Limitations <ChevronRight size={14} />
                </summary>
                <p>
                  The claim verdict checks its stated comparison. It does not
                  establish a supporting or opposing case for the central
                  question.
                </p>
                <p className="pool-note">
                  {cases.sharedEvidenceIds.length} selected observations
                  available equally to both sides.{' '}
                  {included ? '' : 'C1 is excluded.'}
                </p>
              </details>
            </section>
          ),
        )}
      </div>
      <section className="panel arbiter">
        <div className="arbiter-heading">
          <div>
            <p className="eyebrow">Arbiter synthesis</p>
            <h2>Synthesis is not connected yet.</h2>
          </div>
        </div>
        <p>
          The backend does not yet combine supporting and opposing cases into a
          synthesis. The verified claim and the selected evidence remain
          available below.
        </p>
        <details
          className="live-breakdown"
          open={breakdownOpen}
          onToggle={(event) => setBreakdownOpen(event.currentTarget.open)}
        >
          <summary className="synthesis-toggle">
            {breakdownOpen ? 'Hide claim breakdown' : 'Inspect claim breakdown'}{' '}
            <ChevronRight size={15} />
          </summary>
          <div className="synthesis-grid">
            <div>
              <h3>What the evidence establishes</h3>
              {included && !unresolved ? (
                <button
                  type="button"
                  className="synthesis-item"
                  onClick={() => showClaim()}
                >
                  <span>C1</span>
                  <div>
                    {response.submitted_text}
                    {badge}
                  </div>
                  <ChevronRight size={15} />
                </button>
              ) : (
                <p className="section-note">
                  No included claim has a conclusive verdict.
                </p>
              )}
            </div>
            <div>
              <h3>What remains unresolved</h3>
              {included && unresolved ? (
                <button
                  type="button"
                  className="synthesis-item"
                  onClick={() => showClaim()}
                >
                  <span>C1</span>
                  <div>
                    {response.submitted_text}
                    <small>{result.explanation}</small>
                  </div>
                  <ChevronRight size={15} />
                </button>
              ) : (
                <p className="section-note">
                  No unresolved included claim. Generating the perspectives and
                  synthesis is still unavailable.
                </p>
              )}
            </div>
          </div>
        </details>
        <div className="arbiter-foot">
          Inclusion controls the shared evidence selection. Swapping sides does
          not change the claim verdict or evidence.
        </div>
      </section>
      <div className="bottom-nav">
        <button
          type="button"
          className="secondary"
          onClick={() => onNavigate(1)}
        >
          <ArrowLeft size={16} /> Back to claims &amp; evidence
        </button>
        <button type="button" className="primary" onClick={onNew}>
          New discussion <ArrowRight size={16} />
        </button>
      </div>
    </>
  );
}
