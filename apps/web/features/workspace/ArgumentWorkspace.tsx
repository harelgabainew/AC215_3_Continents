'use client';

import { useEffect, useRef, useState, type ReactNode } from 'react';
import type {
  EvidenceView,
  PreparedCheckDisplay,
} from '@/features/evidence/preparation-view';
import {
  MAX_CLAIM_LENGTH,
  submitSingleClaim,
  isAbortError,
} from '@/api/client';
import { sourceUrl, verdictDisplay } from '@/api/contracts';
import type { LiveWorkspaceProps } from '@/state/live-types';
import LiveClaimReview from '@/features/evidence/LiveClaimReview';
import EvidenceCoverage from '@/features/evidence/EvidenceCoverage';
import { evidenceSummary } from '@/features/evidence/evidence-summary';
import ERERelationshipEvidence from './ERERelationshipEvidence';

/** The two observations behind a claim, in words a reader can check at a glance. */
function ClaimData({
  summary,
}: {
  summary: NonNullable<ReturnType<typeof evidenceSummary>>;
}) {
  const [first, second] = summary.points;
  return (
    <p className="claim-reason claim-data">
      <span>{summary.title}:</span> <strong>{first.value}</strong> in{' '}
      {first.label} → <strong>{second.value}</strong> in {second.label}
      {summary.units && (
        <span className="claim-data-units"> · {summary.units}</span>
      )}
      {summary.change && (
        <span className="claim-data-change"> · change {summary.change}</span>
      )}
    </p>
  );
}
import { ArrowRight, GitMerge, Pencil, Plus, Quote } from 'lucide-react';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from '@/components/ui/sheet';

type ArgumentProps = Omit<LiveWorkspaceProps, 'response'> & {
  response: EvidenceView;
  preparationControls?: {
    onEdit: () => void;
    busy: boolean;
    actions: ReactNode;
    checks: Record<string, PreparedCheckDisplay>;
    emptyMessage?: string;
    onAssessment?: () => void;
  };
};
/** One speaker, one parent argument; selection never changes factual results. */
export default function ArgumentWorkspace({
  response,
  context,
  step,
  headingRef,
  onReplace,
  onNavigate,
  onNew,
  onLockChange,
  stepper,
  preparationControls,
}: ArgumentProps) {
  const graph = response.argument ?? {
    statements: [],
    links: [],
    status: 'error',
    uncertainties: [],
  };
  const [selected, setSelected] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(response.submitted_text);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const active = useRef<AbortController | null>(null);
  const textarea = useRef<HTMLTextAreaElement>(null);
  const results = new Map(
    response.claim_results.map((r) => [r.claim.claim_id, r]),
  );
  const executions = new Map(
    (response.executions ?? []).map((e) => [e.statement_id, e]),
  );
  const selectedResult = selected ? results.get(selected) : undefined;
  const selectedStatement = graph.statements.find((s) => s.id === selected);
  const originalSource = sourceUrl(context.sourceUrl);
  useEffect(
    () => () => {
      active.current?.abort();
      onLockChange(false);
    },
    [onLockChange],
  );
  useEffect(() => {
    if (editing) textarea.current?.focus();
  }, [editing]);
  function edit() {
    if (preparationControls) {
      preparationControls.onEdit();
      return;
    }
    setDraft(response.submitted_text);
    setSelected(null);
    setEditing(true);
    setError('');
    onLockChange(true);
  }
  function cancel() {
    active.current?.abort();
    setSaving(false);
    setEditing(false);
    setError('');
    onLockChange(false);
  }
  async function save() {
    if (saving || !draft.trim() || draft.length > MAX_CLAIM_LENGTH) return;
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    setSaving(true);
    setError('');
    try {
      const next = await submitSingleClaim(
        draft,
        controller.signal,
        response.time_context
          ? {
              reference_date: response.time_context.reference_date,
              time_zone: response.time_context.time_zone,
            }
          : {},
      );
      if (controller.signal.aborted || active.current !== controller) return;
      onLockChange(false);
      onReplace(next);
    } catch (failure) {
      if (!controller.signal.aborted && !isAbortError(failure))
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
  if (editing)
    return (
      <section className="panel argument-edit" aria-busy={saving}>
        <h1>Edit your argument</h1>
        <p>
          Saving checks the entire argument again. Previous results are hidden
          while you edit.
        </p>
        <label htmlFor="live-edit-argument">One person&apos;s argument</label>
        <textarea
          ref={textarea}
          id="live-edit-argument"
          value={draft}
          maxLength={MAX_CLAIM_LENGTH}
          disabled={saving}
          onChange={(e) => setDraft(e.target.value)}
        />
        {error && <p role="alert">{error}</p>}
        {saving && (
          <output>Extracting claims and checking their evidence…</output>
        )}
        <button
          className="primary"
          disabled={saving || !draft.trim()}
          onClick={save}
        >
          Save argument
        </button>
        <button className="secondary" onClick={cancel}>
          {saving ? 'Cancel analysis' : 'Cancel edit'}
        </button>
      </section>
    );
  if (step !== 1)
    return (
      <section className="panel">
        <h1 ref={headingRef} tabIndex={-1}>
          {context.question || 'Compare the cases'}
        </h1>
        {stepper}
        <p className="perspectives-unavailable">
          Supporting and opposing cases are generated for discussions, not for
          single claims. Use the Discussion tab to compare cases.
        </p>
        <button onClick={() => onNavigate(1)}>
          Back to claims &amp; evidence
        </button>
      </section>
    );
  return (
    <div className="argument-workspace">
      <div className="page-heading">
        <div>
          <h1 ref={headingRef} tabIndex={-1}>
            What does the evidence say?
          </h1>
          {context.question && <p>{context.question}</p>}
        </div>
      </div>
      {stepper}
      <EvidenceCoverage
        response={response}
        preparedChecks={preparationControls?.checks}
      />
      <section className="panel argument-parent source-card is-main">
        <div className="source-card-head">
          <span className="source-avatar is-main" aria-hidden="true">
            <Quote size={14} />
          </span>
          <div className="source-card-who">
            <p className="source-card-label">One person&apos;s argument</p>
          </div>
          <button
            className="text-button source-card-action"
            disabled={preparationControls?.busy}
            onClick={edit}
          >
            <Pencil size={13} /> Edit argument
          </button>
          <button
            className="text-button source-card-action"
            disabled={preparationControls?.busy}
            onClick={onNew}
          >
            <Plus size={14} /> New argument
          </button>
        </div>
        <blockquote>{response.submitted_text}</blockquote>
        {context.originalText &&
          context.originalText !== response.submitted_text && (
            <details className="live-disclosure">
              <summary>Original argument before edits</summary>
              <blockquote>{context.originalText}</blockquote>
            </details>
          )}
        {originalSource && (
          <p className="small-label">
            <a href={originalSource} target="_blank" rel="noopener noreferrer">
              Original source
            </a>{' '}
            · Supplied for context; the source page was not fetched.
          </p>
        )}
        <div className="row status-badges argument-facts">
          <span className="fact-pill">
            {graph.statements.length}{' '}
            {graph.statements.length === 1 ? 'claim' : 'claims'}
          </span>
          <span className="fact-pill">
            {graph.links.length} asserted{' '}
            {graph.links.length === 1 ? 'relationship' : 'relationships'}
          </span>
        </div>
        {preparationControls?.emptyMessage ? (
          <output>{preparationControls.emptyMessage}</output>
        ) : graph.status === 'error' ? (
          <output>
            Argument extraction could not be completed. Edit the wording or try
            again; no factual verdict was produced.
          </output>
        ) : graph.status === 'overflow' ? (
          <output>
            This argument exceeds the supported limit of six statements or 240
            source tokens. Please shorten it; no claims were silently dropped.
          </output>
        ) : graph.status === 'no_claims' ? (
          <output>
            No checkable economic proposition was extracted. Add a statement
            with a measure and dates.
          </output>
        ) : null}
        {(graph.uncertainties ?? []).length > 0 && (
          <output>
            Some parts of the extraction need review. Relationship assessment
            may be blocked.
          </output>
        )}
      </section>
      <section className="argument-claims" aria-label="Claim review">
        {graph.statements.map((s) => {
          const r = results.get(s.id);
          const e = executions.get(s.id);
          const verdict = r ? verdictDisplay(r) : null;
          const prepared = preparationControls?.checks[s.id];
          const data = r ? evidenceSummary(r) : null;
          return (
            <article
              className="claim-review source-card"
              key={s.id}
              aria-labelledby={`argument-${s.id}`}
            >
              <div className="source-card-head">
                <span className="source-avatar claim-number" aria-hidden="true">
                  {s.id}
                </span>
                <h2 id={`argument-${s.id}`}>
                  <span className="sr-only">{s.id} — </span>
                  {s.text}
                </h2>
                <div className="claim-conclusion">
                  <span
                    className={`verdict ${verdict?.tone ?? 'insufficient'}`}
                  >
                    {verdict?.label ??
                      prepared?.label ??
                      (e?.status === 'provider_error'
                        ? 'Check unavailable'
                        : e?.status === 'skipped'
                          ? 'Not checked'
                          : 'Needs clarification')}
                  </span>
                </div>
              </div>
              {e?.resolved_text && e.resolved_text !== s.text && (
                <p className="claim-context">
                  <strong>With inherited context:</strong> {e.resolved_text}
                </p>
              )}
              {data ? (
                <ClaimData summary={data} />
              ) : (
                (prepared?.reason || e?.reason) && (
                  <p className="claim-reason">
                    {prepared?.reason || e?.reason}
                  </p>
                )
              )}
              {prepared?.reused && (
                <p className="small-label">Earlier evidence retained</p>
              )}
              {r && (
                <div className="claim-actions">
                  <button
                    className="text-button"
                    onClick={() => setSelected(s.id)}
                    aria-label={`View evidence for ${s.id}`}
                  >
                    View evidence <ArrowRight size={14} />
                  </button>
                </div>
              )}
            </article>
          );
        })}
      </section>
      {graph.links.length > 0 && (
        <section className="panel argument-relationships source-card">
          <div className="source-card-head">
            <span className="source-avatar" aria-hidden="true">
              <GitMerge size={14} />
            </span>
            <div className="source-card-who">
              <h2 className="source-card-label">Relationship assessment</h2>
            </div>
          </div>
          {graph.links.map((link) => {
            const a = response.relationships?.find(
              (item) => item.link_id === link.id,
            );
            return (
              <article key={link.id}>
                <h3>
                  {link.premise_ids.join(
                    link.premise_combination === 'any_of' ? ' or ' : ' + ',
                  )}{' '}
                  → {link.conclusion_id}{' '}
                  <span className="fact-pill">
                    {link.connective?.text ||
                      link.relation.replaceAll('_', ' ')}
                    {link.polarity === 'negative' ? ' (denied)' : ''}
                  </span>
                </h3>
                <dl className="relationship-rows">
                  <div>
                    <dt>Factual checks</dt>
                    <dd>{a?.reason}</dd>
                  </div>
                  <div>
                    <dt>Inference</dt>
                    <dd>
                      <strong className="relationship-verdict">
                        Relationship: Not assessed.
                      </strong>
                    </dd>
                  </div>
                </dl>
                {a && (
                  <ERERelationshipEvidence
                    assessment={a}
                    claimResults={response.claim_results}
                  />
                )}
              </article>
            );
          })}
        </section>
      )}
      {preparationControls?.actions}
      {(!preparationControls || preparationControls.onAssessment) && (
        <section className="argument-perspectives input-bottom">
          <button
            className="secondary"
            disabled={preparationControls?.busy}
            onClick={preparationControls?.onAssessment ?? (() => onNavigate(2))}
          >
            {preparationControls ? 'View assessment' : 'Compare the cases'}{' '}
            <ArrowRight size={15} />
          </button>
        </section>
      )}
      <Sheet
        open={selected !== null}
        onOpenChange={(open) => {
          if (!open) setSelected(null);
        }}
      >
        <SheetContent
          className="evidence-sheet live-evidence-sheet"
          side="right"
        >
          <SheetHeader>
            <SheetTitle>Evidence for {selected}</SheetTitle>
            <SheetDescription>{selectedStatement?.text}</SheetDescription>
          </SheetHeader>
          <div className="sheet-evidence">
            {selectedResult && (
              <LiveClaimReview
                response={response}
                selectedResult={selectedResult}
                showClaim={false}
              />
            )}
          </div>
        </SheetContent>
      </Sheet>
    </div>
  );
}
