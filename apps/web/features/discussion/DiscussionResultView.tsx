'use client';
/* oxlint-disable jsx-a11y/no-noninteractive-tabindex -- Keyboard users must be able to focus and scroll the contribution table on narrow screens. */
import { useState } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  Scale,
  ThumbsDown,
  ThumbsUp,
} from 'lucide-react';
import { verdictDisplay } from '@/api/contracts';
import type {
  DiscussionJob,
  DiscussionNarrative,
  DiscussionRole,
  SourceRecord,
} from '@/api/discussion-contracts';
import LiveClaimReview from '@/features/evidence/LiveClaimReview';
import PreparationSummary from '@/features/evidence/PreparationSummary';
import EvidenceCoverage from '@/features/evidence/EvidenceCoverage';
import {
  CHECK_LABELS,
  contributionCheckSummary,
  statementChecks,
} from '@/features/evidence/coverage';
import ClassificationTags from './ClassificationTags';
import { fieldUncertain } from './classification-tags';
import AuthorAvatar from '@/features/input/AuthorAvatar';
import StatusBadge from '@/features/input/StatusBadge';
import CaseCoverage from './CaseCoverage';
import FindingCase from './FindingCase';
import ERERelationshipEvidence from '@/features/workspace/ERERelationshipEvidence';
import {
  discussionCitationLabel,
  discussionSourceLabel,
} from './citation-labels';
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';

const readable = (value: string) => value.replaceAll('_', ' ');
const SOURCE_STATUS: Record<string, string> = {
  pending: 'Not analyzed yet',
  partial: 'Partly analyzed',
  error: 'Analysis error',
};
export function SourceDetails({
  record,
  onClaim,
  onStatement,
  sources,
  mainSourceId = sources?.[0]?.source.id ?? null,
  modern = false,
  factsOnly = false,
}: {
  record: SourceRecord;
  onClaim: (sourceId: string, claimId: string) => void;
  onStatement?: (sourceId: string, statementId: string) => void;
  sources?: SourceRecord[];
  mainSourceId?: string | null;
  modern?: boolean;
  factsOnly?: boolean;
}) {
  const { source, classification, analysis, mentions } = record;
  const extraction = analysis?.argument;
  const extractionFlagged =
    !!extraction &&
    (extraction.status === 'partial' ||
      (extraction.uncertainties?.length ?? 0) > 0);
  const relationships = analysis?.relationships ?? [];
  return (
    <article
      className="discussion-source source-review"
      id={`discussion-details-${source.id}`}
    >
      {/* Who said it, and what they said. */}
      <div className="source-card-head">
        <AuthorAvatar name={source.author} />
        <div className="source-card-who">
          <span className="source-card-label">{source.id}</span>
          <h3 className="source-card-author">{source.author}</h3>
        </div>
      </div>
      <p className="source-card-label">
        {source.id === mainSourceId ? 'Original main post' : 'Original comment'}
      </p>
      <blockquote className="discussion-original">{source.text}</blockquote>
      <div className="row status-badges review-meta">
        {source.reply_to && (
          <span className="fact-pill">
            Replies to{' '}
            {sources
              ? discussionSourceLabel(source.reply_to, sources, mainSourceId)
              : source.reply_to}
          </span>
        )}
        <span
          className={`fact-pill${record.status === 'completed' ? '' : ' is-warning'}`}
        >
          Source processing: {record.status}
          {record.error_code ? ` (${record.error_code})` : ''}
        </span>
      </div>

      <section className="review-section">
        <h4 className="review-section-title">How the comment was classified</h4>
        <ClassificationTags
          classification={classification}
          main={source.id === mainSourceId}
          topic={modern}
          hideStance={factsOnly}
        />
        <p className="review-note">
          {factsOnly
            ? 'Stance comparison is off.'
            : modern
              ? 'Position is relative to the selected comparison topic.'
              : 'Position is relative to the main post.'}{' '}
          Content labels can overlap; they are not factual verdicts. A language
          flag can also refer to quoted words.
        </p>
      </section>

      {/* The verdicts come first. */}
      {analysis && (
        <section className="review-section">
          <h4 className="review-section-title">Factual checks</h4>
          {extraction?.statements.length === 0 && (
            <p className="review-empty">
              No checkable statement was extracted by the verification engine.
            </p>
          )}
          <ul className="discussion-checks review-cards">
            {statementChecks(analysis, mentions).map(
              ({ statement, execution, fact, bound, status }) => {
                const verdict = bound && fact ? verdictDisplay(fact) : null;
                return (
                  <li className="review-card" key={statement.id}>
                    <div className="review-card-head">
                      <span className="source-id-tag">
                        {source.id} / {statement.id}
                      </span>
                      <span
                        className={`verdict ${verdict?.tone ?? 'insufficient'}`}
                      >
                        {bound
                          ? (verdict?.label ?? CHECK_LABELS[status])
                          : 'Not attached to an attributed proposition'}
                      </span>
                    </div>
                    <p className="review-card-text">{statement.text}</p>
                    {!fact && execution?.reason && (
                      <p className="small-label">{execution.reason}</p>
                    )}
                    {!fact && onStatement && (
                      <button
                        type="button"
                        className="text-button review-card-action"
                        onClick={() => onStatement(source.id, statement.id)}
                      >
                        Inspect unresolved check <ArrowRight size={14} />
                      </button>
                    )}
                    {!bound && (
                      <p className="small-label">
                        The verification engine selected this statement, but
                        exact speaker/mention binding was withheld. Its output
                        does not establish an attributed factual claim here.
                      </p>
                    )}
                    {fact && (
                      <button
                        type="button"
                        className="text-button review-card-action"
                        onClick={() => onClaim(source.id, fact.claim.claim_id)}
                      >
                        Inspect {source.id} / {statement.id} evidence
                        {!bound ? ' (unbound engine output)' : ''}
                        <ArrowRight size={14} />
                      </button>
                    )}
                  </li>
                );
              },
            )}
          </ul>
          {!extraction &&
            analysis.claim_results.map((fact) => (
              <button
                type="button"
                className="text-button review-card-action"
                key={fact.claim.claim_id}
                onClick={() => onClaim(source.id, fact.claim.claim_id)}
              >
                Inspect {source.id} / {fact.claim.claim_id} engine output
              </button>
            ))}
        </section>
      )}

      {/* Asserted links between this contribution's statements. */}
      {relationships.length > 0 && (
        <section className="review-section discussion-relationships">
          <h4 className="review-section-title">All source relationships</h4>
          {relationships.map((assessment) => {
            const attributed = assessment.required_statement_ids.every((id) =>
              mentions.some(
                (m) => m.binding_status === 'bound' && m.statement_id === id,
              ),
            );
            return (
              <article className="review-card" key={assessment.link_id}>
                <div className="review-card-head">
                  <span className="source-id-tag">
                    {source.id} / {assessment.link_id}
                  </span>
                  <span
                    className={`fact-pill${assessment.gate === 'passed' ? ' is-ok' : ' is-warning'}`}
                  >
                    {attributed
                      ? 'Factual prerequisite gate'
                      : 'Underlying engine gate'}
                    : {assessment.gate}
                  </span>
                </div>
                <p className="review-card-text">{assessment.reason}</p>
                <p className="review-note">
                  <strong>Relationship validity: not assessed.</strong>
                </p>
                {attributed ? (
                  <ERERelationshipEvidence
                    assessment={assessment}
                    claimResults={analysis?.claim_results}
                  />
                ) : (
                  <>
                    <p className="review-note">
                      Withheld from discussion: a required statement is not
                      bound to an attributed assertion.
                    </p>
                    <details className="live-disclosure input-option">
                      <summary>
                        Inspect underlying engine statistical context
                      </summary>
                      <p className="demo-note">
                        This envelope belongs to the underlying engine result.
                        It is not attached as evidence for this discussion
                        relationship.
                      </p>
                      <ERERelationshipEvidence
                        assessment={assessment}
                        claimResults={analysis?.claim_results}
                      />
                    </details>
                  </>
                )}
              </article>
            );
          })}
        </section>
      )}
      {!analysis && (
        <p className="review-empty">
          {contributionCheckSummary(record)}. No factual verdict is implied.
        </p>
      )}
      {record.preparation && !analysis && (
        <PreparationSummary
          preparation={record.preparation}
          analyzed={!!analysis}
        />
      )}

      {/* How the contribution was read: available, but not up front. */}
      <div className="input-options review-more">
        <details className="live-disclosure input-option">
          <summary>Classification and uncertainties</summary>
          <dl className="metadata live-metadata">
            <dt>Expressed stance</dt>
            <dd>
              {fieldUncertain(classification, 'stance')
                ? 'Uncertain / unavailable'
                : classification.stance}{' '}
              (not a factual verdict)
            </dd>
            <dt>Relevance</dt>
            <dd>
              {fieldUncertain(classification, 'relevance')
                ? 'Uncertain / unavailable'
                : classification.relevance}
            </dd>
            <dt>Content</dt>
            <dd>
              {classification.status === 'unavailable'
                ? 'Not available'
                : classification.content_types.map(readable).join(', ') ||
                  'Not classified'}
            </dd>
            <dt>Inflammatory language</dt>
            <dd>
              {classification.inflammatory_present === null ||
              fieldUncertain(classification, 'inflammatory') ||
              fieldUncertain(classification, 'inflammatory_present')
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
        </details>
        <details className="live-disclosure input-option">
          <summary>
            Attribution and original spans <span>{mentions.length}</span>
          </summary>
          {mentions.length === 0 ? (
            <p className="demo-note">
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
                      : ''}{' '}
                    · {m.endorsement} · Binding: {readable(m.binding_status)}
                  </p>
                  <p className="small-label">
                    Original span: {m.start}–{m.end} (Unicode code points)
                  </p>
                  {m.binding_status !== 'bound' && (
                    <p className="small-label">
                      This proposition has no attributed factual result. Its
                      wording and uncertainty are retained.
                    </p>
                  )}
                </li>
              ))}
            </ul>
          )}
        </details>
        {extraction && (
          <details
            className={`live-disclosure input-option${extractionFlagged ? ' is-flagged' : ''}`}
          >
            <summary>Verification extraction: {extraction.status}</summary>
            {(extraction.uncertainties ?? []).length > 0 ? (
              <ul>
                {extraction.uncertainties?.map((text, i) => (
                  <li key={i}>{text}</li>
                ))}
              </ul>
            ) : (
              <p className="demo-note">
                No extraction uncertainty was reported.
              </p>
            )}
          </details>
        )}
        {analysis && analysis.warnings.length > 0 && (
          <details className="live-disclosure input-option">
            <summary>Verification warnings</summary>
            <ul>
              {analysis.warnings.map((warning, i) => (
                <li key={i}>{warning}</li>
              ))}
            </ul>
          </details>
        )}
        <details className="live-disclosure input-option">
          <summary>Complete contribution record</summary>
          <pre className="receipt-record">
            {JSON.stringify(record, null, 2)}
          </pre>
        </details>
      </div>
    </article>
  );
}

function Narrative({
  item,
  onCitation,
  citationLabels,
}: {
  item: DiscussionNarrative;
  onCitation: (id: string) => void;
  citationLabels: ReadonlyMap<string, string>;
}) {
  return (
    <div className="discussion-narrative">
      <p>{item.text}</p>
      <div className="citation-row">
        {item.citation_ids.map((id) => (
          <button
            type="button"
            className="id-link"
            aria-label={`View ${citationLabels.get(id) ?? 'cited evidence'}`}
            key={id}
            onClick={() => onCitation(id)}
          >
            {citationLabels.get(id) ?? 'Cited evidence'}{' '}
            <ArrowRight size={12} />
          </button>
        ))}
      </div>
    </div>
  );
}
function Role({
  coverage,
  role,
  title,
  onCitation,
  citationLabels,
  sources,
  mainSourceId,
}: {
  coverage?: NonNullable<DiscussionJob['result']>['case_coverage'];
  role: DiscussionRole;
  title: string;
  onCitation: (id: string) => void;
  citationLabels: ReadonlyMap<string, string>;
  sources: readonly SourceRecord[];
  mainSourceId: string | null;
}) {
  if (coverage)
    return (
      <FindingCase
        role={role}
        title={title}
        coverage={coverage}
        sources={[...sources]}
        citationLabels={citationLabels}
        onCitation={onCitation}
      />
    );
  return (
    <section
      className={`panel discussion-role ${role.role === 'arbiter' ? 'arbiter' : `case-panel ${role.role === 'support' ? 'support' : 'refute'}`}`}
      aria-label={title}
    >
      <div className="source-card-head role-head">
        <span
          className={`source-avatar role-avatar is-${role.role}`}
          aria-hidden="true"
        >
          {role.role === 'support' ? (
            <ThumbsUp size={14} />
          ) : role.role === 'oppose' ? (
            <ThumbsDown size={14} />
          ) : (
            <Scale size={14} />
          )}
        </span>
        <div className="source-card-who">
          <h2 className="source-card-author role-title">{title}</h2>
        </div>
        <span
          className={`fact-pill${role.status === 'completed' ? '' : ' is-warning'}`}
        >
          {role.status === 'completed'
            ? role.model === 'deterministic-coverage'
              ? 'Computed coverage'
              : 'AI-generated interpretation'
            : readable(role.status)}
        </span>
      </div>
      {role.status !== 'completed' ? (
        <p>
          {role.status === 'pending'
            ? 'No report has been completed for this role.'
            : 'This report is unavailable. Completed factual evidence remains available in Claims & evidence.'}
        </p>
      ) : (
        <>
          {role.summary.map((item, i) => (
            <Narrative
              key={i}
              item={item}
              onCitation={onCitation}
              citationLabels={citationLabels}
            />
          ))}
          {role.report_version !== 'case-2' &&
            role.report_version !== 'case-3' && (
              <details className="live-disclosure input-option">
                <summary>Assessment of every contribution</summary>
                {role.contributions.map((c) => (
                  <article key={c.source_id}>
                    <h4>
                      {discussionSourceLabel(
                        c.source_id,
                        sources,
                        mainSourceId,
                      )}
                    </h4>
                    <Narrative
                      item={c.summary}
                      onCitation={onCitation}
                      citationLabels={citationLabels}
                    />
                    <Narrative
                      item={c.assessment}
                      onCitation={onCitation}
                      citationLabels={citationLabels}
                    />
                  </article>
                ))}
              </details>
            )}
          <h4>
            {role.report_version === 'case-2'
              ? 'Assessment and limits'
              : 'Conclusion and limits'}
          </h4>
          {role.conclusion.map((item, i) => (
            <Narrative
              key={i}
              item={item}
              onCitation={onCitation}
              citationLabels={citationLabels}
            />
          ))}
        </>
      )}
      {coverage && (
        <CaseCoverage
          coverage={coverage}
          side={role.role}
          sources={[...sources]}
          onCitation={onCitation}
        />
      )}
      <details className="live-disclosure input-option">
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
    statementId?: string;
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
  const mainSourceId = job.request.main_post?.id ?? null;
  const modern = job.schema_version === 'discussion-2.0';
  const citationLabels = new Map(
    result.citations.map((entry) => [
      entry.id,
      discussionCitationLabel(entry, result.sources, mainSourceId),
    ]),
  );
  const selectedResult = selectedSource?.analysis?.claim_results.find(
    (r) => r.claim.claim_id === selection?.claimId,
  );
  const selectedCheck =
    selectedSource &&
    statementChecks(selectedSource.analysis, selectedSource.mentions).find(
      (check) =>
        check.statement.id === selection?.statementId ||
        (selectedResult &&
          check.fact?.claim.claim_id === selectedResult.claim.claim_id),
    );
  const reviewing =
    !!selectedSource && !citation && !selectedResult && !selectedCheck;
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
  const main = result.sources.find((s) => s.source.id === mainSourceId);
  // The target is usually the main post itself; then it is marked on that card
  // instead of being repeated in a separate panel.
  const targetIsMain =
    !!main &&
    result.target.source_id === main.source.id &&
    result.target.text === main.source.text;
  const position = (id: string | null | undefined) => {
    const i = result.sources.findIndex((s) => s.source.id === id);
    return i < 0
      ? null
      : id === mainSourceId
        ? 'Main post'
        : `Comment ${i + (mainSourceId ? 0 : 1)}`;
  };
  const contribution = (s: (typeof result.sources)[number]) => {
    const isMain = s.source.id === mainSourceId;
    const checks = s.analysis?.claim_results ?? [];
    const relationships = s.analysis?.relationships?.length ?? 0;
    const uncertain =
      s.classification.uncertainties.length > 0 ||
      s.analysis?.argument?.status === 'partial' ||
      (s.analysis?.argument?.uncertainties?.length ?? 0) > 0;
    const repliesTo = position(s.source.reply_to);
    return (
      <article
        className={`claim-review discussion-contribution source-card${isMain ? ' is-main' : ''}`}
        key={s.source.id}
        id={`discussion-source-${s.source.id}`}
      >
        <div className="source-card-head">
          <AuthorAvatar name={s.source.author} main={isMain} />
          <div className="source-card-who">
            <span className="source-card-label">
              {position(s.source.id)}
              {repliesTo ? ` · replies to ${repliesTo}` : ''}
            </span>
            <span className="source-card-author">{s.source.author}</span>
          </div>
          {s.source.id === result.target.source_id && (
            <span className="fact-pill">Discussion target</span>
          )}
          {s.status !== 'completed' && (
            <StatusBadge
              tone="off"
              label={
                !s.analysis && s.preparation
                  ? s.preparation.status === 'failed'
                    ? 'Check unavailable'
                    : s.preparation.status === 'not_verifiable'
                      ? 'No numerical claim'
                      : s.preparation.questions?.length
                        ? 'Needs clarification'
                        : 'Ready for review'
                  : (SOURCE_STATUS[s.status] ?? readable(s.status))
              }
              detail="This contribution was not fully analyzed. Completed checks are shown; missing ones are not verdicts."
            />
          )}
        </div>
        <h3 className="discussion-original">{s.source.text}</h3>
        <ClassificationTags
          classification={s.classification}
          main={isMain}
          topic={modern}
          hideStance={!!result.facts_only}
        />
        {checks.length > 0 ? (
          <ul className="discussion-fact-summary">
            {checks.map((fact) => {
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
        ) : !s.preparation ? (
          <p className="contribution-empty">{contributionCheckSummary(s)}</p>
        ) : null}
        {s.preparation && (
          <PreparationSummary
            preparation={s.preparation}
            analyzed={!!s.analysis}
          />
        )}
        <div className="source-card-foot contribution-foot">
          {relationships > 0 && (
            <span className="fact-pill">
              {relationships}{' '}
              {relationships === 1 ? 'relationship' : 'relationships'}
            </span>
          )}
          {uncertain && (
            <StatusBadge
              tone="off"
              label="Review extraction uncertainty"
              detail="Part of this contribution's extraction is uncertain. Review it before relying on its checks."
            />
          )}
          <span className="source-id-tag">
            {s.source.id} / {s.source.author}
          </span>
          <button
            type="button"
            className="text-button contribution-review"
            onClick={() => setSelection({ sourceId: s.source.id })}
            aria-label={`Review contribution ${s.source.id}`}
          >
            Original comment &amp; details <ArrowRight size={14} />
          </button>
        </div>
      </article>
    );
  };
  return (
    <div className="discussion-results">
      {view === 'evidence' && (
        <EvidenceCoverage
          sources={result.sources}
          hasMainPost={!!mainSourceId}
        />
      )}
      {view === 'perspectives' && result.case_coverage ? (
        <details className="source-card finding-original">
          <summary>
            {job.suggested_focus?.text === result.target.text
              ? 'Inferred comparison topic'
              : 'Original comparison focus'}
          </summary>
          {result.target.author && (
            <p className="small-label">{result.target.author}</p>
          )}
          <blockquote>{result.target.text}</blockquote>
          {!result.target.source_id && (
            <p className="small-label">
              This topic is not a statement attributed to a participant.
            </p>
          )}
        </details>
      ) : (
        (view === 'perspectives' || !targetIsMain) && (
          <section className="panel argument-parent discussion-target source-card is-main">
            <div className="source-card-head">
              {result.target.author && (
                <AuthorAvatar name={result.target.author} main />
              )}
              <div className="source-card-who">
                <h2 className="source-card-label">
                  {result.schema_version === 'discussion-1.0'
                    ? 'Original main target'
                    : result.facts_only
                      ? 'Facts-only review'
                      : result.target.source_id
                        ? 'Selected comparison focus'
                        : job.suggested_focus?.text === result.target.text
                          ? 'Inferred comparison topic'
                          : 'Your comparison topic'}
                </h2>
                <span className="source-card-author">
                  {result.target.author}
                </span>
              </div>
            </div>
            <blockquote className="discussion-original">
              {result.target.text}
            </blockquote>
          </section>
        )
      )}
      {view === 'evidence' && (
        <section aria-label="All contributions">
          <div className="section-heading contribution-heading">
            <h2>Every contribution</h2>
            <div className="row status-badges">
              <StatusBadge
                label="How to read this"
                detail="Source positions are not factual verdicts. Positions, factual checks and reasoning are kept separate, and a normative preference is not a true/false numerical claim."
              />
            </div>
          </div>
          <p className="classification-note">
            {result.facts_only
              ? "Tags describe each comment's content. Stance comparison is off."
              : "Tags describe each comment's position and content."}{' '}
            Factual verdicts are shown separately.
          </p>
          <div className="contribution-list">
            {!mainSourceId
              ? result.sources.map(contribution)
              : result.sources.slice(0, 1).map(contribution)}
            {mainSourceId && result.sources.length > 1 && (
              <div className="contribution-thread">
                {result.sources.slice(1).map((s) => contribution(s))}
              </div>
            )}
          </div>
        </section>
      )}
      {view === 'perspectives' && (
        <>
          <Role
            coverage={result.case_coverage}
            role={result.roles.arbiter}
            title="Arbiter assessment"
            onCitation={cite}
            citationLabels={citationLabels}
            sources={result.sources}
            mainSourceId={mainSourceId}
          />
          <section aria-label="Cases from the same evidence">
            <div className="cases-grid discussion-cases">
              <Role
                coverage={result.case_coverage}
                role={result.roles.support}
                title="Supporting case"
                onCitation={cite}
                citationLabels={citationLabels}
                sources={result.sources}
                mainSourceId={mainSourceId}
              />
              <Role
                coverage={result.case_coverage}
                role={result.roles.oppose}
                title="Opposing case"
                onCitation={cite}
                citationLabels={citationLabels}
                sources={result.sources}
                mainSourceId={mainSourceId}
              />
            </div>
          </section>
        </>
      )}
      <div className="input-options discussion-more">
        {view === 'evidence' && (
          <details className="live-disclosure input-option discussion-overview">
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
        )}
        {result.warnings.length > 0 && (
          <details className="live-disclosure input-option">
            <summary>Evidence and report limitations</summary>
            <ul>
              {result.warnings.map((w, i) => (
                <li key={i}>{w}</li>
              ))}
            </ul>
          </details>
        )}
        <details className="live-disclosure input-option">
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
      </div>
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
              {(citation && citationLabels.get(citation.id)) ??
                (reviewing
                  ? discussionSourceLabel(
                      selectedSource!.source.id,
                      result.sources,
                      mainSourceId,
                    )
                  : `Evidence for ${selection?.sourceId ?? ''}`)}
            </SheetTitle>
            <SheetDescription>
              {citation?.kind === 'source'
                ? 'Source assertion: this establishes what the participant said, not whether it is true.'
                : reviewing
                  ? 'Every check keeps its own result; an unresolved check stays unresolved.'
                  : 'Source-scoped evidence and provenance. An unresolved check remains unresolved.'}
            </SheetDescription>
          </SheetHeader>
          <div className="sheet-evidence">
            {selectedSource && (citation || selectedResult) && (
              <>
                <p className="small-label">
                  {discussionSourceLabel(
                    selectedSource.source.id,
                    result.sources,
                    mainSourceId,
                  )}
                </p>
                <blockquote>{selectedSource.source.text}</blockquote>
              </>
            )}
            {reviewing && selectedSource && (
              <SourceDetails
                record={selectedSource}
                modern={modern}
                factsOnly={!!result.facts_only}
                sources={result.sources}
                mainSourceId={mainSourceId}
                onClaim={(sourceId, claimId) =>
                  setSelection({ sourceId, claimId })
                }
                onStatement={(sourceId, statementId) =>
                  setSelection({ sourceId, statementId })
                }
              />
            )}
            {selectedCheck && !selectedResult && selectedSource && (
              <section className="unresolved-check">
                <button
                  type="button"
                  className="text-button"
                  onClick={() =>
                    setSelection({ sourceId: selectedSource.source.id })
                  }
                >
                  <ArrowLeft size={14} /> Original comment &amp; details
                </button>
                <h3>{selectedCheck.statement.text}</h3>
                <p className="verdict insufficient">
                  {CHECK_LABELS[selectedCheck.status]}
                </p>
                <p>
                  {selectedCheck.execution?.reason ??
                    'No completed factual result is available.'}
                </p>
                <details className="live-disclosure">
                  <summary>Execution details</summary>
                  <pre className="receipt-record">
                    {JSON.stringify(selectedCheck.execution ?? null, null, 2)}
                  </pre>
                </details>
              </section>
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
                  <ArrowLeft size={14} /> Original comment &amp; details
                </button>
                {selectedCheck && !selectedCheck.bound && (
                  <p className="review-note">
                    Unbound engine output: this result is not attached to an
                    attributed assertion in this discussion.
                  </p>
                )}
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
                    <h3>{citationLabels.get(citation.id)}</h3>
                    <p>{r.reason}</p>
                    <p>
                      Factual gate: {r.gate}. Relationship validity remains
                      unassessed.
                    </p>
                    <ERERelationshipEvidence
                      assessment={r}
                      claimResults={selectedSource?.analysis?.claim_results}
                    />
                  </div>
                ))}
            {citation && (
              <details className="live-disclosure input-option">
                <summary>Citation details</summary>
                <dl className="metadata live-metadata">
                  <dt>Citation ID</dt>
                  <dd>{citation.id}</dd>
                  <dt>Source ID</dt>
                  <dd>{citation.source_id}</dd>
                  <dt>Registry label</dt>
                  <dd>{citation.label}</dd>
                  {citation.statement_id && (
                    <>
                      <dt>Statement ID</dt>
                      <dd>{citation.statement_id}</dd>
                    </>
                  )}
                  {citation.relationship_id && (
                    <>
                      <dt>Relationship ID</dt>
                      <dd>{citation.relationship_id}</dd>
                    </>
                  )}
                  {citation.analysis_id && (
                    <>
                      <dt>Analysis ID</dt>
                      <dd>{citation.analysis_id}</dd>
                    </>
                  )}
                </dl>
              </details>
            )}
          </div>
        </SheetContent>
      </Sheet>
    </div>
  );
}
