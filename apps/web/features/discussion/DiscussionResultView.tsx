'use client';
/* oxlint-disable jsx-a11y/no-noninteractive-tabindex -- Keyboard users must be able to focus and scroll the contribution table on narrow screens. */
import { useState } from 'react';
import { ArrowRight, ArrowLeft } from 'lucide-react';
import { verdictDisplay } from '@/api/contracts';
import type {
  DiscussionJob,
  DiscussionNarrative,
  DiscussionRole,
  SourceRecord,
} from '@/api/discussion-contracts';
import LiveClaimReview from '@/features/evidence/LiveClaimReview';
import ERERelationshipEvidence from '@/features/workspace/ERERelationshipEvidence';
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';

const readable = (value: string) => value.replaceAll('_', ' ');
export function SourceDetails({
  record,
  onClaim,
}: {
  record: SourceRecord;
  onClaim: (sourceId: string, claimId: string) => void;
}) {
  const { source, classification, analysis, mentions } = record;
  return (
    <article
      className="discussion-source"
      id={`discussion-details-${source.id}`}
    >
      <h3>
        {source.id} · {source.author}
      </h3>
      <p className="discussion-original">{source.text}</p>
      <p className="small-label">
        {source.reply_to
          ? `Replies to ${source.reply_to}`
          : 'No explicit reply target'}{' '}
        · Source processing: {record.status}
        {record.error_code ? ` (${record.error_code})` : ''}
      </p>
      <dl className="metadata live-metadata">
        <dt>Expressed stance</dt>
        <dd>{classification.stance} (not a factual verdict)</dd>
        <dt>Relevance</dt>
        <dd>{classification.relevance}</dd>
        <dt>Content</dt>
        <dd>
          {classification.content_types.map(readable).join(', ') ||
            'Not classified'}
        </dd>
        <dt>Inflammatory language</dt>
        <dd>
          {classification.inflammatory_present === null
            ? 'Uncertain'
            : classification.inflammatory_present
              ? 'Present'
              : 'Not flagged'}
        </dd>
        <dt>Classification</dt>
        <dd>{classification.status}</dd>
      </dl>
      {classification.uncertainties.length > 0 && (
        <ul>
          {classification.uncertainties.map((text, i) => (
            <li key={i}>{text}</li>
          ))}
        </ul>
      )}
      <h4>Attributed propositions</h4>
      {mentions.length === 0 ? (
        <p>
          No extracted proposition. This contribution remains part of the
          discussion.
        </p>
      ) : (
        <ul className="discussion-mentions">
          {mentions.map((m) => (
            <li key={m.id}>
              <blockquote>{m.text}</blockquote>
              <p className="small-label">
                {m.id} · {readable(m.attribution)}
                {m.attributed_source_id
                  ? ` (${m.attributed_source_id})`
                  : ''} ·{' '}
                {m.endorsement} · Binding: {readable(m.binding_status)}
              </p>
              {m.binding_status !== 'bound' && (
                <p>
                  This proposition has no attributed factual result. Its wording
                  and uncertainty are retained.
                </p>
              )}
            </li>
          ))}
        </ul>
      )}
      {analysis && (
        <>
          {analysis.argument && (
            <section aria-label="Verification extraction">
              <h4>Verification extraction: {analysis.argument.status}</h4>
              {(analysis.argument.uncertainties ?? []).length > 0 && (
                <ul>
                  {analysis.argument.uncertainties?.map((text, i) => (
                    <li key={i}>{text}</li>
                  ))}
                </ul>
              )}
            </section>
          )}
          <h4>Source-scoped factual checks</h4>
          {analysis.argument?.statements.length === 0 && (
            <p>
              No checkable statement was extracted by the verification engine.
            </p>
          )}
          <ul className="discussion-checks">
            {(analysis.argument?.statements ?? []).map((statement) => {
              const execution = analysis.executions?.find(
                (e) => e.statement_id === statement.id,
              );
              const fact = analysis.claim_results.find(
                (r) => r.claim.claim_id === execution?.result_id,
              );
              const bound = mentions.some(
                (m) =>
                  m.binding_status === 'bound' &&
                  m.statement_id === statement.id,
              );
              return (
                <li key={statement.id}>
                  <strong>
                    {source.id} / {statement.id}
                  </strong>
                  <p>{statement.text}</p>
                  <p>
                    {bound
                      ? fact
                        ? verdictDisplay(fact).label
                        : readable(execution?.status ?? 'not_checked')
                      : 'Not attached to an attributed proposition'}
                  </p>
                  {!fact && execution?.reason && (
                    <p className="small-label">{execution.reason}</p>
                  )}
                  {!bound && (
                    <p className="small-label">
                      The verification engine selected this statement, but exact
                      speaker/mention binding was withheld. Its output does not
                      establish an attributed factual claim here.
                    </p>
                  )}
                  {fact && (
                    <button
                      type="button"
                      className="text-button"
                      onClick={() => onClaim(source.id, fact.claim.claim_id)}
                    >
                      Inspect {source.id} / {statement.id} evidence
                      {!bound ? ' (unbound engine output)' : ''}
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
          {!analysis.argument &&
            analysis.claim_results.map((fact) => (
              <button
                type="button"
                className="text-button"
                key={fact.claim.claim_id}
                onClick={() => onClaim(source.id, fact.claim.claim_id)}
              >
                Inspect {source.id} / {fact.claim.claim_id} engine output
              </button>
            ))}
          {(analysis.relationships ?? []).length > 0 && (
            <section className="discussion-relationships">
              <h4>All source relationships</h4>
              {analysis.relationships!.map((assessment) => {
                const attributed = assessment.required_statement_ids.every(
                  (id) =>
                    mentions.some(
                      (m) =>
                        m.binding_status === 'bound' && m.statement_id === id,
                    ),
                );
                return (
                  <article key={assessment.link_id}>
                    <h4>
                      {source.id} / {assessment.link_id}
                    </h4>
                    <p>
                      {attributed
                        ? 'Factual prerequisite gate'
                        : 'Underlying engine gate'}
                      : {assessment.gate}
                    </p>
                    <p>{assessment.reason}</p>
                    <p>
                      Relationship validity: not assessed. Supported
                      prerequisites do not establish an inference or causation.
                    </p>
                    {attributed ? (
                      <ERERelationshipEvidence assessment={assessment} />
                    ) : (
                      <>
                        <p>
                          Withheld from discussion: a required statement is not
                          bound to an attributed assertion.
                        </p>
                        <details>
                          <summary>
                            Inspect underlying engine statistical context
                          </summary>
                          <p className="demo-note">
                            This envelope belongs to the underlying engine
                            result. It is not attached as evidence for this
                            discussion relationship.
                          </p>
                          <ERERelationshipEvidence assessment={assessment} />
                        </details>
                      </>
                    )}
                  </article>
                );
              })}
            </section>
          )}
          {analysis.warnings.length > 0 && (
            <details>
              <summary>Verification warnings</summary>
              <ul>
                {analysis.warnings.map((warning, i) => (
                  <li key={i}>{warning}</li>
                ))}
              </ul>
            </details>
          )}
        </>
      )}
      {!analysis && (
        <p>
          Factual analysis is not available for this source. No factual verdict
          is implied.
        </p>
      )}
    </article>
  );
}

function Narrative({
  item,
  onCitation,
}: {
  item: DiscussionNarrative;
  onCitation: (id: string) => void;
}) {
  return (
    <div className="discussion-narrative">
      <p>{item.text}</p>
      <div className="citation-row">
        {item.citation_ids.map((id) => (
          <button
            type="button"
            className="id-link"
            aria-label={`Inspect ${id}`}
            key={id}
            onClick={() => onCitation(id)}
          >
            {id.replaceAll(':', ' · ')} <ArrowRight size={12} />
          </button>
        ))}
      </div>
    </div>
  );
}
function Role({
  role,
  title,
  onCitation,
}: {
  role: DiscussionRole;
  title: string;
  onCitation: (id: string) => void;
}) {
  return (
    <section
      className={`panel discussion-role ${role.role === 'arbiter' ? 'arbiter' : `case-panel ${role.role === 'support' ? 'support' : 'refute'}`}`}
      aria-label={title}
    >
      {role.role === 'arbiter' ? (
        <div className="arbiter-heading">
          <p className="eyebrow">Arbiter synthesis</p>
          <h2>{title}</h2>
        </div>
      ) : (
        <div className="case-title">
          <p className="side-label">
            <span aria-hidden="true" />
            {title}
          </p>
        </div>
      )}
      <p className="small-label">
        {role.status === 'completed'
          ? 'AI-generated interpretation'
          : readable(role.status)}
      </p>
      {role.status !== 'completed' ? (
        <p>
          {role.status === 'pending'
            ? 'No report has been completed for this role.'
            : 'This report is unavailable. Completed factual evidence remains available in Claims & evidence.'}
        </p>
      ) : (
        <>
          {role.summary.map((item, i) => (
            <Narrative key={i} item={item} onCitation={onCitation} />
          ))}
          <details>
            <summary>Assessment of every contribution</summary>
            {role.contributions.map((c) => (
              <article key={c.source_id}>
                <h4>{c.source_id}</h4>
                <Narrative item={c.summary} onCitation={onCitation} />
                <Narrative item={c.assessment} onCitation={onCitation} />
              </article>
            ))}
          </details>
          <h4>Conclusion and limits</h4>
          {role.conclusion.map((item, i) => (
            <Narrative key={i} item={item} onCitation={onCitation} />
          ))}
          <p className="demo-note">
            Check the linked sources. Factual checks remain separate from this
            interpretation.
          </p>
        </>
      )}
      <details>
        <summary>Role provenance</summary>
        <dl className="metadata live-metadata">
          <dt>Model</dt>
          <dd>{role.model ?? 'Not run'}</dd>
          <dt>Prompt</dt>
          <dd>{role.prompt_version ?? 'Not run'}</dd>
          <dt>Evidence revision</dt>
          <dd>{role.evidence_revision ?? 'Not attached'}</dd>
          <dt>Tokens</dt>
          <dd>
            {role.input_tokens} input / {role.output_tokens} output
          </dd>
          <dt>Semantic review</dt>
          <dd>{readable(role.semantic_status)}</dd>
          {role.error_code && (
            <>
              <dt>Service outcome</dt>
              <dd>{role.error_code}</dd>
            </>
          )}
        </dl>
      </details>
    </section>
  );
}

export default function DiscussionResultView({
  job,
  view = 'evidence',
}: {
  job: DiscussionJob;
  view?: 'evidence' | 'perspectives';
}) {
  const [selection, setSelection] = useState<{
    sourceId: string;
    claimId?: string;
    citationId?: string;
  } | null>(null);
  const result = job.result;
  if (!result)
    return (
      <p className="demo-note">
        No evidence record has been published yet. Stage status above comes from
        the server.
      </p>
    );
  const selectedSource = result.sources.find(
    (s) => s.source.id === selection?.sourceId,
  );
  const citation = result.citations.find((c) => c.id === selection?.citationId);
  const selectedResult = selectedSource?.analysis?.claim_results.find(
    (r) => r.claim.claim_id === selection?.claimId,
  );
  function cite(id: string) {
    const c = result!.citations.find((item) => item.id === id);
    if (!c) return;
    const s = result!.sources.find((item) => item.source.id === c.source_id);
    const execution = s?.analysis?.executions?.find(
      (e) => e.statement_id === c.statement_id,
    );
    setSelection({
      sourceId: c.source_id,
      citationId: id,
      ...(execution?.result_id ? { claimId: execution.result_id } : {}),
    });
  }
  function exportReceipt() {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(job, null, 2)], { type: 'application/json' }),
    );
    const link = document.createElement('a');
    link.href = url;
    link.download = `discussion-${job.job_id}.json`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 0);
  }
  return (
    <div className="discussion-results">
      <section className="panel argument-parent discussion-target">
        <h2 className="eyebrow">Original main target</h2>
        <blockquote className="discussion-original">
          {result.target.text}
        </blockquote>
        <p className="small-label">
          {result.target.author} · {result.target.source_id} · Target kind:{' '}
          {result.target.kind}
        </p>
        <p className="demo-note">
          Source positions, factual checks and reasoning are separate. A
          normative preference is not a true/false numerical claim.
        </p>
      </section>
      {view === 'evidence' && (
        <section aria-label="All contributions">
          <div className="section-heading">
            <h2>Every contribution</h2>
            <span className="small-label">
              {result.sources.length} sources · source positions are not factual
              verdicts
            </span>
          </div>
          <details className="live-disclosure discussion-overview">
            <summary>All contribution classifications</summary>
            <section
              className="discussion-table-scroll"
              aria-label="Contribution table"
              tabIndex={0}
            >
              <table>
                <caption>
                  Source attribution and processing, including non-factual
                  contributions
                </caption>
                <thead>
                  <tr>
                    <th>Source / supplied author</th>
                    <th>Expressed stance</th>
                    <th>Content</th>
                    <th>Processing</th>
                  </tr>
                </thead>
                <tbody>
                  {result.sources.map((s) => (
                    <tr key={s.source.id}>
                      <th scope="row">
                        <a href={`#discussion-source-${s.source.id}`}>
                          {s.source.id} / {s.source.author}
                        </a>
                      </th>
                      <td>{s.classification.stance}</td>
                      <td>
                        {s.classification.content_types
                          .map(readable)
                          .join(', ') || 'Unclassified'}
                      </td>
                      <td>{s.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          </details>
          {result.sources.map((s) => (
            <article
              className="claim-review discussion-contribution"
              key={s.source.id}
              id={`discussion-source-${s.source.id}`}
            >
              <div className="claim-review-meta">
                <span className="small-label">
                  {s.source.id} / {s.source.author}
                </span>
                <span className="small-label">{s.status}</span>
              </div>
              <h3 className="discussion-original">{s.source.text}</h3>
              <p className="small-label">
                {readable(s.classification.stance)} ·{' '}
                {s.classification.content_types.map(readable).join(', ') ||
                  'Unclassified'}
                {s.classification.inflammatory_present
                  ? ' · Inflammatory language flagged'
                  : ''}
              </p>
              <ul className="discussion-fact-summary">
                {(s.analysis?.claim_results ?? []).map((fact) => {
                  const statementId = s.analysis?.executions?.find(
                    (e) => e.result_id === fact.claim.claim_id,
                  )?.statement_id;
                  const bound = s.mentions.some(
                    (m) =>
                      m.binding_status === 'bound' &&
                      m.statement_id === statementId,
                  );
                  const verdict = verdictDisplay(fact);
                  return (
                    <li key={fact.claim.claim_id}>
                      <span
                        className={`verdict ${bound ? verdict.tone : 'insufficient'}`}
                      >
                        {bound ? verdict.label : 'Unbound engine output'}
                      </span>
                      <button
                        type="button"
                        className="id-link"
                        onClick={() =>
                          setSelection({
                            sourceId: s.source.id,
                            claimId: fact.claim.claim_id,
                          })
                        }
                        aria-label={`Inspect ${s.source.id} / ${fact.claim.claim_id} evidence`}
                      >
                        {fact.claim.claim_text}
                        <ArrowRight size={12} />
                      </button>
                    </li>
                  );
                })}
              </ul>
              <div className="row spread discussion-contribution-actions">
                <p className="small-label">
                  {s.analysis?.claim_results.length
                    ? `${s.analysis.claim_results.length} factual checks`
                    : 'No completed factual check'}
                  {s.analysis?.relationships?.length
                    ? ` · ${s.analysis.relationships.length} relationships`
                    : ''}
                  {s.classification.uncertainties.length ||
                  s.analysis?.argument?.status === 'partial' ||
                  s.analysis?.argument?.uncertainties?.length
                    ? ' · Review extraction uncertainty'
                    : ''}
                </p>
                <button
                  type="button"
                  className="text-button"
                  onClick={() => setSelection({ sourceId: s.source.id })}
                  aria-label={`Review contribution ${s.source.id}`}
                >
                  Review contribution <ArrowRight size={14} />
                </button>
              </div>
            </article>
          ))}
        </section>
      )}
      {view === 'perspectives' && (
        <>
          <section aria-label="Cases from the same evidence">
            <div className="comparison-toolbar">
              <p className="small-label">
                {result.sources.length} contributions · one shared evidence
                record
              </p>
              <span className="small-label">
                Generated interpretations · review citations
              </span>
            </div>
            <div className="cases-grid discussion-cases">
              <Role
                role={result.roles.support}
                title="Supporting case"
                onCitation={cite}
              />
              <Role
                role={result.roles.oppose}
                title="Opposing case"
                onCitation={cite}
              />
            </div>
          </section>
          <Role
            role={result.roles.arbiter}
            title="Arbiter assessment"
            onCitation={cite}
          />
        </>
      )}
      {result.warnings.length > 0 && (
        <details className="live-disclosure">
          <summary>Evidence and report limitations</summary>
          <ul>
            {result.warnings.map((w, i) => (
              <li key={i}>{w}</li>
            ))}
          </ul>
        </details>
      )}
      <details className="live-disclosure">
        <summary>Job and evidence provenance</summary>
        <dl className="metadata live-metadata">
          <dt>Job</dt>
          <dd>{job.job_id}</dd>
          <dt>Input revision</dt>
          <dd>{job.input_revision}</dd>
          <dt>Result revision</dt>
          <dd>{job.revision}</dd>
          <dt>Evidence revision</dt>
          <dd>{result.evidence_revision}</dd>
          <dt>Reference date</dt>
          <dd>
            {job.time_context.reference_date} ({job.time_context.time_zone})
          </dd>
          <dt>Expires</dt>
          <dd>{job.expires_at}</dd>
        </dl>
        <button type="button" className="secondary" onClick={exportReceipt}>
          Download my discussion receipt
        </button>
        <p className="small-label">
          The download includes your original discussion text and received
          evidence.
        </p>
      </details>
      <Sheet
        open={selection !== null}
        onOpenChange={(open) => {
          if (!open) setSelection(null);
        }}
      >
        <SheetContent
          className="evidence-sheet live-evidence-sheet"
          side="right"
        >
          <SheetHeader>
            <SheetTitle>
              {citation?.label ?? `Evidence for ${selection?.sourceId ?? ''}`}
            </SheetTitle>
            <SheetDescription>
              {citation?.kind === 'source'
                ? 'Source assertion: this establishes what the participant said, not whether it is true.'
                : 'Source-scoped evidence and provenance. An unresolved check remains unresolved.'}
            </SheetDescription>
          </SheetHeader>
          <div className="sheet-evidence">
            {selectedSource && (citation || selectedResult) && (
              <>
                <p className="small-label">
                  {selectedSource.source.id} · {selectedSource.source.author}
                </p>
                <blockquote>{selectedSource.source.text}</blockquote>
              </>
            )}
            {selectedSource && !citation && !selectedResult && (
              <SourceDetails
                record={selectedSource}
                onClaim={(sourceId, claimId) =>
                  setSelection({ sourceId, claimId })
                }
              />
            )}
            {selectedSource?.analysis && selectedResult && (
              <>
                <button
                  type="button"
                  className="text-button"
                  onClick={() =>
                    setSelection({ sourceId: selectedSource.source.id })
                  }
                >
                  <ArrowLeft size={14} /> Back to contribution
                </button>
                <LiveClaimReview
                  response={selectedSource.analysis}
                  selectedResult={selectedResult}
                />
              </>
            )}
            {citation?.kind === 'claim' && !selectedResult && (
              <p>
                This attributed proposition has no completed factual result.
                Review its uncertainty in the source details.
              </p>
            )}
            {citation?.kind === 'relationship' &&
              selectedSource?.analysis?.relationships
                ?.filter((r) => r.link_id === citation.relationship_id)
                .map((r) => (
                  <div key={r.link_id}>
                    <h3>
                      {citation.source_id} / {r.link_id}
                    </h3>
                    <p>{r.reason}</p>
                    <p>
                      Factual gate: {r.gate}. Relationship validity remains
                      unassessed.
                    </p>
                    <ERERelationshipEvidence assessment={r} />
                  </div>
                ))}
          </div>
        </SheetContent>
      </Sheet>
    </div>
  );
}
