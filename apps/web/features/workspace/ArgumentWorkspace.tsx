'use client';

import { useEffect, useRef, useState } from 'react';
import {
  MAX_CLAIM_LENGTH,
  submitSingleClaim,
  isAbortError,
} from '@/api/client';
import { sourceUrl, verdictDisplay } from '@/api/contracts';
import type { LiveWorkspaceProps } from '@/state/live-types';
import LiveClaimReview from '@/features/evidence/LiveClaimReview';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from '@/components/ui/sheet';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';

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
  included,
  onInclude,
}: LiveWorkspaceProps) {
  const graph = response.argument!;
  const [selected, setSelected] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(response.submitted_text);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [view, setView] = useState('claims');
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
        <p>
          Supporting, challenging and synthesis agents are not implemented.
          Individual claim evidence is available for review.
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
          <p className="eyebrow">Claims &amp; evidence</p>
          <h1 ref={headingRef} tabIndex={-1}>
            What does the evidence say?
          </h1>
          {context.question && <p>{context.question}</p>}
        </div>
      </div>
      <section className="panel argument-parent">
        <p className="eyebrow">One person&apos;s argument</p>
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
        <p>
          {graph.statements.length}{' '}
          {graph.statements.length === 1 ? 'claim' : 'claims'} ·{' '}
          {graph.links.length} asserted{' '}
          {graph.links.length === 1 ? 'relationship' : 'relationships'}
        </p>
        {graph.status === 'error' ? (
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
        ) : (
          <p className="small-label">
            Review the extracted claims against your original wording.
            Extraction is not guaranteed complete.
          </p>
        )}
        {(graph.uncertainties ?? []).length > 0 && (
          <output>
            Some parts of the extraction need review. Relationship assessment
            may be blocked.
          </output>
        )}
        <button className="secondary" onClick={edit}>
          Edit argument
        </button>{' '}
        <button className="text-button" onClick={onNew}>
          New argument
        </button>
      </section>
      <Tabs value={view} onValueChange={(value) => setView(String(value))}>
        <TabsList className="view-tabs">
          <TabsTrigger value="claims">Claim review</TabsTrigger>
          <TabsTrigger value="map">Evidence map</TabsTrigger>
        </TabsList>
        <TabsContent value="claims">
          <div className="argument-claims">
            {graph.statements.map((s) => {
              const r = results.get(s.id);
              const e = executions.get(s.id);
              const verdict = r ? verdictDisplay(r) : null;
              return (
                <article
                  className="claim-review"
                  key={s.id}
                  aria-labelledby={`argument-${s.id}`}
                >
                  <h2 id={`argument-${s.id}`}>
                    {s.id} — {s.text}
                  </h2>
                  {e?.resolved_text && e.resolved_text !== s.text && (
                    <p>
                      <strong>With inherited context:</strong> {e.resolved_text}
                    </p>
                  )}
                  <div className="claim-conclusion">
                    <span
                      className={`verdict ${verdict?.tone ?? 'insufficient'}`}
                    >
                      {verdict?.label ??
                        (e?.status === 'provider_error'
                          ? 'Check unavailable'
                          : e?.status === 'skipped'
                            ? 'Not checked'
                            : 'Needs clarification')}
                    </span>
                  </div>
                  <p>{e?.reason}</p>
                  {r && (
                    <button
                      className="secondary"
                      onClick={() => setSelected(s.id)}
                      aria-label={`View evidence for ${s.id}`}
                    >
                      View evidence
                    </button>
                  )}
                </article>
              );
            })}
          </div>
        </TabsContent>
        <TabsContent value="map">
          <section className="panel">
            <h2>From argument to evidence</h2>
            <p>
              Each claim belongs to the original argument above. Source evidence
              and asserted relationships are different connections.
            </p>
            <ul>
              {graph.statements.map((s) => (
                <li key={s.id}>
                  <strong>{s.id}</strong> — {s.text}
                  {results.has(s.id) && (
                    <>
                      {' '}
                      ·{' '}
                      <button
                        className="secondary"
                        onClick={() => setSelected(s.id)}
                      >
                        Source evidence for {s.id}
                      </button>
                    </>
                  )}
                </li>
              ))}
            </ul>
            <p>
              Asserted relationships are listed below. An arrow records the
              speaker&apos;s reasoning; it does not establish that reasoning.
            </p>
          </section>
        </TabsContent>
      </Tabs>
      {graph.links.length > 0 && (
        <section className="panel argument-relationships">
          <h2>Relationship assessment</h2>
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
                  → {link.conclusion_id}
                </h3>
                <p>
                  Asserted connection:{' '}
                  {link.connective?.text || link.relation.replaceAll('_', ' ')}
                  {link.polarity === 'negative' ? ' (denied)' : ''}
                </p>
                <p>
                  <strong>Factual checks:</strong> {a?.reason}
                </p>
                <p>
                  <strong>Relationship: Not assessed.</strong>{' '}
                  {a?.ere_status === 'blocked'
                    ? 'Required factual or extraction checks prevent this assessment.'
                    : a?.ere_status === 'unsupported'
                      ? 'This relationship structure is not supported.'
                      : 'ERE is not implemented yet.'}
                </p>
                <p className="small-label">
                  Supported facts do not prove an inference. Correlation or
                  predictive improvement alone would not establish causation.
                </p>
              </article>
            );
          })}
        </section>
      )}
      <section className="panel argument-perspectives">
        <label className="include-control">
          <input
            type="checkbox"
            checked={included}
            onChange={(e) => onInclude(e.target.checked)}
          />{' '}
          Include this argument&apos;s evidence in perspectives
        </label>
        <p className="small-label">
          Perspective generation is not implemented.
        </p>
        <button className="secondary" onClick={() => onNavigate(2)}>
          Compare the cases
        </button>
      </section>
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
            <p className="small-label">
              Original argument: {response.submitted_text}
            </p>
            {selectedResult && (
              <LiveClaimReview
                response={response}
                selectedResult={selectedResult}
              />
            )}
          </div>
        </SheetContent>
      </Sheet>
    </div>
  );
}
