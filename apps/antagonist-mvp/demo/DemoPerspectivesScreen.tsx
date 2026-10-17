'use client';
import { Badge } from './components';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';
import { demoQuestion } from '@/demo/analysis';
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Check,
  ChevronRight,
  RotateCcw,
} from 'lucide-react';

import type { WorkspaceState } from '@/state/use-workspace';

export default function DemoPerspectivesScreen({
  workspace,
}: {
  workspace: WorkspaceState;
}) {
  const {
    setText,
    setQuestion,
    setSourceUrl,
    setMode,
    analysis,
    setAnalysis,
    setImage,
    setImageName,
    reverse,
    synthesisOpen,
    setSynthesisOpen,
    caseGridRef,
    go,
    eligible,
    caseData,
    pool,
    showClaim,
    showEvidence,
    swapCases,
  } = workspace;
  if (!analysis || !caseData) return null;
  return (
    <>
      <div className="comparison-toolbar">
        <button
          className="text-button"
          disabled={!pool.length}
          onClick={() => showEvidence(pool.map((e) => e.id))}
        >
          {pool.length} shared sources <ArrowRight size={14} />
        </button>
        <span className="small-label">Illustrative analysis</span>
        <button className="text-button" onClick={swapCases}>
          <RotateCcw size={14} />
          Swap sides
        </button>
      </div>
      <div className="cases-grid" ref={caseGridRef}>
        {(reverse ? ['refute', 'support'] : ['support', 'refute']).map(
          (side) => {
            const item = caseData[side as 'support' | 'refute'];
            return (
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
                  <h2>
                    {!item.points.length
                      ? 'The case remains open.'
                      : side === 'support'
                        ? 'Higher income in dollars.'
                        : item.points.some((p) => p.ids.includes('E1')) &&
                            item.points.some((p) => p.ids.includes('E3'))
                          ? 'Less purchasing power. Higher unemployment.'
                          : item.points.some((p) => p.ids.includes('E1'))
                            ? 'Higher unemployment.'
                            : 'Less purchasing power.'}
                  </h2>
                </div>
                {item.points.length ? (
                  item.points.map((p, i) => (
                    <div className="argument" key={i}>
                      <span className="argument-number">0{i + 1}</span>
                      <p>
                        {p.text}
                        <span className="citation-row">
                          {p.ids.map((id) => (
                            <button
                              className="id-link"
                              key={id}
                              onClick={() => showEvidence([id])}
                            >
                              {pool.find((e) => e.id === id)?.title || id}
                              <ArrowRight size={12} />
                            </button>
                          ))}
                        </span>
                      </p>
                    </div>
                  ))
                ) : (
                  <p className="argument-empty">
                    No grounded case is available for this side with the current
                    question and included evidence.
                  </p>
                )}
                <details className="case-caveat">
                  <summary>
                    Limitations <ChevronRight size={14} />
                  </summary>
                  <p>{item.caveat}</p>
                  <p className="pool-note">
                    Shared evidence: {item.evidenceIds.join(', ') || 'none'}
                  </p>
                </details>
              </section>
            );
          },
        )}
      </div>
      <section className="panel arbiter">
        <div className="arbiter-heading">
          <div>
            <p className="eyebrow">Arbiter synthesis</p>
            <h2>
              {analysis.question !== demoQuestion
                ? 'The question remains open.'
                : pool.length === 0
                  ? 'There is not enough evidence.'
                  : 'The definition of “better” matters.'}
            </h2>
          </div>
        </div>
        <p>
          {analysis.question !== demoQuestion
            ? 'This prototype has no generated synthesis for a custom question. Claim-level fixture checks remain available, but a future Arbiter must evaluate their relevance to your question.'
            : pool.length === 0
              ? 'No evidence remains in the shared pool. Include verifiable claims or supply evidence before constructing a case.'
              : 'The included illustrative indicators capture different parts of economic wellbeing. They do not justify a single verdict about all households. Define what “improve” means, then inspect the relevant comparisons below.'}
        </p>
        <Collapsible open={synthesisOpen} onOpenChange={setSynthesisOpen}>
          <CollapsibleTrigger className="synthesis-toggle">
            {synthesisOpen ? 'Hide claim breakdown' : 'Inspect claim breakdown'}
            <ChevronRight size={15} />
          </CollapsibleTrigger>
          <CollapsibleContent className="disclosure-panel">
            <div className="synthesis-grid">
              <div>
                <h3>What the evidence establishes</h3>
                {eligible.filter((c) => c.evidenceIds.length).length ? (
                  eligible
                    .filter((c) => c.evidenceIds.length)
                    .map((c) => (
                      <button
                        key={c.id}
                        className="synthesis-item"
                        onClick={() => showClaim(c.id)}
                      >
                        <span>{c.id}</span>
                        <div>
                          {c.text}
                          <Badge claim={c} />
                        </div>
                        <ChevronRight size={15} />
                      </button>
                    ))
                ) : (
                  <p className="section-note">
                    No included claim has matching evidence.
                  </p>
                )}
              </div>
              <div>
                <h3>What remains unresolved</h3>
                {eligible
                  .filter(
                    (c) =>
                      !c.evidenceIds.length ||
                      c.verdict === 'Context-dependent',
                  )
                  .map((c) => (
                    <button
                      key={c.id}
                      className="synthesis-item"
                      onClick={() => showClaim(c.id)}
                    >
                      <AlertCircle size={15} />
                      <div>
                        {c.text}
                        <small>{c.reason}</small>
                      </div>
                    </button>
                  ))}
                {!eligible.some(
                  (c) =>
                    !c.evidenceIds.length || c.verdict === 'Context-dependent',
                ) && (
                  <p className="section-note">
                    No unresolved included claim; conclusions are still limited
                    to the demo fixtures.
                  </p>
                )}
              </div>
            </div>
          </CollapsibleContent>
        </Collapsible>
        <div className="arbiter-foot">
          <Check size={15} />
          Claim verdicts remain visible. Swapping the two cases does not change
          the synthesis.
        </div>
      </section>
      <div className="bottom-nav">
        <button className="secondary" onClick={() => go(1)}>
          <ArrowLeft size={16} />
          Back to claims & evidence
        </button>
        <button
          className="primary"
          onClick={() => {
            setText('');
            setQuestion('');
            setSourceUrl('');
            setAnalysis(null);
            setMode('discussion');
            setImage(null);
            setImageName('');
            go(0);
          }}
        >
          New discussion
          <ArrowRight size={16} />
        </button>
      </div>
    </>
  );
}
