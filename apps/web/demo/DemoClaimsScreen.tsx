'use client';
import { Checkbox } from '@/components/ui/checkbox';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { calculation, graph, verdictClass } from '@/demo/analysis';
import {
  ArrowLeft,
  ArrowRight,
  ChevronRight,
  Database,
  FileText,
  GitBranch,
  MessageSquare,
  Pencil,
  Scale,
} from 'lucide-react';
import { useEffect, useRef } from 'react';

import type { WorkspaceState } from '@/state/use-workspace';
import { Badge } from './components';
export default function DemoClaimsScreen({
  workspace,
}: {
  workspace: WorkspaceState;
}) {
  const {
    analysis,
    setAnalysis,
    selected,
    setSelected,
    setError,
    editId,
    setEditId,
    editText,
    setEditText,
    filter,
    setFilter,
    view,
    setView,
    go,
    saveEdit,
    eligible,
    visibleClaims,
    showClaim,
    showEvidence,
  } = workspace;
  const editRef = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    if (editId) editRef.current?.focus();
  }, [editId]);
  if (!analysis) return null;
  return (
    <>
      <Tabs value={view} onValueChange={(v) => setView(String(v))}>
        <div className="review-toolbar">
          <TabsList className="view-tabs">
            <TabsTrigger value="ledger" disabled={!!editId}>
              <FileText />
              Claim review
            </TabsTrigger>
            <TabsTrigger value="graph" disabled={!!editId}>
              <GitBranch />
              Evidence map
            </TabsTrigger>
          </TabsList>
          <span className="small-label">
            {analysis.claims.length} claims · {eligible.length} included in
            perspectives
          </span>
        </div>
        <TabsContent value="ledger">
          <fieldset className="claim-filters" aria-label="Filter claims">
            {['All', 'With evidence', 'Unresolved'].map((label) => (
              <button
                key={label}
                type="button"
                aria-pressed={filter === label}
                disabled={!!editId}
                onClick={() => setFilter(label)}
              >
                {label}
              </button>
            ))}
          </fieldset>
          <div className="combined-claims">
            {visibleClaims.map((c) => (
              <article
                id={'claim-' + c.id}
                key={c.id}
                tabIndex={-1}
                aria-labelledby={'title-' + c.id}
                className={`claim-review ${selected === c.id ? 'selected' : ''} ${c.excluded ? 'excluded' : ''}`}
              >
                <div className="claim-review-meta">
                  <span className="small-label">
                    {c.id} / {c.type}
                    {c.excluded ? ' · Excluded from perspectives' : ''}
                  </span>
                  <div className="row">
                    <button
                      className="text-button"
                      disabled={!!editId}
                      onClick={() => {
                        setEditId(c.id);
                        setEditText(c.text);
                        setSelected(c.id);
                      }}
                      aria-label={`Edit ${c.id}`}
                    >
                      <Pencil size={13} />
                      Edit
                    </button>
                    <label
                      className="include-control"
                      htmlFor={`demo-include-${c.id}`}
                    >
                      <Checkbox
                        id={`demo-include-${c.id}`}
                        checked={!c.excluded}
                        onCheckedChange={(checked) =>
                          setAnalysis({
                            ...analysis,
                            claims: analysis.claims.map((x) =>
                              x.id === c.id ? { ...x, excluded: !checked } : x,
                            ),
                          })
                        }
                        aria-label={`Include ${c.id} in perspectives`}
                      />
                      Include
                    </label>
                  </div>
                </div>
                <h2 id={'title-' + c.id}>{c.text}</h2>
                {editId === c.id ? (
                  <div className="edit-area">
                    <label className="sr-only" htmlFor="edit-claim">
                      Edit {c.id}
                    </label>
                    <textarea
                      id="edit-claim"
                      ref={editRef}
                      value={editText}
                      maxLength={2000}
                      onChange={(e) => setEditText(e.target.value)}
                    />
                    <p className="small-label">
                      Save to update the verdict and evidence for this wording.
                    </p>
                    <div className="row">
                      <button className="primary" onClick={saveEdit}>
                        Save claim
                      </button>
                      <button
                        className="secondary"
                        onClick={() => {
                          setEditId(null);
                          setError('');
                        }}
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <>
                    <div className="claim-conclusion">
                      <Badge claim={c} />
                      <p>{c.reason}</p>
                    </div>
                    {!!c.evidenceIds.length && (
                      <div
                        className="inline-evidence"
                        aria-label={`Evidence for ${c.id}`}
                      >
                        {analysis.evidence
                          .filter((e) => c.evidenceIds.includes(e.id))
                          .map((e) => {
                            const calc = calculation(e);
                            return (
                              <button
                                className="evidence-summary"
                                key={e.id}
                                onClick={() => showEvidence([e.id])}
                                aria-label={`Inspect ${e.title}: calculation and provenance`}
                              >
                                <span className="evidence-summary-name">
                                  <span className="small-label">
                                    {e.provider} · Illustrative
                                  </span>
                                  <strong>{e.title}</strong>
                                </span>
                                <span className="evidence-summary-values">
                                  <span>
                                    {e.periods[0]}:{' '}
                                    {e.values[0].toLocaleString('en-US')}{' '}
                                    {e.unit} <span aria-hidden="true">→</span>{' '}
                                    {e.periods[1]}:{' '}
                                    {e.values[1].toLocaleString('en-US')}{' '}
                                    {e.unit}
                                  </span>
                                  <small>
                                    Change: {calc.difference > 0 ? '+' : ''}
                                    {calc.difference.toLocaleString('en-US', {
                                      maximumFractionDigits: 2,
                                    })}{' '}
                                    {calc.unit}
                                  </small>
                                </span>
                                <ArrowRight size={16} aria-hidden="true" />
                              </button>
                            );
                          })}
                      </div>
                    )}
                  </>
                )}
                <details className="claim-source">
                  <summary>
                    Original{' '}
                    {c.segments.length === 1
                      ? 'comment'
                      : `comments · ${c.segments.length} mentions grouped`}
                    <ChevronRight size={14} />
                  </summary>
                  {analysis.segments
                    .filter((segment) => c.segments.includes(segment.id))
                    .map((segment) => (
                      <div className="source-segment" key={segment.id}>
                        <div className="row">
                          <strong>{segment.author}</strong>
                          <span className="small-label">{segment.id}</span>
                        </div>
                        <p>{segment.text}</p>
                      </div>
                    ))}
                </details>
              </article>
            ))}
            {!visibleClaims.length && (
              <p className="section-note">No claims in this group.</p>
            )}
          </div>
        </TabsContent>
        <TabsContent value="graph">
          <section className="panel graph-panel">
            <div className="section-heading">
              <div>
                <h2>From source to conclusion</h2>
                <p className="small-label">
                  Select a claim or evidence node to inspect it. Repetition is
                  not additional evidence.
                </p>
              </div>
              <span className="small-label">
                {graph(analysis).nodes.length} nodes ·{' '}
                {graph(analysis).edges.length} relations
              </span>
            </div>
            <div className="graph-scroll">
              <div className="graph-columns">
                <span>ORIGINAL DISCUSSION</span>
                <span>CANONICAL CLAIM</span>
                <span>EVIDENCE & CALCULATION</span>
              </div>
              {analysis.claims.map((c) => (
                <div className="graph-row" key={c.id}>
                  <div className="graph-node source-node">
                    <MessageSquare size={16} />
                    <div>
                      {c.segments.join(' + ')}
                      <small>
                        {c.segments.length} source{' '}
                        {c.segments.length === 1 ? 'comment' : 'comments'}
                      </small>
                    </div>
                  </div>
                  <div className="graph-edge">
                    <span>extracted from</span>
                    <ArrowRight size={16} />
                  </div>
                  <button
                    className={`graph-node claim-node ${verdictClass(c.verdict)}`}
                    onClick={() => showClaim(c.id)}
                  >
                    <strong>{c.id}</strong>
                    <div>
                      {c.text}
                      <small>
                        {c.verdict}
                        {c.excluded ? ' · Excluded from synthesis' : ''}
                      </small>
                    </div>
                  </button>
                  <div className="graph-edge">
                    <span>
                      {c.evidenceIds.length
                        ? c.verdict === 'Supported'
                          ? 'supports'
                          : c.verdict === 'Refuted'
                            ? 'refutes'
                            : 'contextualizes'
                        : 'unresolved'}
                    </span>
                    <ArrowLeft size={16} />
                  </div>
                  <div className="graph-evidence">
                    {c.evidenceIds.length ? (
                      c.evidenceIds.map((id) => (
                        <button
                          key={id}
                          className="graph-node"
                          onClick={() => showEvidence([id])}
                        >
                          <Database size={15} />
                          <div>
                            {id} ·{' '}
                            {analysis.evidence.find((e) => e.id === id)?.title}
                            <small>Includes calculation K-{id}</small>
                          </div>
                        </button>
                      ))
                    ) : (
                      <div className="graph-node no-evidence">
                        No factual evidence
                      </div>
                    )}
                  </div>
                </div>
              ))}
              <div className="proposition-node">
                <Scale size={20} />
                <div>
                  <span className="small-label">CENTRAL QUESTION · P1</span>
                  <p>{analysis.question}</p>
                </div>
              </div>
            </div>
          </section>
        </TabsContent>
      </Tabs>
      <div className="bottom-nav">
        <button className="secondary" disabled={!!editId} onClick={() => go(0)}>
          <ArrowLeft size={16} />
          Edit input
        </button>
        <button className="primary" disabled={!!editId} onClick={() => go(2)}>
          Compare the cases
          <ArrowRight size={16} />
        </button>
      </div>
    </>
  );
}
