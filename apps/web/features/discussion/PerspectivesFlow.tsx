'use client';
import { useState, type CSSProperties, type ReactNode } from 'react';
import { ArrowUpRight, FileText, Info } from 'lucide-react';
import { verdictDisplay } from '@/api/contracts';
import type {
  DiscussionJob,
  DiscussionNarrative,
  DiscussionRole,
} from '@/api/discussion-contracts';
import { CHECK_LABELS, statementChecks } from '@/features/evidence/coverage';
import { evidenceSummary } from '@/features/evidence/evidence-summary';
import AuthorAvatar from '@/features/input/AuthorAvatar';
import ChatTranscript from '@/features/input/ChatTranscript';
import { useRotatingCaption } from '@/features/workspace/checkpoint/useRotatingCaption';
import { discussionSourceLabel } from './citation-labels';
import { ReportAvatar } from './DiscussionCheckpoint';
import {
  PERSPECTIVE_CAPTIONS,
  type PerspectivesProgress,
  type ReportId,
  type ReportState,
} from './screening';

type Result = NonNullable<DiscussionJob['result']>;
const CASES = ['support', 'oppose'] as const;

/**
 * Perspectives as a flow: the original conversation, which branches into the
 * supporting and the opposing case, which converge into the arbiter's
 * assessment. Each card shows the report's own headline (or the first
 * sentence of its conclusion), a short lead and what its conclusion cites;
 * the full report opens in the evidence drawer. Nothing here is written by
 * the browser: every line comes from the reports or the checks they cite.
 *
 * While the reports are written the same layout is already in place. The
 * checked claims travel down the fork into the case being written (both
 * cases receive the same evidence), each finished case is handed down to the
 * arbiter's balance, and every card fills in once its report exists. Motion
 * follows the stage statuses the server reports; it never shows a finding.
 */
export default function PerspectivesFlow({
  result,
  mainSourceId,
  targetIsMain,
  progress,
  coverage,
  onCitation,
  onOpenReport,
  onShowEvidence,
}: {
  result: Result;
  mainSourceId: string | null;
  targetIsMain: boolean;
  /** While the reports are written: where each one stands. Null when finished. */
  progress: PerspectivesProgress | null;
  coverage: { numerical: number; total: number };
  onCitation: (id: string) => void;
  onOpenReport: (id: ReportId) => void;
  onShowEvidence?: () => void;
}) {
  // Reports that fill in while this flow is on screen reveal themselves; a
  // flow opened after the job finished simply shows them.
  const [animated] = useState(!!progress);
  const stateOf = (id: ReportId) =>
    progress?.entries.find((e) => e.id === id)?.state ?? null;
  const pending = (id: ReportId) => {
    const state = stateOf(id);
    return state === 'waiting' || state === 'writing';
  };
  const evidence = progress ? evidenceBags(result) : null;
  const tossed = Math.min(evidence?.bags.length ?? 0, PILE.length);
  const writingCase = CASES.find((id) => stateOf(id) === 'writing');
  // Finished cases wait on the arbiter's balance until it has weighed them.
  const handed = CASES.filter((id) => stateOf(id) === 'ready');
  const written = (['support', 'oppose', 'arbiter'] as const)
    .map((id) => result.roles[id])
    .filter(
      (role) =>
        role.status === 'completed' && role.model !== 'deterministic-coverage',
    );
  const generated = written.length > 0;
  // Structural acceptance is not a semantic review; say when none was done.
  const unreviewed = written.some(
    (role) => role.semantic_status === 'not_evaluated',
  );
  const card = (id: ReportId) => (
    <ReportCard
      key={id}
      id={id}
      role={result.roles[id]}
      state={stateOf(id)}
      pendingBody={
        !pending(id) ? null : id === 'arbiter' ? (
          <Balance handed={handed} weighing={stateOf(id) === 'writing'} />
        ) : (
          <Hold
            bags={stateOf(id) === 'writing' ? evidence!.bags : []}
            total={evidence!.bags.length}
          />
        )
      }
      note={pendingNote(id, stateOf(id), evidence, result.sources.length)}
      result={result}
      mainSourceId={mainSourceId}
      onCitation={onCitation}
      onOpen={() => onOpenReport(id)}
    />
  );
  return (
    <div
      className={`pv-flow${progress ? ' is-live' : ''}${animated ? ' is-animated' : ''}`}
    >
      {progress && (
        <div className="dcp-status-row pv-status">
          <output className="checkpoint-status">
            <span className="checkpoint-status-dot" aria-hidden="true" />
            {progress.status}
          </output>
          <span className="dcp-count">
            {progress.done} of {progress.total} reports done
          </span>
          <progress
            className="sr-only"
            aria-label="Reports done"
            value={progress.done}
            max={progress.total}
          />
        </div>
      )}
      <ChatTranscript
        sources={result.sources.map((s) => s.source)}
        action={
          onShowEvidence && (
            <button
              type="button"
              className="text-button"
              onClick={onShowEvidence}
            >
              Claims &amp; evidence <ArrowUpRight size={14} />
            </button>
          )
        }
      />
      {!targetIsMain && (
        <p className="pv-target">
          <span className="compose-label">Compared against</span>{' '}
          {result.target.text}
        </p>
      )}
      <div className="pv-fork" aria-hidden="true">
        <span className="pv-arrow is-left" />
        <span className="pv-arrow is-right" />
        {/* One claim per trip, timed to land as each tag is tossed in. */}
        {writingCase && tossed > 0 && (
          <span
            key={writingCase}
            className={`pv-packet is-${writingCase}`}
            style={{ '--n': tossed } as CSSProperties}
          />
        )}
      </div>
      <div className="pv-cases">
        {card('support')}
        {card('oppose')}
      </div>
      <div className="pv-merge" aria-hidden="true">
        <span className="pv-arrow is-center" />
        {pending('arbiter') &&
          handed.map((id) => (
            <span key={id} className={`pv-packet is-${id}`} />
          ))}
      </div>
      {card('arbiter')}
      {progress ? (
        <LiveCaption />
      ) : (
        <div className="pv-foot">
          <p>
            <Info size={14} aria-hidden="true" />
            {coverage.numerical} of {coverage.total}{' '}
            {coverage.total === 1 ? 'statement' : 'statements'} numerically
            checked.
            {onShowEvidence && (
              <button
                type="button"
                className="text-button"
                onClick={onShowEvidence}
              >
                See the checks <ArrowUpRight size={13} />
              </button>
            )}
          </p>
          {generated && (
            <p>
              The cases and the assessment are AI-generated interpretations of
              the checked evidence.
              {unreviewed && ' Semantic review: not evaluated.'}
            </p>
          )}
        </div>
      )}
    </div>
  );
}

const TITLES: Record<ReportId, string> = {
  support: 'Supporting case',
  oppose: 'Opposing case',
  arbiter: 'Arbiter assessment',
};
const KICKERS: Record<ReportId, string> = {
  support: 'Supporting case',
  oppose: 'Opposing case',
  arbiter: 'Arbiter’s assessment',
};

/** A sentence ends at . ! or ? followed by a capitalised word (not "0.4" or "U.S. data"). */
function splitFirstSentence(text: string): [string, string] {
  const match = text.match(/^[\s\S]*?[.!?](?=\s+["“(]?[A-Z]|\s*$)/);
  const first = match ? match[0] : text;
  return [first.trim(), text.slice(first.length).trim()];
}

/** The report's own headline, or the first sentence of its conclusion, and a lead. */
function gist(role: DiscussionRole) {
  const conclusion = role.conclusion.map((n) => n.text);
  if (role.headline)
    return { headline: role.headline.text, lead: conclusion.join(' ') };
  const [first = role.summary[0]?.text ?? '', ...rest] = conclusion;
  const [headline, remainder] = splitFirstSentence(first);
  return { headline, lead: [remainder, ...rest].filter(Boolean).join(' ') };
}

/**
 * One report's card. While its report is waiting or being written the same
 * card holds the scene for it (the evidence hold or the arbiter's balance)
 * and a plain note; once the report exists the card fills in with it.
 */
function ReportCard({
  id,
  role,
  state,
  pendingBody,
  note,
  result,
  mainSourceId,
  onCitation,
  onOpen,
}: {
  id: ReportId;
  role: DiscussionRole;
  /** While the reports are written: this one's state. Null when finished. */
  state: ReportState | null;
  pendingBody: ReactNode;
  note: string;
  result: Result;
  mainSourceId: string | null;
  onCitation: (id: string) => void;
  onOpen: () => void;
}) {
  const pending = state === 'waiting' || state === 'writing';
  const done = !pending && role.status === 'completed';
  const { headline, lead } = gist(role);
  const arbiter = id === 'arbiter';
  return (
    <section
      className={`pv-card discussion-role is-${id}${pending ? ` is-${state}` : ''}`}
      id={`discussion-role-${id}`}
      aria-label={TITLES[id]}
      aria-busy={pending || undefined}
    >
      <header className="pv-kicker">
        <ReportAvatar id={id} />
        <span className="compose-label">{KICKERS[id]}</span>
        {pending && (
          <span className={`pv-state is-${state}`}>
            {state === 'waiting' ? 'Waiting' : arbiter ? 'Weighing' : 'Writing'}
          </span>
        )}
      </header>
      {pending ? (
        <>
          {pendingBody}
          <p className="pv-pending-note">{note}</p>
        </>
      ) : done ? (
        <>
          {/* Report headlines can be whole sentences; long ones sit a step smaller. */}
          <h3
            className={`pv-headline${headline.length > 110 ? ' is-long' : ''}`}
          >
            {headline}
          </h3>
          {lead && <p className="pv-lead">{lead}</p>}
          {!arbiter && (
            <Cited
              narratives={[
                ...(role.headline ? [role.headline] : []),
                ...role.conclusion,
              ]}
              result={result}
              mainSourceId={mainSourceId}
              onCitation={onCitation}
            />
          )}
        </>
      ) : (
        <p className="pv-lead">
          {role.status === 'pending'
            ? 'No report has been completed for this role.'
            : role.status === 'rejected'
              ? 'This report was not accepted. Completed factual evidence remains available in Claims & evidence.'
              : role.error_code === 'synthesis_disabled'
                ? 'This report is unavailable: case generation is turned off. Completed factual evidence remains available in Claims & evidence.'
                : 'This report is unavailable. Completed factual evidence remains available in Claims & evidence.'}
        </p>
      )}
      {done && (
        <div className="pv-card-foot">
          {arbiter && (
            <span>
              Factual checks do not assess whether the reasoning holds.
            </span>
          )}
          <button
            type="button"
            className="text-button"
            onClick={onOpen}
            aria-label={`Read the full ${TITLES[id].toLowerCase()}`}
          >
            {!arbiter && <FileText size={14} aria-hidden="true" />}
            {arbiter ? 'Full assessment' : 'Read case & evidence'}{' '}
            <ArrowUpRight size={13} />
          </button>
        </div>
      )}
    </section>
  );
}

/**
 * Up to three things the conclusion cites, in its order: a check with its
 * verdict and values, or a quoted comment. The main post is already shown
 * above, and relationships open with the full report.
 */
function Cited({
  narratives,
  result,
  mainSourceId,
  onCitation,
}: {
  narratives: DiscussionNarrative[];
  result: Result;
  mainSourceId: string | null;
  onCitation: (id: string) => void;
}) {
  const ids = [...new Set(narratives.flatMap((n) => n.citation_ids))];
  const items = ids
    .map((citationId) => {
      const citation = result.citations.find((c) => c.id === citationId);
      const record = result.sources.find(
        (s) => s.source.id === citation?.source_id,
      );
      if (!citation || !record) return null;
      if (citation.kind === 'source')
        return citation.source_id === mainSourceId
          ? null
          : { kind: 'quote' as const, citationId, record };
      if (citation.kind !== 'claim') return null;
      const check = statementChecks(record.analysis, record.mentions).find(
        (c) => c.statement.id === citation.statement_id,
      );
      return check ? { kind: 'check' as const, citationId, check } : null;
    })
    .filter((item) => item !== null)
    .slice(0, 3);
  if (!items.length) return null;
  return (
    <ul className="pv-cited" aria-label="What the conclusion cites">
      {items.map((item) => {
        if (item.kind === 'quote')
          return (
            <li key={item.citationId}>
              <button
                type="button"
                className="pv-cite is-quote"
                onClick={() => onCitation(item.citationId)}
              >
                <AuthorAvatar name={item.record.source.author} />
                <span className="pv-quote">
                  <q>{item.record.source.text}</q>
                  <small>
                    {discussionSourceLabel(
                      item.record.source.id,
                      result.sources,
                      mainSourceId,
                    )}
                  </small>
                </span>
              </button>
            </li>
          );
        const { check } = item;
        const fact = check.bound ? check.fact : undefined;
        const verdict = fact
          ? verdictDisplay(fact)
          : {
              tone: 'insufficient',
              symbol: '○',
              label: CHECK_LABELS[check.status],
            };
        const summary = fact ? evidenceSummary(fact) : null;
        const values = summary
          ? (summary.change ??
            `${summary.points.map((p) => p.value).join(' → ')}${summary.units ? ` ${summary.units}` : ''}`)
          : verdict.label;
        return (
          <li key={item.citationId}>
            <button
              type="button"
              className="pv-cite"
              onClick={() => onCitation(item.citationId)}
            >
              <span
                className={`pv-mark is-${verdict.tone}`}
                aria-label={verdict.label}
              >
                {verdict.symbol}
              </span>
              <span className="pv-cite-name" title={check.statement.text}>
                {summary?.title ?? check.statement.text}
              </span>
              <span className="pv-cite-value">{values}</span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

/*
 * While the reports are written. The checked claims are the luggage: tags
 * (small boarding passes, like the claim card) tossed into the hold of the
 * case being written. Both cases receive the same evidence, so each one is
 * filled when its own writing starts. Purely decorative: the card's state,
 * its note and the status line above carry the same facts.
 */

/** Where each tag lands in the pile: sideways offset and tilt. */
const PILE = [
  { dx: -60, r: -4 },
  { dx: 56, r: 3 },
  { dx: -14, r: -1.5 },
  { dx: 34, r: 4.5 },
  { dx: -42, r: -2.5 },
] as const;

type Bag = {
  id: string;
  name: string;
  tone?: string;
  symbol?: string;
  /** Contributions stand in for checks when none was checked. */
  author?: string;
};
type Evidence = { bags: Bag[]; checks: number };

/** Each checked claim with its verdict, in discussion order. */
function evidenceBags(result: Result): Evidence {
  const checks = result.sources.flatMap((record) =>
    statementChecks(record.analysis, record.mentions)
      .filter(
        (check) =>
          check.bound &&
          !!check.fact &&
          ['supported', 'refuted', 'insufficient'].includes(check.status),
      )
      .map((check): Bag => {
        const fact = check.fact!;
        const verdict = verdictDisplay(fact);
        return {
          id: `${record.source.id}:${check.statement.id}`,
          name:
            evidenceSummary(fact)?.title ??
            fact.claim.metric ??
            check.statement.text,
          tone: verdict.tone,
          symbol: verdict.symbol,
        };
      }),
  );
  return checks.length
    ? { bags: checks, checks: checks.length }
    : {
        bags: result.sources.map((record) => ({
          id: record.source.id,
          name: record.source.author,
          author: record.source.author,
        })),
        checks: 0,
      };
}

function pendingNote(
  id: ReportId,
  state: ReportState | null,
  evidence: Evidence | null,
  contributions: number,
) {
  const from = `${contributions} ${contributions === 1 ? 'contribution' : 'contributions'}`;
  if (id === 'arbiter')
    return state === 'writing'
      ? 'Weighing both cases against the checked evidence.'
      : 'Weighs both cases once they are written.';
  if (state !== 'writing')
    return id === 'support'
      ? 'Starts with the checked evidence.'
      : 'Next, from the same evidence.';
  const checks = evidence?.checks ?? 0;
  return checks
    ? `Reading ${checks} ${checks === 1 ? 'check' : 'checks'} from ${from}.`
    : `Reading ${from}; none has a numerical check.`;
}

/** The case's hold: empty while it waits, filled with tags while it is written. */
function Hold({ bags, total }: { bags: readonly Bag[]; total: number }) {
  const shown = bags.slice(0, PILE.length);
  const extra = shown.length ? total - shown.length : 0;
  return (
    <div
      className={`pv-hold${shown.length ? '' : ' is-empty'}`}
      aria-hidden="true"
      style={{ '--n': shown.length } as CSSProperties}
    >
      {shown.map((bag, i) => (
        <span
          key={bag.id}
          className="pv-bag"
          style={
            {
              '--i': i,
              '--dx': `${PILE[i].dx}px`,
              '--r': `${PILE[i].r}deg`,
            } as CSSProperties
          }
        >
          <span className="pv-bag-arc">
            <span className="pv-pass">
              {bag.author ? (
                <AuthorAvatar name={bag.author} />
              ) : (
                <span className={`pv-pass-mark is-${bag.tone}`}>
                  {bag.symbol}
                </span>
              )}
              <span className="pv-pass-name">{bag.name}</span>
              <span className="pv-pass-stub">
                <span />
              </span>
            </span>
          </span>
        </span>
      ))}
      {extra > 0 && <span className="pv-hold-more">+{extra}</span>}
      <span className="pv-hold-lip" />
    </div>
  );
}

/**
 * The arbiter's balance: each finished case is handed down onto its pan; the
 * beam rocks evenly while the arbiter weighs them and never settles to a
 * side. It is gone once the assessment exists.
 */
function Balance({
  handed,
  weighing,
}: {
  handed: readonly ReportId[];
  weighing: boolean;
}) {
  return (
    <div
      className={`pv-balance${weighing ? ' is-weighing' : ''}`}
      aria-hidden="true"
    >
      <div className="pv-beam">
        {CASES.map((id) => (
          <span key={id} className={`pv-pan is-${id}`}>
            {handed.includes(id) ? (
              <span className="pv-handed">
                <span className="pv-handed-arc">
                  <span className="pv-folder">
                    <ReportAvatar id={id} />
                    {id === 'support' ? 'Supporting' : 'Opposing'}
                  </span>
                </span>
              </span>
            ) : (
              <span className="pv-folder is-empty" />
            )}
          </span>
        ))}
      </div>
      <span className="pv-pivot" />
    </div>
  );
}

/** One at a time, like the checkpoint's captions: jokes, never status. */
function LiveCaption() {
  const caption = useRotatingCaption(PERSPECTIVE_CAPTIONS.length);
  return (
    <p
      key={caption.index}
      className={`checkpoint-caption pv-caption${caption.leaving ? ' is-leaving' : ''}`}
    >
      {PERSPECTIVE_CAPTIONS[caption.index]}
    </p>
  );
}
