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
import { sourceUrl } from '@/api/contracts';
import type { LiveWorkspaceProps } from '@/state/live-types';
import LiveClaimReview from '@/features/evidence/LiveClaimReview';
import EvidenceCoverage from '@/features/evidence/EvidenceCoverage';
import ReviewInfo from '@/features/evidence/ReviewInfo';
import ArgumentDecomposition, {
  ArgumentQuote,
  statementStatus,
} from './ArgumentDecomposition';

import { ArrowRight, Pencil, Plus, Quote } from 'lucide-react';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from '@/components/ui/sheet';

type ArgumentProps = Omit<LiveWorkspaceProps, 'response' | 'onNavigate'> & {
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
  headingRef,
  onReplace,
  onNew,
  onLockChange,
  stepper,
  preparationControls,
}: ArgumentProps) {
  const graph = response.argument ?? {
    statements: [],
    links: [],
    disjunction: [],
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
  const selectedExecution = selected ? executions.get(selected) : undefined;
  const selectedCheck = selected
    ? preparationControls?.checks[selected]
    : undefined;
  const selectedReason = selectedCheck?.reason || selectedExecution?.reason;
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
        <ArgumentQuote text={response.submitted_text} links={graph.links} />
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
            <ReviewInfo label="Source details">
              <p>
                The link was supplied for context. The app did not fetch the
                source page.
              </p>
            </ReviewInfo>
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
          {graph.disjunction.length > 1 && (
            <span className="fact-pill">
              Alternatives: {graph.disjunction.join(' or ')}
            </span>
          )}
          <ReviewInfo label="Evidence coverage">
            <EvidenceCoverage
              response={response}
              preparedChecks={preparationControls?.checks}
            />
          </ReviewInfo>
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
        {(graph.status === 'partial' || !!graph.uncertainties?.length) && (
          <output>Some parts of the extraction need review.</output>
        )}
      </section>
      <ArgumentDecomposition
        statements={graph.statements}
        links={graph.links}
        results={results}
        executions={executions}
        assessments={response.relationships ?? []}
        preparedChecks={preparationControls?.checks}
        onEvidence={setSelected}
      />
      {preparationControls?.actions}
      {preparationControls?.onAssessment && (
        <section className="argument-perspectives input-bottom">
          <button
            className="secondary"
            disabled={preparationControls.busy}
            onClick={preparationControls.onAssessment}
          >
            View assessment <ArrowRight size={15} />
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
            {selectedResult ? (
              <LiveClaimReview
                response={response}
                selectedResult={selectedResult}
                showClaim={false}
              />
            ) : (
              selectedStatement && (
                <div className="review-card claim-unavailable">
                  <h3>
                    {
                      statementStatus(
                        undefined,
                        selectedExecution,
                        selectedCheck,
                      ).label
                    }
                  </h3>
                  {selectedExecution?.resolved_text &&
                    selectedExecution.resolved_text !==
                      selectedStatement.text && (
                      <p>
                        <strong>With inherited context</strong>{' '}
                        {selectedExecution.resolved_text}
                      </p>
                    )}
                  <p>
                    {selectedReason ||
                      'No factual evidence is available for this statement.'}
                  </p>
                </div>
              )
            )}
          </div>
        </SheetContent>
      </Sheet>
    </div>
  );
}
