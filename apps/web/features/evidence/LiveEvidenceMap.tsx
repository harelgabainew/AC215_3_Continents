'use client';

import { verdictDisplay, type LiveAnalysis } from '@/api/contracts';
import {
  evidenceSummary,
  liveGraph,
  type ReviewContext,
} from '@/features/review/model';
import {
  ArrowLeft,
  ArrowRight,
  Database,
  MessageSquare,
  Scale,
} from 'lucide-react';

export default function LiveEvidenceMap({
  response,
  context,
  included,
  onClaim,
  onEvidence,
}: {
  response: LiveAnalysis;
  context: ReviewContext;
  included: boolean;
  onClaim: (showOriginal?: boolean) => void;
  onEvidence: () => void;
}) {
  const result = response.claim_results[0];
  const verdict = verdictDisplay(result);
  const summary = evidenceSummary(response);
  const graph = liveGraph(response, context, included);
  const hasEvidence = result.observations.length > 0;
  return (
    <section className="panel graph-panel">
      <div className="section-heading">
        <div>
          <h2>From source to conclusion</h2>
          <p className="small-label">
            Select a claim or evidence node to inspect it. Repetition is not
            additional evidence.
          </p>
        </div>
        <span className="small-label">
          {graph.nodes.length} nodes · {graph.edges.length} relations
        </span>
      </div>
      <div className="graph-scroll">
        <div className="graph-columns">
          <span>ORIGINAL DISCUSSION</span>
          <span>CANONICAL CLAIM</span>
          <span>EVIDENCE &amp; CALCULATION</span>
        </div>
        <div className="graph-row">
          <button
            type="button"
            className="graph-node source-node"
            onClick={() => onClaim(true)}
          >
            <MessageSquare size={16} />
            <div>
              S1<small>1 source comment</small>
            </div>
          </button>
          <div className="graph-edge">
            <span>
              {context.originalText === response.submitted_text
                ? 'submitted as'
                : 'revised from'}
            </span>
            <ArrowRight size={16} />
          </div>
          <button
            type="button"
            className={`graph-node claim-node ${verdict.tone}`}
            onClick={() => onClaim()}
          >
            <strong>C1</strong>
            <div>
              {response.submitted_text}
              <small>
                {verdict.label}
                {included ? '' : ' · Excluded from synthesis'}
              </small>
            </div>
          </button>
          <div className="graph-edge">
            <span>
              {hasEvidence
                ? verdict.label === 'Supported'
                  ? 'supports'
                  : verdict.label === 'Refuted'
                    ? 'refutes'
                    : 'available evidence'
                : 'unresolved'}
            </span>
            <ArrowLeft size={16} />
          </div>
          <div className="graph-evidence">
            {hasEvidence ? (
              <button type="button" className="graph-node" onClick={onEvidence}>
                <Database size={15} />
                <div>
                  E1 · {summary.title}
                  <small>
                    {result.calculation
                      ? 'Includes calculation K-E1'
                      : 'No calculation returned'}
                  </small>
                </div>
              </button>
            ) : (
              <button
                type="button"
                className="graph-node no-evidence"
                onClick={onEvidence}
              >
                No factual evidence · inspect reasons
              </button>
            )}
          </div>
        </div>
        <div className="proposition-node">
          <Scale size={20} />
          <div>
            <span className="small-label">
              CENTRAL QUESTION{context.question ? ' · P1' : ''}
            </span>
            <p>
              {context.question ||
                'No central question supplied. Add one under Edit input.'}
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
