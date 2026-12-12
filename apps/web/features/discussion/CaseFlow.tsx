'use client';
import {
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
  type RefObject,
} from 'react';
import { ArrowRight, ArrowUpRight, Info } from 'lucide-react';
import type {
  DiscussionResult,
  DiscussionRole,
} from '@/api/discussion-contracts';
import AuthorAvatar from '@/features/input/AuthorAvatar';
import CaseCoverage from './CaseCoverage';
import { ReportAvatar } from './DiscussionCheckpoint';
import {
  caseFlow,
  type CaseView,
  type FlowCheck,
  type FlowLink,
  type Outcome,
  type Side,
} from './case-flow';
import type { ReportId } from './screening';
import { reportUnavailableReason } from './status-copy';

type Result = DiscussionResult & {
  case_coverage: NonNullable<DiscussionResult['case_coverage']>;
};

const CASE_TITLES: Record<Side, string> = {
  support: 'Supporting case',
  oppose: 'Opposing case',
};
const MARKS: Record<Outcome, string> = { held: '✓', open: '?', refuted: '×' };
const COLUMNS: { outcome: Outcome; title: string }[] = [
  { outcome: 'held', title: 'Established' },
  { outcome: 'open', title: 'Still open' },
  { outcome: 'refuted', title: 'Rejected' },
];
const GATE_NOTES: Record<FlowLink['gate'], string> = {
  passed:
    'Both facts it joins hold. Checks test each fact, not the link between them.',
  failed: 'Not every fact it joins holds, and the link itself is not tested.',
  unresolved:
    'A fact it joins is unresolved, and the link itself is not tested.',
  unsupported: 'The checks cannot test this kind of link.',
};

/**
 * Perspectives for case-coverage reports, read top to bottom: what is under
 * debate, the supporting and opposing cases built from it, and the arbiter's
 * ruling. Lines carry each case's outcomes into the ruling's columns. Colour
 * only ever means how the evidence came out; the sides are told apart by
 * place and icon. Outcomes come from the coverage record and the checks; the
 * headlines and paragraphs are the generated reports.
 */
export default function CaseFlow({
  result,
  arrived,
  coverage,
  onCitation,
  onOpenReport,
  onShowEvidence,
}: {
  result: Result;
  /** While reports arrive: whether this one has. */
  arrived: (id: ReportId) => boolean;
  coverage: { numerical: number; total: number };
  onCitation: (id: string) => void;
  onOpenReport: (id: ReportId) => void;
  onShowEvidence?: () => void;
}) {
  const flow = caseFlow(result);
  const ref = useRef<HTMLDivElement>(null);
  const wires = useWires(ref);
  const checks = new Map(
    [...flow.ledger.held, ...flow.ledger.open, ...flow.ledger.refuted]
      .filter((item): item is FlowCheck => item.kind === 'check')
      .map((c) => [c.key, c]),
  );
  const written = (['support', 'oppose', 'arbiter'] as const)
    .map((id) => result.roles[id])
    .filter(
      (role) =>
        role.status === 'completed' && role.model !== 'deterministic-coverage',
    );
  const unreviewed = written.some(
    (role) => role.semantic_status === 'not_evaluated',
  );
  const linkCount = flow.ledger.open.filter((i) => i.kind === 'link').length;
  return (
    <div className="cf-flow" ref={ref}>
      <svg className="cf-wires" aria-hidden="true">
        {wires.map((w, i) => (
          <g key={i} className={`cf-wire is-${w.kind}`}>
            <path className="cf-wire-line" d={w.d} />
            <circle
              cx={w.start[0]}
              cy={w.start[1]}
              r={w.kind === 'fork' ? 3 : 4}
            />
            <path className="cf-wire-head" d={w.head} />
          </g>
        ))}
      </svg>

      <section className="cf-debate" aria-label="Under debate" data-wire-fork>
        <header>
          <span className="cf-kicker">{flow.debate.label}</span>
          {flow.debate.author && (
            <span className="cf-debate-by">
              <AuthorAvatar name={flow.debate.author} />
              {flow.debate.author}
            </span>
          )}
        </header>
        <blockquote>
          <p>
            {flow.debate.segments.map((s, i) =>
              s.kind === 'plain' ? (
                s.text
              ) : (
                <mark key={i} className={`cf-span is-${s.kind}`}>
                  {s.text}
                </mark>
              ),
            )}
          </p>
        </blockquote>
        {flow.debate.segments.some((s) => s.kind !== 'plain') ? (
          <p className="cf-debate-key">
            {flow.debate.segments.some((s) => s.kind === 'statement') && (
              <span>
                <i className="is-statement" aria-hidden="true" />
                checked statement
              </span>
            )}
            {flow.debate.segments.some((s) => s.kind === 'link') && (
              <span>
                <i className="is-link" aria-hidden="true" />
                the link it draws
              </span>
            )}
          </p>
        ) : (
          !flow.debate.attributed && (
            <p className="cf-debate-key">
              This topic is not a statement attributed to a participant.
            </p>
          )
        )}
      </section>

      <div className="cf-cases">
        {(['support', 'oppose'] as const).map((side) => (
          <CaseCard
            key={side}
            view={flow.cases[side]}
            role={result.roles[side]}
            arrived={arrived(side)}
            subject={flow.subject}
            checks={checks}
            result={result}
            onCitation={onCitation}
            onOpen={() => onOpenReport(side)}
          />
        ))}
      </div>

      <section
        className="cf-ruling"
        id="discussion-role-arbiter"
        aria-label="Arbiter assessment"
      >
        <header className="cf-head">
          <ReportAvatar id="arbiter" />
          <span className="cf-who">
            <strong>The arbiter’s ruling</strong>
            <span>Weighs both cases against the checks</span>
          </span>
          <span className="cf-tally">
            {checks.size} {checks.size === 1 ? 'check' : 'checks'}
            {linkCount > 0 &&
              ` · ${linkCount} ${linkCount === 1 ? 'link' : 'links'}`}
          </span>
        </header>
        <Report
          role={result.roles.arbiter}
          arrived={arrived('arbiter')}
          arbiter
        />
        <div className="cf-ledger">
          {COLUMNS.map(({ outcome, title }) => {
            const items = flow.ledger[outcome];
            const n = items.filter((i) => i.kind === 'check').length;
            const l = items.length - n;
            return (
              <section
                key={outcome}
                className={`cf-col is-${outcome}`}
                aria-label={title}
                data-col={outcome}
              >
                <header>
                  <Mark outcome={outcome} />
                  <h4>{title}</h4>
                  <span className="cf-col-count">
                    {[
                      l ? `${l} ${l === 1 ? 'link' : 'links'}` : '',
                      n ? `${n} ${n === 1 ? 'check' : 'checks'}` : '',
                    ]
                      .filter(Boolean)
                      .join(' · ')}
                  </span>
                </header>
                {items.length ? (
                  <ul>
                    {items.map((item) => (
                      <li key={item.key}>
                        {item.kind === 'link' ? (
                          <LinkItem link={item} onCitation={onCitation} />
                        ) : (
                          <CheckItem check={item} onCitation={onCitation} />
                        )}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="cf-col-empty">None</p>
                )}
              </section>
            );
          })}
        </div>
        <footer className="cf-ruling-foot">
          {result.roles.arbiter.status === 'completed' &&
            arrived('arbiter') && (
              <button
                type="button"
                className="text-button cf-go"
                onClick={() => onOpenReport('arbiter')}
              >
                Read the full assessment <ArrowRight size={14} />
              </button>
            )}
          <CaseCoverage
            coverage={result.case_coverage}
            side="arbiter"
            sources={result.sources}
            onCitation={onCitation}
            counts={false}
          />
          {flow.noSide.length > 0 && (
            <span className="cf-noside" title={flow.noSide.join(', ')}>
              {flow.noSide.length}{' '}
              {flow.noSide.length === 1
                ? 'contribution took'
                : 'contributions took'}{' '}
              no side
            </span>
          )}
        </footer>
      </section>

      <p className="cf-note">
        <Info size={14} aria-hidden="true" />
        <span>
          {coverage.numerical} of {coverage.total}{' '}
          {coverage.total === 1 ? 'statement' : 'statements'} checked. Checks do
          not test the reasoning.
          {written.length > 0 &&
            ` Cases and ruling text are AI-generated interpretations${unreviewed ? ' (semantic review: not evaluated)' : ''}; the three columns come from the checks.`}
        </span>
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
    </div>
  );
}

function CaseCard({
  view,
  role,
  arrived,
  subject,
  checks,
  result,
  onCitation,
  onOpen,
}: {
  view: CaseView;
  role: DiscussionRole;
  arrived: boolean;
  subject: string;
  checks: ReadonlyMap<string, FlowCheck>;
  result: Result;
  onCitation: (id: string) => void;
  onOpen: () => void;
}) {
  const { side } = view;
  const names = view.people.map((p) => p.author);
  return (
    <section
      className={`cf-case is-${side}`}
      id={`discussion-role-${side}`}
      aria-label={CASE_TITLES[side]}
      data-case={side}
    >
      <header className="cf-head">
        <ReportAvatar id={side} />
        <span className="cf-who">
          <strong>{CASE_TITLES[side]}</strong>
          <span>
            {side === 'support' ? 'For' : 'Against'} {subject}
          </span>
        </span>
        {names.length > 0 && (
          <span className="cf-people" title={names.join(', ')}>
            <span className="cf-avatars">
              {view.people.slice(0, 4).map((p) => (
                <AuthorAvatar
                  key={p.sourceId}
                  name={p.author}
                  main={p.isMain}
                />
              ))}
            </span>
            <span className="cf-names">
              {names.length > 3
                ? `${names.slice(0, 2).join(', ')} +${names.length - 2}`
                : names.join(', ')}
            </span>
          </span>
        )}
      </header>
      <Report role={role} arrived={arrived} />
      <h4 className="cf-kicker cf-sub">Its argument, checked</h4>
      {view.groups.length ? (
        view.groups.map((group) => {
          const inChain = new Set(
            group.links.flatMap((l) => [
              ...l.premises.map((p) => p.key),
              ...(l.conclusion ? [l.conclusion.key] : []),
            ]),
          );
          return (
            <div className="cf-group" key={group.sourceId}>
              {(view.groups.length > 1 || !group.isMain) && (
                <p className="cf-group-who">
                  <AuthorAvatar name={group.author} main={group.isMain} />
                  {group.author}
                  {group.isMain && <span> · original post</span>}
                </p>
              )}
              {group.links.map((link) => (
                <Chain
                  key={link.key}
                  link={link}
                  checks={checks}
                  onCitation={onCitation}
                />
              ))}
              {group.checks
                .filter((c) => !inChain.has(c.key))
                .map((c) => (
                  <Claim key={c.key} check={c} onCitation={onCitation} />
                ))}
            </div>
          );
        })
      ) : (
        <p className="cf-empty">
          {view.people.length
            ? 'No statement on this side has a factual check.'
            : 'No participant was assigned to this side.'}
        </p>
      )}
      <div className="cf-case-more">
        <CaseCoverage
          coverage={result.case_coverage}
          side={side}
          sources={result.sources}
          onCitation={onCitation}
          compact
        />
        {arrived && role.status === 'completed' && (
          <button
            type="button"
            className="text-button cf-go"
            onClick={onOpen}
            aria-label={`Read the full ${CASE_TITLES[side].toLowerCase()}`}
          >
            Read the case <ArrowRight size={14} />
          </button>
        )}
      </div>
      <div className="cf-exits" aria-label="How this case came out">
        {view.exits.map((exit) => (
          <span
            key={exit.outcome ?? 'none'}
            className={`cf-exit is-${exit.outcome ?? 'none'}`}
            data-exit={exit.outcome ?? undefined}
          >
            {exit.outcome && <Mark outcome={exit.outcome} />}
            {exit.text}
          </span>
        ))}
      </div>
    </section>
  );
}

/** A report's headline and paragraphs, or why it is not there. */
function Report({
  role,
  arrived,
  arbiter = false,
}: {
  role: DiscussionRole;
  arrived: boolean;
  arbiter?: boolean;
}) {
  const Heading = arbiter ? 'h2' : 'h3';
  if (!arrived || role.status === 'pending')
    return (
      <p className="cf-pending">
        {arbiter
          ? 'The ruling is written once both cases are ready.'
          : 'This case is still being written.'}
      </p>
    );
  if (role.status !== 'completed')
    return (
      <>
        <Heading className="cf-headline">
          {arbiter
            ? 'The comparison is not available.'
            : 'This case is not available.'}
        </Heading>
        <p className="cf-lead">
          {reportUnavailableReason(role)} Completed factual checks remain
          available in Results.
        </p>
      </>
    );
  const [first, ...rest] = role.conclusion;
  const headline = role.headline?.text ?? first?.text ?? '';
  const lead = role.headline ? role.summary : [...role.summary, ...rest];
  return (
    <>
      {headline && <Heading className="cf-headline">{headline}</Heading>}
      {lead.map((n, i) => (
        <p className="cf-lead" key={i}>
          {n.text}
        </p>
      ))}
    </>
  );
}

function Mark({ outcome }: { outcome: Outcome }) {
  return (
    <span className={`cf-mark is-${outcome}`} aria-hidden="true">
      {MARKS[outcome]}
    </span>
  );
}

/** Opens its evidence when it has a citation. */
function Cited({
  citationId,
  label,
  className,
  onCitation,
  children,
}: {
  citationId: string | null;
  label: string;
  className: string;
  onCitation: (id: string) => void;
  children: ReactNode;
}) {
  return citationId ? (
    <button
      type="button"
      className={className}
      aria-label={label}
      title={label}
      onClick={() => onCitation(citationId)}
    >
      {children}
    </button>
  ) : (
    <span className={className} title={label}>
      {children}
    </span>
  );
}

function Claim({
  check,
  onCitation,
}: {
  check: FlowCheck | { key: string; text: string };
  onCitation: (id: string) => void;
}) {
  if (!('kind' in check))
    return (
      <span className="cf-claim is-none" title="Not checked">
        <span className="cf-claim-text">{check.text}</span>
        <span className="cf-claim-value">Not checked</span>
      </span>
    );
  return (
    <Cited
      citationId={check.citationId}
      label={`${check.author}: ${check.text}, ${check.label.toLowerCase()}`}
      className={`cf-claim is-${check.outcome}`}
      onCitation={onCitation}
    >
      <Mark outcome={check.outcome} />
      <span className="cf-claim-text">{check.text}</span>
      <span className="cf-claim-value">
        {[check.series, check.value].filter(Boolean).join(' · ')}
        {check.outcome !== 'held' && (
          <b>
            {check.series || check.value ? ' · ' : ''}
            {check.label}
          </b>
        )}
      </span>
    </Cited>
  );
}

/** Premises, the link they are joined by, and the conclusion. */
function Chain({
  link,
  checks,
  onCitation,
}: {
  link: FlowLink;
  checks: ReadonlyMap<string, FlowCheck>;
  onCitation: (id: string) => void;
}) {
  const claim = (s: { key: string; text: string }) => (
    <Claim key={s.key} check={checks.get(s.key) ?? s} onCitation={onCitation} />
  );
  return (
    <div className="cf-chain">
      <div className="cf-chain-side">{link.premises.map(claim)}</div>
      <Cited
        citationId={link.citationId}
        label={`The link “${link.connective ?? 'between these statements'}” is not tested`}
        className="cf-connective"
        onCitation={onCitation}
      >
        <span>{link.connective ?? 'link'}?</span>
      </Cited>
      <div className="cf-chain-side">
        {link.conclusion && claim(link.conclusion)}
      </div>
    </div>
  );
}

const sidesLabel = (sides: Side[]) =>
  sides.length === 2
    ? 'both cases'
    : sides[0] === 'support'
      ? 'supporting case'
      : sides[0] === 'oppose'
        ? 'opposing case'
        : 'no side';

function CheckItem({
  check,
  onCitation,
}: {
  check: FlowCheck;
  onCitation: (id: string) => void;
}) {
  return (
    <div className={`cf-item is-${check.outcome}`}>
      <Cited
        citationId={check.citationId}
        label={`${check.author}: ${check.text}, ${check.label.toLowerCase()}`}
        className="cf-item-name"
        onCitation={onCitation}
      >
        {check.text}
      </Cited>
      <span className="cf-item-value">
        {check.value ?? (check.outcome === 'open' ? check.label : '')}
      </span>
      {check.outcome !== 'held' && check.sentence && (
        <span className="cf-item-why">{check.sentence}</span>
      )}
      <span className="cf-item-by">
        <AuthorAvatar name={check.author} main={check.isMain} />
        {check.author} · {sidesLabel(check.sides)}
      </span>
    </div>
  );
}

function LinkItem({
  link,
  onCitation,
}: {
  link: FlowLink;
  onCitation: (id: string) => void;
}) {
  const whose = link.isMain ? 'The post’s' : `${link.author}’s`;
  return (
    <div className="cf-item is-link">
      <Cited
        citationId={link.citationId}
        label={`${link.author}: link, not tested`}
        className="cf-item-name cf-item-link"
        onCitation={onCitation}
      >
        {link.connective
          ? `${whose} “${link.connective}”`
          : `The link ${link.author} draws`}
      </Cited>
      {link.conclusion && (
        <span className="cf-item-joins">
          {link.premises.map((p) => p.text).join(' + ')} →{' '}
          {link.conclusion.text}
        </span>
      )}
      <span className="cf-item-why">{GATE_NOTES[link.gate]}</span>
      {link.statisticalContext && (
        <span className="cf-item-context">
          Statistical context recorded: association, not cause
        </span>
      )}
      <span className="cf-item-by">
        <AuthorAvatar name={link.author} main={link.isMain} />
        {link.author} · {sidesLabel(link.sides)}
      </span>
    </div>
  );
}

type Wire = {
  kind: 'fork' | Outcome;
  d: string;
  head: string;
  start: [number, number];
};

/**
 * The lines between the boxes: the target forks into both cases, and each
 * case's outcome strip runs into the ruling column it belongs to. Drawn only
 * while the two cases sit side by side.
 */
function useWires(ref: RefObject<HTMLDivElement | null>) {
  const [wires, setWires] = useState<Wire[]>([]);
  useLayoutEffect(() => {
    const root = ref.current;
    if (!root) return;
    const draw = () => {
      const box = root.getBoundingClientRect();
      const rect = (el: Element) => {
        const r = el.getBoundingClientRect();
        return {
          left: r.left - box.left,
          right: r.right - box.left,
          top: r.top - box.top,
          bottom: r.bottom - box.top,
          cx: (r.left + r.right) / 2 - box.left,
        };
      };
      const cases = [...root.querySelectorAll('[data-case]')].map(rect);
      const ruling = root.querySelector('.cf-ruling');
      if (
        cases.length !== 2 ||
        !ruling ||
        Math.abs(cases[0].top - cases[1].top) > 4
      ) {
        setWires((w) => (w.length ? [] : w));
        return;
      }
      const curve = (
        kind: Wire['kind'],
        [sx, sy]: [number, number],
        [ex, ey]: [number, number],
      ): Wire => {
        const my = (sy + ey) / 2;
        const tip = kind === 'fork' ? 7 : 9;
        return {
          kind,
          start: [sx, sy],
          d: `M${sx} ${sy} C ${sx} ${my}, ${ex} ${my}, ${ex} ${ey - tip}`,
          head: `M${ex} ${ey} l-${tip * 0.65} -${tip} h${tip * 1.3} z`,
        };
      };
      const next: Wire[] = [];
      const fork = root.querySelector('[data-wire-fork]');
      if (fork) {
        const f = rect(fork);
        next.push(
          curve('fork', [f.cx - 36, f.bottom], [cases[0].cx, cases[0].top]),
        );
        next.push(
          curve('fork', [f.cx + 36, f.bottom], [cases[1].cx, cases[1].top]),
        );
      }
      const top = rect(ruling).top - 3;
      for (const exit of root.querySelectorAll<HTMLElement>('[data-exit]')) {
        const outcome = exit.dataset.exit as Outcome;
        const col = root.querySelector(`[data-col="${outcome}"]`);
        if (!col) continue;
        const e = rect(exit);
        next.push(curve(outcome, [e.cx, e.bottom], [rect(col).cx, top]));
      }
      setWires(next);
    };
    draw();
    const observer = new ResizeObserver(draw);
    observer.observe(root);
    for (const el of root.querySelectorAll(
      '[data-case], .cf-debate, .cf-ruling',
    ))
      observer.observe(el);
    return () => observer.disconnect();
  }, [ref]);
  return wires;
}
