'use client';
import { useState, type CSSProperties, type ReactNode } from 'react';
import { ArrowRight, ArrowUpRight, Info } from 'lucide-react';
import { verdictDisplay } from '@/api/contracts';
import type { DiscussionJob, DiscussionRole } from '@/api/discussion-contracts';
import { CHECK_LABELS, statementChecks } from '@/features/evidence/coverage';
import { evidenceSummary } from '@/features/evidence/evidence-summary';
import AuthorAvatar from '@/features/input/AuthorAvatar';
import { useRotatingCaption } from '@/features/workspace/checkpoint/useRotatingCaption';
import { ReportAvatar } from './DiscussionCheckpoint';
import {
  PERSPECTIVE_CAPTIONS,
  type PerspectivesProgress,
  type ReportId,
  type ReportState,
} from './screening';

type Result = NonNullable<DiscussionJob['result']>;
type Side = 'support' | 'oppose';
const CASES = ['support', 'oppose'] as const;

/**
 * Perspectives as a debate: the post (or topic) under debate branches into
 * the supporting case (green) and the opposing case (red), and both lines run
 * into the arbiter. The arbiter's card weighs the checked facts: each one
 * sits on the side it helps (a claim that held helps its own side, one that
 * failed helps the other), the beam tips toward the heavier side and the card
 * takes that side's colour. The reports carry no verdict field, so the
 * colour is the checks' balance, never a reading of the generated text.
 * Every line of text comes from the reports or the checks they cite.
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
  const sides = sidesOf(result, mainSourceId, targetIsMain);
  const subject = targetIsMain ? 'the post' : 'the topic';
  const weights = weighFacts(result, sides);
  const card = (id: ReportId) => (
    <ReportCard
      key={id}
      id={id}
      role={result.roles[id]}
      state={stateOf(id)}
      side={
        id === 'arbiter'
          ? null
          : [
              ...new Set(
                result.sources
                  .filter((s) => sides.get(s.source.id) === id)
                  .map((s) => s.source.author),
              ),
            ]
      }
      subject={subject}
      weighed={
        id === 'arbiter' && !pending(id) ? (
          <Weighed
            weights={weights}
            subject={subject}
            onCitation={onCitation}
          />
        ) : null
      }
      lean={id === 'arbiter' ? weights.lean : null}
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
      <Debated result={result} targetIsMain={targetIsMain} />
      <div className="pv-fork" aria-hidden="true">
        <span className="pv-branch is-support" />
        <span className="pv-branch is-oppose" />
        <span className="pv-arrow is-support" />
        <span className="pv-arrow is-oppose" />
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
      {/* Both cases run into the arbiter, each in its own colour. */}
      <div className="pv-merge" aria-hidden="true">
        <span className="pv-branch is-support" />
        <span className="pv-branch is-oppose" />
        <span className="pv-drop is-support" />
        <span className="pv-drop is-oppose" />
        <span className="pv-arrow is-support" />
        <span className="pv-arrow is-oppose" />
        {pending('arbiter') &&
          handed.map((id) => (
            <span key={id} className={`pv-packet is-${id}`} />
          ))}
      </div>
      {card('arbiter')}
      {progress ? (
        <LiveCaption />
      ) : (
        <p className="pv-foot">
          <Info size={14} aria-hidden="true" />
          {coverage.numerical} of {coverage.total}{' '}
          {coverage.total === 1 ? 'statement' : 'statements'} checked. Checks do
          not test the reasoning.
          {generated &&
            ` Cases are AI-generated interpretations${unreviewed ? ' (semantic review: not evaluated)' : ''}.`}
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
      )}
    </div>
  );
}

const TITLES: Record<ReportId, string> = {
  support: 'Supporting case',
  oppose: 'Opposing case',
  arbiter: 'Arbiter assessment',
};
/** Who speaks, as a person: the reader should never have to work it out. */
const SPEAKERS: Record<ReportId, string> = {
  support: 'Supporter',
  oppose: 'Opponent',
  arbiter: 'Arbiter',
};
const BRIEFS: Record<ReportId, (subject: string) => string> = {
  support: (subject) => `For ${subject}`,
  oppose: (subject) => `Against ${subject}`,
  arbiter: () => 'Weighs both cases against the checks',
};

/** What is being argued about: the main post, or the comparison topic. */
function Debated({
  result,
  targetIsMain,
}: {
  result: Result;
  targetIsMain: boolean;
}) {
  return (
    <section className="pv-debated" aria-label="Under debate">
      <header className="pv-debated-head">
        <span className="compose-label">
          {targetIsMain ? 'The post under debate' : 'The topic under debate'}
        </span>
        {targetIsMain && result.target.author && (
          <span className="pv-debated-by">
            <AuthorAvatar name={result.target.author} />
            {result.target.author}
          </span>
        )}
      </header>
      <blockquote className="pv-debated-text">
        <p>{result.target.text}</p>
      </blockquote>
    </section>
  );
}

/**
 * Which side each contribution is on: as the server grouped them for the
 * cases, or by classified stance when no grouping was recorded. The main
 * post argues its own side; a contribution on both sides, or neither, is on
 * none.
 */
function sidesOf(
  result: Result,
  mainSourceId: string | null,
  targetIsMain: boolean,
) {
  const sides = new Map<string, Side>();
  const memberships = result.case_coverage?.memberships;
  if (memberships) {
    for (const m of memberships)
      if (m.sides?.length === 1) sides.set(m.source_id, m.sides[0]);
    return sides;
  }
  for (const record of result.sources) {
    const stance = record.classification.stance;
    if (targetIsMain && record.source.id === mainSourceId)
      sides.set(record.source.id, 'support');
    else if (stance === 'supports') sides.set(record.source.id, 'support');
    else if (stance === 'refutes') sides.set(record.source.id, 'oppose');
  }
  return sides;
}

type Weight = {
  id: string;
  citationId: string | null;
  name: string;
  value: string | null;
  status: 'supported' | 'refuted';
  author: string;
};
type Lean = 'for' | 'against' | 'split' | 'none';

/**
 * The checked facts on the scale. A claim that held helps its speaker's side;
 * one that failed helps the other. Unresolved checks weigh nothing and are
 * only counted.
 */
function weighFacts(result: Result, sides: Map<string, Side>) {
  const pans = { for: [] as Weight[], against: [] as Weight[], unresolved: 0 };
  for (const record of result.sources) {
    const side = sides.get(record.source.id);
    if (!side) continue;
    for (const check of statementChecks(record.analysis, record.mentions)) {
      if (!check.bound || !check.fact) continue;
      if (check.status === 'insufficient') pans.unresolved++;
      if (check.status !== 'supported' && check.status !== 'refuted') continue;
      const summary = evidenceSummary(check.fact);
      const helpsPost = (check.status === 'supported') === (side === 'support');
      pans[helpsPost ? 'for' : 'against'].push({
        id: `${record.source.id}:${check.statement.id}`,
        citationId:
          result.citations.find(
            (c) =>
              c.kind === 'claim' &&
              c.source_id === record.source.id &&
              c.statement_id === check.statement.id,
          )?.id ?? null,
        name: summary?.title ?? check.statement.text,
        value: summary
          ? (summary.change ??
            `${summary.points.map((p) => p.value).join(' → ')}${summary.units ? ` ${summary.units}` : ''}`)
          : null,
        status: check.status,
        author: record.source.author,
      });
    }
  }
  const lean: Lean =
    !pans.for.length && !pans.against.length
      ? 'none'
      : pans.for.length > pans.against.length
        ? 'for'
        : pans.against.length > pans.for.length
          ? 'against'
          : 'split';
  return { ...pans, lean };
}

const LEANS: Record<Lean, (subject: string) => string> = {
  for: (subject) => `Checked facts favour ${subject}`,
  against: (subject) => `Checked facts weigh against ${subject}`,
  split: () => 'Checked facts are split',
  none: () => 'No checked facts to weigh',
};

/**
 * The arbiter's scale: the facts for the post on the left pan, those against
 * it on the right; the beam tips toward the heavier pan.
 */
function Weighed({
  weights,
  subject,
  onCitation,
}: {
  weights: ReturnType<typeof weighFacts>;
  subject: string;
  onCitation: (id: string) => void;
}) {
  if (weights.lean === 'none') return null;
  const tilt = weights.lean === 'for' ? -1 : weights.lean === 'against' ? 1 : 0;
  const pan = (key: 'for' | 'against') => (
    <div className={`pv-pan-side is-${key}`}>
      <span className="pv-pan-label">
        {key === 'for' ? 'For' : 'Against'} {subject}
        <b>{weights[key].length}</b>
      </span>
      <ul aria-label={`Checked facts ${key} ${subject}`}>
        {weights[key].map((w) => {
          const body = (
            <>
              <AuthorAvatar name={w.author} />
              <span className="pv-weight-mark" aria-hidden="true">
                {w.status === 'supported' ? '✓' : '×'}
              </span>
              <span className="pv-weight-name">{w.name}</span>
              {w.value && <span className="pv-weight-value">{w.value}</span>}
            </>
          );
          const label = `${w.author}: ${w.name}, ${CHECK_LABELS[w.status].toLowerCase()}`;
          return (
            <li key={w.id}>
              {w.citationId ? (
                <button
                  type="button"
                  className="pv-weight"
                  data-status={w.status}
                  title={label}
                  aria-label={label}
                  onClick={() => onCitation(w.citationId!)}
                >
                  {body}
                </button>
              ) : (
                <span
                  className="pv-weight"
                  data-status={w.status}
                  title={label}
                >
                  {body}
                </span>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
  return (
    <figure
      className="pv-weighed"
      style={{ '--tilt': tilt } as CSSProperties}
      aria-label={LEANS[weights.lean](subject)}
    >
      <div className="pv-pans">
        {pan('for')}
        {pan('against')}
      </div>
      <div className="pv-plank" aria-hidden="true">
        <span className="pv-fulcrum" />
      </div>
      {weights.unresolved > 0 && (
        <figcaption>
          {weights.unresolved} unresolved{' '}
          {weights.unresolved === 1 ? 'check weighs' : 'checks weigh'} nothing.
        </figcaption>
      )}
    </figure>
  );
}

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
 * and a plain note; once the report exists the card fills in with it. The
 * arbiter's card also carries the scale, which needs no generated text.
 */
function ReportCard({
  id,
  role,
  state,
  side,
  subject,
  weighed,
  lean,
  pendingBody,
  note,
  onOpen,
}: {
  id: ReportId;
  role: DiscussionRole;
  /** While the reports are written: this one's state. Null when finished. */
  state: ReportState | null;
  /** The participants on this case's side; null for the arbiter. */
  side: string[] | null;
  subject: string;
  weighed: ReactNode;
  lean: Lean | null;
  pendingBody: ReactNode;
  note: string;
  onOpen: () => void;
}) {
  const pending = state === 'waiting' || state === 'writing';
  const done = !pending && role.status === 'completed';
  const { headline, lead } = gist(role);
  const arbiter = id === 'arbiter';
  return (
    <section
      className={`pv-card discussion-role is-${id}${pending ? ` is-${state}` : ''}${done ? ' is-done' : ''}${lean && !pending ? ` lean-${lean}` : ''}`}
      id={`discussion-role-${id}`}
      aria-label={TITLES[id]}
      aria-busy={pending || undefined}
    >
      <header className="pv-kicker">
        <ReportAvatar id={id} />
        <span className="pv-speaker">
          <strong>{SPEAKERS[id]}</strong>
          <span>{BRIEFS[id](subject)}</span>
        </span>
        {pending ? (
          <span className={`pv-state is-${state}`}>
            {state === 'waiting' ? 'Waiting' : arbiter ? 'Weighing' : 'Writing'}
          </span>
        ) : lean ? (
          <span className="pv-lean">{LEANS[lean](subject)}</span>
        ) : (
          !!side?.length && (
            <span className="pv-side" title={side.join(', ')}>
              <span className="pv-side-label">On this side</span>
              <span className="sr-only">{side.join(', ')}</span>
              {side.slice(0, 4).map((author) => (
                <AuthorAvatar key={author} name={author} />
              ))}
              {side.length > 4 && (
                <span className="pv-side-more">+{side.length - 4}</span>
              )}
            </span>
          )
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
        </>
      ) : (
        <p className="pv-lead">
          {role.status === 'pending'
            ? 'No report has been completed for this role.'
            : role.status === 'rejected'
              ? 'This report was not accepted. Completed factual evidence remains available in Results.'
              : role.error_code === 'synthesis_disabled'
                ? 'This report is unavailable: case generation is turned off. Completed factual evidence remains available in Results.'
                : 'This report is unavailable. Completed factual evidence remains available in Results.'}
        </p>
      )}
      {weighed}
      {done && (
        <div className="pv-card-foot">
          <button
            type="button"
            className="text-button"
            onClick={onOpen}
            aria-label={`Read the full ${TITLES[id].toLowerCase()}`}
          >
            {arbiter ? 'Full assessment' : 'Read the case'}{' '}
            <ArrowRight size={14} />
          </button>
        </div>
      )}
    </section>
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
