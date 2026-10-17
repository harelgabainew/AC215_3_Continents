'use client';

import { useEffect, useRef, useState, type Ref } from 'react';
import { flushSync } from 'react-dom';
import {
  ArrowLeft,
  ArrowRight,
  ChevronRight,
  Database,
  FileText,
  GitBranch,
  Link2,
  MessageSquare,
  Pencil,
  RotateCcw,
  Scale,
} from 'lucide-react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import LiveClaimReview from './live-claim-review';
import {
  isAbortError,
  MAX_CLAIM_LENGTH,
  submitSingleClaim,
} from '../lib/live-api.ts';
import {
  sourceUrl,
  verdictDisplay,
  type LiveAnalysis,
} from '../lib/live-analysis.ts';
import {
  evidenceSummary,
  liveGraph,
  matchesReviewFilter,
  perspectivePackage,
  type ReviewContext,
  type ReviewFilter,
} from '../lib/live-review.ts';

interface Props {
  response: LiveAnalysis;
  context: ReviewContext;
  included: boolean;
  step: number;
  headingRef?: Ref<HTMLHeadingElement>;
  onInclude: (value: boolean) => void;
  onReplace: (response: LiveAnalysis) => void;
  onNavigate: (step: number) => void;
  onNew: () => void;
  onLockChange: (locked: boolean) => void;
}

export default function LiveWorkspace({
  response,
  context,
  included,
  step,
  headingRef,
  onInclude,
  onReplace,
  onNavigate,
  onNew,
  onLockChange,
}: Props) {
  const [view, setView] = useState('ledger');
  const [filter, setFilter] = useState<ReviewFilter>('All');
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [evidenceOpen, setEvidenceOpen] = useState(false);
  const [originalOpen, setOriginalOpen] = useState(false);
  const [reverse, setReverse] = useState(false);
  const [breakdownOpen, setBreakdownOpen] = useState(false);
  const active = useRef<AbortController | null>(null);
  const editRef = useRef<HTMLTextAreaElement>(null);
  const claimRef = useRef<HTMLElement>(null);
  const caseGridRef = useRef<HTMLDivElement>(null);
  const result = response.claim_results[0];
  const verdict = verdictDisplay(result);
  const summary = evidenceSummary(response);
  const cases = perspectivePackage(response, included);
  const hasEvidence = result.observations.length > 0;
  const unresolved = matchesReviewFilter(response, 'Unresolved');
  const source = sourceUrl(context.sourceUrl);
  const claimType =
    result.claim.series_id && result.eligibility === 'in_scope'
      ? 'Quantitative'
      : 'Needs review';

  useEffect(
    () => () => {
      active.current?.abort();
      onLockChange(false);
    },
    [onLockChange],
  );
  useEffect(() => {
    if (editing) editRef.current?.focus();
  }, [editing]);

  function showClaim(showOriginal = false) {
    flushSync(() => {
      setView('ledger');
      setFilter('All');
      setOriginalOpen(showOriginal);
      onNavigate(1);
    });
    claimRef.current?.focus({ preventScroll: true });
    claimRef.current?.scrollIntoView({
      block: 'center',
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches
        ? 'instant'
        : 'smooth',
    });
  }

  function edit() {
    setDraft(response.submitted_text);
    setEditing(true);
    setError('');
    onLockChange(true);
  }

  function cancelEdit() {
    active.current?.abort();
    setSaving(false);
    setEditing(false);
    setError('');
    onLockChange(false);
  }

  async function saveEdit() {
    if (saving || !draft.trim() || draft.length > MAX_CLAIM_LENGTH) return;
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    setSaving(true);
    setError('');
    try {
      const next = await submitSingleClaim(draft, controller.signal);
      if (controller.signal.aborted || active.current !== controller) return;
      onReplace(next);
      setEditing(false);
      setFilter('All');
      setEvidenceOpen(false);
      onLockChange(false);
    } catch (failure) {
      if (controller.signal.aborted || isAbortError(failure)) return;
      setError(
        failure instanceof Error
          ? failure.message
          : 'Reanalysis failed. Please retry.',
      );
    } finally {
      if (active.current === controller && !controller.signal.aborted)
        setSaving(false);
    }
  }

  function swapCases() {
    const nodes = Array.from(
      caseGridRef.current?.children ?? [],
    ) as HTMLElement[];
    const before = new Map(
      nodes.map((node) => [node.dataset.side, node.getBoundingClientRect()]),
    );
    flushSync(() => setReverse((value) => !value));
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    for (const node of nodes) {
      const previous = before.get(node.dataset.side);
      if (!previous) continue;
      const next = node.getBoundingClientRect();
      node.animate(
        [
          {
            transform: `translate(${previous.left - next.left}px, ${previous.top - next.top}px)`,
          },
          { transform: 'translate(0, 0)' },
        ],
        { duration: 240, easing: 'cubic-bezier(.2,0,.38,.9)' },
      );
    }
  }

  const badge = (
    <span className={`verdict ${verdict.tone}`}>
      <span aria-hidden="true">{verdict.symbol}</span>
      {verdict.label}
    </span>
  );

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">
            {step === 1
              ? 'Claims & evidence'
              : 'One question · One shared evidence pool'}
          </p>
          <h1 ref={headingRef} tabIndex={-1}>
            {step === 1
              ? 'What does the evidence say?'
              : context.question || 'Compare the cases'}
          </h1>
          {step === 1 && context.question && (
            <p className="question-line">{context.question}</p>
          )}
        </div>
      </div>

      {step === 1 ? (
        <>
          <Tabs value={view} onValueChange={(value) => setView(String(value))}>
            <div className="review-toolbar">
              <TabsList className="view-tabs">
                <TabsTrigger value="ledger" disabled={editing}>
                  <FileText /> Claim review
                </TabsTrigger>
                <TabsTrigger value="graph" disabled={editing}>
                  <GitBranch /> Evidence map
                </TabsTrigger>
              </TabsList>
              <span className="small-label">
                1 claim · {included ? 1 : 0} included in perspectives
              </span>
            </div>
            <TabsContent value="ledger">
              <fieldset
                className="claim-filters"
                aria-label="Filter claims"
                disabled={editing}
              >
                {(['All', 'With evidence', 'Unresolved'] as const).map(
                  (label) => (
                    <button
                      key={label}
                      type="button"
                      aria-pressed={filter === label}
                      onClick={() => setFilter(label)}
                    >
                      {label}
                    </button>
                  ),
                )}
              </fieldset>
              <div className="combined-claims">
                {matchesReviewFilter(response, filter) ? (
                  <article
                    ref={claimRef}
                    id="live-claim-C1"
                    tabIndex={-1}
                    aria-labelledby="live-review-title"
                    className={`claim-review selected ${included ? '' : 'excluded'}`}
                  >
                    <div className="claim-review-meta">
                      <span className="small-label">
                        C1 / {claimType}
                        {included ? '' : ' · Excluded from perspectives'}
                      </span>
                      <div className="row">
                        <button
                          type="button"
                          className="text-button"
                          disabled={editing}
                          onClick={edit}
                          aria-label="Edit C1"
                        >
                          <Pencil size={13} /> Edit
                        </button>
                        <label
                          className="include-control"
                          htmlFor="live-include"
                        >
                          <Checkbox
                            id="live-include"
                            checked={included}
                            disabled={editing}
                            onCheckedChange={(checked) =>
                              onInclude(checked === true)
                            }
                            aria-label="Include C1 in perspectives"
                          />{' '}
                          Include
                        </label>
                      </div>
                    </div>
                    <h2 id="live-review-title">{response.submitted_text}</h2>
                    {editing ? (
                      <div className="edit-area">
                        <label className="sr-only" htmlFor="live-edit-claim">
                          Edit C1
                        </label>
                        <textarea
                          ref={editRef}
                          id="live-edit-claim"
                          value={draft}
                          maxLength={MAX_CLAIM_LENGTH}
                          disabled={saving}
                          onChange={(event) => setDraft(event.target.value)}
                        />
                        <p className="small-label">
                          Save to verify the new wording and replace its verdict
                          and evidence. The previous result remains attached to
                          the previous wording until this succeeds.
                        </p>
                        {error && (
                          <p role="alert" className="notice">
                            {error} The edited claim has not been verified.
                          </p>
                        )}
                        <div className="row">
                          <button
                            type="button"
                            className="primary"
                            disabled={saving || !draft.trim()}
                            onClick={() => void saveEdit()}
                          >
                            {saving ? 'Verifying…' : 'Save claim'}
                          </button>
                          <button
                            type="button"
                            className="secondary"
                            onClick={cancelEdit}
                          >
                            {saving ? 'Cancel request' : 'Cancel'}
                          </button>
                        </div>
                      </div>
                    ) : (
                      <>
                        <div className="claim-conclusion">
                          {badge}
                          <p>{result.explanation}</p>
                        </div>
                        {result.reasons
                          .filter(
                            (reason) => reason.message !== result.explanation,
                          )
                          .map((reason) => (
                            <p className="demo-note" key={reason.code}>
                              {reason.message}
                            </p>
                          ))}
                        {hasEvidence ? (
                          <div
                            className="inline-evidence"
                            aria-label="Evidence for C1"
                          >
                            <button
                              type="button"
                              className="evidence-summary"
                              onClick={() => setEvidenceOpen(true)}
                              aria-label={`Inspect ${summary.title}: calculation and provenance`}
                            >
                              <span className="evidence-summary-name">
                                <span className="small-label">
                                  {summary.provider} · Live
                                </span>
                                <strong>{summary.title}</strong>
                              </span>
                              <span className="evidence-summary-values">
                                <span>{summary.values}</span>
                                <small>
                                  {summary.change
                                    ? `Change: ${summary.change}`
                                    : 'No calculation returned'}
                                </small>
                              </span>
                              <ArrowRight size={16} aria-hidden="true" />
                            </button>
                          </div>
                        ) : (
                          <p className="section-note">
                            No observations were returned.{' '}
                            <button
                              type="button"
                              className="text-button"
                              onClick={() => setEvidenceOpen(true)}
                            >
                              Inspect interpretation and reasons{' '}
                              <ArrowRight size={14} />
                            </button>
                          </p>
                        )}
                      </>
                    )}
                    <details
                      className="claim-source"
                      open={originalOpen}
                      onToggle={(event) =>
                        setOriginalOpen(event.currentTarget.open)
                      }
                    >
                      <summary>
                        Original comment <ChevronRight size={14} />
                      </summary>
                      <div className="source-segment">
                        <div className="row">
                          <strong>Your input</strong>
                          <span className="small-label">S1</span>
                        </div>
                        <p>{context.originalText}</p>
                      </div>
                      {context.originalText !== response.submitted_text && (
                        <p className="small-label">
                          C1 was revised from this original input.
                        </p>
                      )}
                      {source && (
                        <a
                          className="text-button"
                          href={source}
                          target="_blank"
                          rel="noreferrer"
                        >
                          <Link2 size={14} /> Original source ↗
                        </a>
                      )}
                      {context.sourceUrl && (
                        <p className="small-label">
                          Source reference supplied by you; its page has not
                          been fetched or verified.
                        </p>
                      )}
                    </details>
                  </article>
                ) : (
                  <p className="section-note">No claims in this group.</p>
                )}
              </div>
            </TabsContent>
            <TabsContent value="graph">
              <LiveEvidenceMap
                response={response}
                context={context}
                included={included}
                onClaim={showClaim}
                onEvidence={() => setEvidenceOpen(true)}
              />
            </TabsContent>
          </Tabs>
          <div className="bottom-nav">
            <button
              type="button"
              className="secondary"
              disabled={editing}
              onClick={() => onNavigate(0)}
            >
              <ArrowLeft size={16} /> Edit input
            </button>
            <button
              type="button"
              className="primary"
              disabled={editing}
              onClick={() => onNavigate(2)}
            >
              Compare the cases <ArrowRight size={16} />
            </button>
          </div>
        </>
      ) : (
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
                    implemented in the backend yet. No argument has been
                    generated for this question.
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
                      The claim verdict checks its stated comparison. It does
                      not establish a supporting or opposing case for the
                      central question.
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
              The backend does not yet combine supporting and opposing cases
              into a synthesis. The verified claim and the selected evidence
              remain available below.
            </p>
            <details
              className="live-breakdown"
              open={breakdownOpen}
              onToggle={(event) => setBreakdownOpen(event.currentTarget.open)}
            >
              <summary className="synthesis-toggle">
                {breakdownOpen
                  ? 'Hide claim breakdown'
                  : 'Inspect claim breakdown'}{' '}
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
                      No unresolved included claim. Generating the perspectives
                      and synthesis is still unavailable.
                    </p>
                  )}
                </div>
              </div>
            </details>
            <div className="arbiter-foot">
              Inclusion controls the shared evidence selection. Swapping sides
              does not change the claim verdict or evidence.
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
      )}

      <Sheet open={evidenceOpen} onOpenChange={setEvidenceOpen}>
        <SheetContent
          className="evidence-sheet live-evidence-sheet"
          side="right"
        >
          <SheetHeader>
            <p className="eyebrow">Evidence &amp; calculation</p>
            <SheetTitle>Follow the source.</SheetTitle>
            <SheetDescription>
              Source observations, the backend calculation and provenance for
              this claim.
            </SheetDescription>
          </SheetHeader>
          <div className="sheet-evidence">
            <LiveClaimReview response={response} />
          </div>
        </SheetContent>
      </Sheet>
    </>
  );
}

export function LiveEvidenceMap({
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
