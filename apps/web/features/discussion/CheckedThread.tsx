'use client';
import { useState, type ReactNode } from 'react';
import { ArrowRight, ChartNoAxesCombined } from 'lucide-react';
import type { SourceRecord } from '@/api/discussion-contracts';
import PreparationSummary from '@/features/evidence/PreparationSummary';
import {
  CHECK_LABELS,
  contributionGaps,
  sourceStatementChecks,
  type CheckStatus,
  type evidenceCoverage,
} from '@/features/evidence/coverage';
import AuthorAvatar, { authorTone } from '@/features/input/AuthorAvatar';
import { fieldUncertain } from './classification-tags';

const SOURCE_STATUS: Record<string, string> = {
  pending: 'Not analyzed yet',
  partial: 'Partly analyzed',
  error: 'Analysis error',
};
const SYMBOL: Partial<Record<CheckStatus, string>> = {
  supported: '✓',
  refuted: '×',
};
/**
 * Statuses a reader acts on get a chip. Statements that were not fact-checked
 * (unattributed, outside numerical verification, not run) stay in Details.
 */
const SHOWN = new Set<CheckStatus>([
  'supported',
  'refuted',
  'insufficient',
  'clarification',
  'unavailable',
]);
/** Only a clear position is worth a word; neutral or unclear says nothing. */
const STANCE: Partial<Record<string, string>> = {
  supports: 'Agrees',
  refutes: 'Disagrees',
  mixed: 'Mixed view',
};

type Row = {
  ref: number;
  status: CheckStatus;
  text: string;
  statementId: string;
  claimId?: string;
  marked: boolean;
};

/** The message with each checked statement marked where it was said. */
function markedText(
  text: string,
  marks: { start: number; end: number; row: Row }[],
  active: number | null,
) {
  // Spans count Unicode code points, as the service does.
  const chars = Array.from(text);
  const parts: ReactNode[] = [];
  let at = 0;
  for (const { start, end, row } of [...marks].sort(
    (a, b) => a.start - b.start,
  )) {
    if (start < at || end <= start || end > chars.length) continue;
    if (start > at) parts.push(chars.slice(at, start).join(''));
    parts.push(
      <mark
        key={`${start}:${row.ref}`}
        className="thread-mark"
        data-status={row.status}
        data-ref={row.ref}
        data-active={active === row.ref || undefined}
      >
        {chars.slice(start, end).join('')}
      </mark>,
    );
    at = end;
  }
  if (at < chars.length) parts.push(chars.slice(at).join(''));
  return parts;
}

function ThreadLine({
  record: s,
  isMain,
  position,
  factsOnly,
  onReview,
  onClaim,
  onStatement,
}: {
  record: SourceRecord;
  isMain: boolean;
  position: string | null;
  factsOnly: boolean;
  onReview: (sourceId: string) => void;
  onClaim: (sourceId: string, claimId: string) => void;
  onStatement: (sourceId: string, statementId: string) => void;
}) {
  const [active, setActive] = useState<number | null>(null);
  const id = s.source.id;
  const gaps = contributionGaps(s);
  const preparing = s.status !== 'completed' && !s.analysis && s.preparation;
  // Flag only what the analysis left undone, never low classifier confidence.
  const unfinished = preparing
    ? null
    : gaps.incomplete
      ? (SOURCE_STATUS[s.status] ?? s.status.replaceAll('_', ' '))
      : gaps.unavailable
        ? CHECK_LABELS.unavailable
        : null;
  const checks = s.analysis ? sourceStatementChecks(s) : [];
  const statementIds = new Set(
    s.mentions.flatMap((m) =>
      m.binding_status === 'bound' && m.statement_id ? [m.statement_id] : [],
    ),
  );
  // Prepared-only sources keep their preparation summary instead of chips.
  const rows: Row[] = checks
    .filter((check) => SHOWN.has(check.status))
    .map((check, index) => ({
      ref: index + 1,
      status: check.status,
      text: check.fact?.claim.claim_text ?? check.statement.text,
      statementId: check.statement.id,
      claimId: check.fact?.claim.claim_id,
      marked: statementIds.has(check.statement.id),
    }));
  const byStatement = new Map(rows.map((row) => [row.statementId, row]));
  const marks = s.mentions.flatMap((m) => {
    const row = m.statement_id ? byStatement.get(m.statement_id) : undefined;
    return row && m.binding_status === 'bound'
      ? [{ start: m.start, end: m.end, row }]
      : [];
  });
  // A link is worth a chip only when there is statistical context to read.
  const context = (s.analysis?.relationships ?? []).filter(
    (link) =>
      link.ere_status === 'completed' &&
      link.required_statement_ids.every((sid) => byStatement.has(sid)),
  );
  const stance =
    !isMain &&
    !factsOnly &&
    s.classification.status !== 'unavailable' &&
    !fieldUncertain(s.classification, 'stance')
      ? STANCE[s.classification.stance]
      : undefined;
  return (
    <li
      className={`thread-line discussion-contribution${isMain ? ' is-main' : ''}`}
      id={`discussion-source-${id}`}
    >
      <span className="compose-avatar">
        <AuthorAvatar name={s.source.author} main={isMain} />
      </span>
      <div className="thread-body">
        <div className="compose-bubble thread-bubble">
          <span className={`chat-name tone-${authorTone(s.source.author)}`}>
            <span>{s.source.author}</span>:
          </span>{' '}
          <span className="discussion-original">
            {markedText(s.source.text, marks, active)}
          </span>
        </div>
        <div className="thread-meta">
          {rows.length > 0 ? (
            <ul className="thread-checks" aria-label={`Checks in ${position}`}>
              {rows.map((row) => (
                <li key={row.statementId}>
                  <button
                    type="button"
                    className="thread-check"
                    data-status={row.status}
                    title={row.text}
                    onMouseEnter={() => setActive(row.ref)}
                    onMouseLeave={() => setActive(null)}
                    onFocus={() => setActive(row.ref)}
                    onBlur={() => setActive(null)}
                    onClick={() =>
                      row.claimId
                        ? onClaim(id, row.claimId)
                        : onStatement(id, row.statementId)
                    }
                    aria-label={
                      row.claimId
                        ? `Inspect ${id} / ${row.claimId} evidence`
                        : `Inspect ${id} / ${row.statementId} check`
                    }
                  >
                    {row.marked ? (
                      <span className="thread-ref" aria-hidden="true">
                        {row.ref}
                      </span>
                    ) : null}
                    {/* The numbered dot already ties the chip to its mark. */}
                    {!row.marked && SYMBOL[row.status] && (
                      <span aria-hidden="true">{SYMBOL[row.status]}</span>
                    )}
                    {CHECK_LABELS[row.status]}
                    {/* Without a mark in the message, the chip names the claim. */}
                    {!row.marked && (
                      <span className="thread-check-claim">{row.text}</span>
                    )}
                  </button>
                </li>
              ))}
              {context.map((link) => (
                <li key={link.link_id}>
                  <button
                    type="button"
                    className="thread-check thread-context"
                    onClick={() => onReview(id)}
                  >
                    <ChartNoAxesCombined size={13} aria-hidden="true" />
                    Statistical context
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            !s.preparation && (
              <span className="thread-note">
                {s.error_code || s.status === 'error'
                  ? 'Analysis unavailable'
                  : checks.length
                    ? 'Not fact-checked'
                    : 'No factual claim'}
              </span>
            )
          )}
          {stance && (
            <span
              className="thread-stance"
              data-stance={s.classification.stance}
            >
              {stance}
            </span>
          )}
          {unfinished && <span className="thread-flag">{unfinished}</span>}
          <button
            type="button"
            className="text-button thread-details"
            data-flag={gaps.extractionReview || undefined}
            title={
              gaps.extractionReview
                ? 'Part of the extraction is uncertain. Review it before relying on these checks.'
                : undefined
            }
            onClick={() => onReview(id)}
            aria-label={`Review contribution ${id}`}
          >
            Details <ArrowRight size={13} />
          </button>
        </div>
        {s.preparation && (
          <PreparationSummary
            preparation={s.preparation}
            analyzed={!!s.analysis}
          />
        )}
      </div>
    </li>
  );
}

/**
 * The discussion as the reader pasted it, checked in place: the same chat
 * frame as the input, each checked statement marked where it was said and
 * its verdict right under the message. Everything else is in Details.
 */
export default function CheckedThread({
  sources,
  total,
  live,
  coverage,
  mainSourceId,
  position,
  factsOnly,
  onReview,
  onClaim,
  onStatement,
}: {
  /** The sources to draw (all of them, or those processed so far). */
  sources: SourceRecord[];
  /** How many sources the discussion has. */
  total: number;
  live: boolean;
  coverage: ReturnType<typeof evidenceCoverage>;
  mainSourceId: string | null;
  position: (id: string | null | undefined) => string | null;
  factsOnly: boolean;
  onReview: (sourceId: string) => void;
  onClaim: (sourceId: string, claimId: string) => void;
  onStatement: (sourceId: string, statementId: string) => void;
}) {
  const outcomes = (['supported', 'refuted', 'insufficient'] as const).filter(
    (key) => coverage.counts[key] > 0,
  );
  return (
    <section
      className="compose-box checked-thread"
      aria-label="All contributions"
    >
      <div className="compose-bar">
        {live ? (
          <h2 className="compose-label">
            Results so far · {sources.length} of {total}
          </h2>
        ) : (
          <section
            className="checked-thread-summary"
            aria-label="Evidence coverage"
          >
            <h2 className="compose-label">Checked discussion</h2>
            <p className="thread-summary">
              {coverage.total ? (
                <>
                  {coverage.numerical} of {coverage.total} statements checked
                  {outcomes.map((key) => (
                    <span key={key} data-status={key}>
                      {coverage.counts[key]} {CHECK_LABELS[key].toLowerCase()}
                    </span>
                  ))}
                </>
              ) : sources.some((s) => s.error_code || s.status === 'error') ? (
                'Analysis incomplete; no factual results available'
              ) : (
                'No factual claims found'
              )}
            </p>
          </section>
        )}
      </div>
      <ol className="compose-canvas thread-lines">
        {sources.map((s) => (
          <ThreadLine
            key={s.source.id}
            record={s}
            isMain={s.source.id === mainSourceId}
            position={position(s.source.id)}
            factsOnly={factsOnly}
            onReview={onReview}
            onClaim={onClaim}
            onStatement={onStatement}
          />
        ))}
      </ol>
    </section>
  );
}
