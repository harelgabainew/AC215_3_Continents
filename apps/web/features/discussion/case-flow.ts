import type {
  DiscussionResult,
  SourceRecord,
} from '@/api/discussion-contracts';
import {
  CHECK_LABELS,
  statementChecks,
  type StatementCheck,
} from '../evidence/coverage.ts';
import {
  evidenceSummary,
  verdictSentence,
} from '../evidence/evidence-summary.ts';

/**
 * Perspectives as a flow: the target under debate, the two cases built from
 * it, and the arbiter's ruling. Everything here is read from the server's
 * case-coverage record and the recorded checks: which side a check or link
 * belongs to, and how it came out. Generated report text never decides an
 * outcome, and nothing is inferred from stance or tone.
 */

export type Side = 'support' | 'oppose';
/** Where a check or link lands in the ruling. */
export type Outcome = 'held' | 'open' | 'refuted';
type Coverage = NonNullable<DiscussionResult['case_coverage']>;
type Gate = 'passed' | 'failed' | 'unresolved' | 'unsupported';

/** Coverage check statuses; attribution-withheld checks are left out. */
const CHECK_OUTCOMES = {
  SUPPORTED: 'held',
  REFUTED: 'refuted',
  INSUFFICIENT_EVIDENCE: 'open',
  unexecuted: 'open',
} as const satisfies Record<string, Outcome>;
/** A link's reasoning is never tested, so every link stays open. */
const GATES: readonly Gate[] = [
  'passed',
  'failed',
  'unresolved',
  'unsupported',
];

type Speaker = { sourceId: string; author: string; isMain: boolean };

export type FlowCheck = Speaker & {
  kind: 'check';
  /** `source:statement`, as the coverage record keys it. */
  key: string;
  statementId: string;
  text: string;
  series: string | null;
  value: string | null;
  outcome: Outcome;
  label: string;
  /** The verifier's plain sentence for a decided outcome. */
  sentence: string | null;
  citationId: string | null;
  sides: Side[];
};

export type FlowLink = Speaker & {
  kind: 'link';
  /** `source:link`, as the coverage record keys it. */
  key: string;
  linkId: string;
  connective: string | null;
  premises: { key: string; text: string }[];
  conclusion: { key: string; text: string } | null;
  gate: Gate;
  reason: string;
  statisticalContext: boolean;
  citationId: string | null;
  sides: Side[];
};

export type Exit = { outcome: Outcome | null; text: string };

export type CaseView = {
  side: Side;
  people: Speaker[];
  /** Each contribution on this side with its checks and links, in discussion order. */
  groups: (Speaker & { checks: FlowCheck[]; links: FlowLink[] })[];
  exits: Exit[];
};

export type Segment = { text: string; kind: 'plain' | 'statement' | 'link' };

export type FlowView = {
  subject: string;
  debate: {
    label: string;
    author: string | null;
    attributed: boolean;
    segments: Segment[];
  };
  cases: Record<Side, CaseView>;
  ledger: {
    held: FlowCheck[];
    open: (FlowLink | FlowCheck)[];
    refuted: FlowCheck[];
  };
  noSide: string[];
};

const SUBJECTS: Record<Coverage['target_origin'], string> = {
  main_post: 'the post',
  selected_comment: 'the comment',
  inferred: 'the topic',
  user_topic: 'the topic',
  facts_only: 'the review',
};
const DEBATE_LABELS: Record<Coverage['target_origin'], string> = {
  main_post: 'The post under debate',
  selected_comment: 'The comment under debate',
  inferred: 'The inferred topic under debate',
  user_topic: 'Your topic under debate',
  facts_only: 'Facts-only review',
};

function members(coverage: Coverage, id: string) {
  return new Set(coverage.metrics.find((m) => m.id === id)?.member_ids ?? []);
}

/** The keys a group's metrics place under each status. */
function grouped<K extends string>(
  coverage: Coverage,
  group: string,
  kind: 'checks' | 'gates',
  statuses: readonly K[],
) {
  const placed = new Map<string, K>();
  for (const status of statuses)
    for (const key of members(coverage, `${group}.${kind}.${status}`))
      placed.set(key, status);
  return placed;
}

/** "+0.48%", or the two readings: "13.2% → 11.0%". Null for other shapes. */
function reading(check: StatementCheck) {
  const summary = check.fact ? evidenceSummary(check.fact) : null;
  if (!summary) return { series: null, value: null };
  if (summary.change)
    return { series: summary.seriesId, value: summary.change };
  const percent = /^percent/i.test(summary.units ?? '');
  return {
    series: summary.seriesId,
    value: summary.points
      .map((p) => `${p.value}${percent ? '%' : ''}`)
      .join(' → '),
  };
}

export function caseFlow(
  result: DiscussionResult & { case_coverage: Coverage },
): FlowView {
  const coverage = result.case_coverage;
  const speakers = new Map<string, Speaker>(
    result.sources.map((s) => [
      s.source.id,
      {
        sourceId: s.source.id,
        author: s.source.author,
        isMain:
          coverage.memberships.find((m) => m.source_id === s.source.id)
            ?.is_main_post ?? false,
      },
    ]),
  );
  const statuses = Object.keys(
    CHECK_OUTCOMES,
  ) as (keyof typeof CHECK_OUTCOMES)[];
  const sideChecks = {
    support: grouped(coverage, 'support', 'checks', statuses),
    oppose: grouped(coverage, 'oppose', 'checks', statuses),
  };
  const sideLinks = {
    support: grouped(coverage, 'support', 'gates', GATES),
    oppose: grouped(coverage, 'oppose', 'gates', GATES),
  };
  const allChecks = grouped(coverage, 'discussion', 'checks', statuses);
  const allLinks = grouped(coverage, 'discussion', 'gates', GATES);
  const withContext = members(coverage, 'discussion.statistical_context');
  const sidesOf = (key: string, kind: 'checks' | 'links') =>
    (['support', 'oppose'] as const).filter((side) =>
      (kind === 'checks' ? sideChecks : sideLinks)[side].has(key),
    );

  // Every check and link the coverage record placed, in discussion order.
  const checks = new Map<string, FlowCheck>();
  const links = new Map<string, FlowLink>();
  for (const record of result.sources) {
    const speaker = speakers.get(record.source.id)!;
    const statements = statementChecks(record.analysis, record.mentions);
    const textOf = (id: string) =>
      statements.find((c) => c.statement.id === id)?.statement.text ?? id;
    for (const check of statements) {
      const key = `${record.source.id}:${check.statement.id}`;
      const status = allChecks.get(key);
      if (!status) continue;
      checks.set(key, {
        ...speaker,
        kind: 'check',
        key,
        statementId: check.statement.id,
        text: check.fact?.claim.claim_text ?? check.statement.text,
        ...reading(check),
        outcome: CHECK_OUTCOMES[status],
        label: CHECK_LABELS[check.status],
        sentence: check.fact ? verdictSentence(check.fact) : null,
        citationId:
          result.citations.find(
            (c) =>
              c.kind === 'claim' &&
              c.source_id === record.source.id &&
              c.statement_id === check.statement.id,
          )?.id ?? null,
        sides: sidesOf(key, 'checks'),
      });
    }
    for (const assessment of record.analysis?.relationships ?? []) {
      const key = `${record.source.id}:${assessment.link_id}`;
      const gate = allLinks.get(key);
      if (!gate) continue;
      const link = record.analysis?.argument?.links.find(
        (l) => l.id === assessment.link_id,
      );
      const premiseIds =
        link?.premise_ids ?? assessment.required_statement_ids.slice(0, -1);
      const conclusionId =
        link?.conclusion_id ?? assessment.required_statement_ids.at(-1);
      links.set(key, {
        ...speaker,
        kind: 'link',
        key,
        linkId: assessment.link_id,
        connective: link?.connective?.text ?? null,
        premises: premiseIds.map((id) => ({
          key: `${record.source.id}:${id}`,
          text: textOf(id),
        })),
        conclusion: conclusionId
          ? {
              key: `${record.source.id}:${conclusionId}`,
              text: textOf(conclusionId),
            }
          : null,
        gate,
        reason: assessment.reason,
        statisticalContext: withContext.has(key),
        citationId:
          result.citations.find(
            (c) =>
              c.kind === 'relationship' &&
              c.source_id === record.source.id &&
              c.relationship_id === assessment.link_id,
          )?.id ?? null,
        sides: sidesOf(key, 'links'),
      });
    }
  }

  const subject = SUBJECTS[coverage.target_origin];
  const caseOf = (side: Side): CaseView => {
    const people = coverage.memberships
      .filter((m) => m.sides?.some((s) => s === side))
      .map((m) => speakers.get(m.source_id)!)
      .filter(Boolean);
    const mine = <T extends FlowCheck | FlowLink>(items: Map<string, T>) =>
      [...items.values()].filter((item) => item.sides.includes(side));
    const sideChecksList = mine(checks);
    const sideLinksList = mine(links);
    const groups = result.sources
      .map((record) => ({
        ...speakers.get(record.source.id)!,
        checks: sideChecksList.filter((c) => c.sourceId === record.source.id),
        links: sideLinksList.filter((l) => l.sourceId === record.source.id),
      }))
      .filter((g) => g.checks.length || g.links.length);
    return {
      side,
      people,
      groups,
      exits: exits(sideChecksList, sideLinksList.length),
    };
  };

  const placed = [...checks.values()];
  return {
    subject,
    debate: debate(result, coverage, allChecks, allLinks),
    cases: { support: caseOf('support'), oppose: caseOf('oppose') },
    ledger: {
      held: placed.filter((c) => c.outcome === 'held'),
      open: [...links.values(), ...placed.filter((c) => c.outcome === 'open')],
      refuted: placed.filter((c) => c.outcome === 'refuted'),
    },
    noSide: coverage.memberships
      .filter((m) => !m.sides?.length)
      .map((m) => speakers.get(m.source_id)?.author ?? m.source_id),
  };
}

/** How a case's own checks and links came out, one strip per outcome. */
export function exits(checks: FlowCheck[], links: number): Exit[] {
  const held = checks.filter((c) => c.outcome === 'held').length;
  const refuted = checks.filter((c) => c.outcome === 'refuted').length;
  const open = checks.length - held - refuted;
  const total = checks.length;
  const out: Exit[] = [];
  if (held)
    out.push({
      outcome: 'held',
      text:
        held < total
          ? `${held} of ${total} facts hold`
          : held === 1
            ? 'Its fact holds'
            : held === 2
              ? 'Both facts hold'
              : `All ${held} facts hold`,
    });
  if (open || links)
    out.push({
      outcome: 'open',
      text: [
        links === 1
          ? 'The link is not tested'
          : links > 1
            ? `${links} links are not tested`
            : '',
        open ? `${open} unresolved` : '',
      ]
        .filter(Boolean)
        .join(' · '),
    });
  if (refuted)
    out.push({
      outcome: 'refuted',
      text:
        refuted === total
          ? refuted === 1
            ? 'Its claim is refuted by the data'
            : `All ${refuted} claims are refuted by the data`
          : `${refuted} refuted`,
    });
  return out.length
    ? out
    : [{ outcome: null, text: 'No factual checks on this side' }];
}

/**
 * The target's text, with its checked statements and the links it draws
 * marked. Spans are the server's own offsets (code points); they are only
 * used when the target is a participant's whole contribution.
 */
function debate(
  result: DiscussionResult,
  coverage: Coverage,
  checks: ReadonlyMap<string, unknown>,
  links: ReadonlyMap<string, unknown>,
): FlowView['debate'] {
  const record = result.sources.find(
    (s) => s.source.id === result.target.source_id,
  );
  const base = {
    label: DEBATE_LABELS[coverage.target_origin],
    author: result.target.author,
    attributed: !!result.target.source_id,
  };
  if (!record || record.source.text !== result.target.text)
    return { ...base, segments: [{ text: result.target.text, kind: 'plain' }] };
  return { ...base, segments: marked(record, checks, links) };
}

export function marked(
  record: SourceRecord,
  checks: ReadonlyMap<string, unknown>,
  links: ReadonlyMap<string, unknown>,
): Segment[] {
  const id = record.source.id;
  const spans = [
    ...record.mentions
      .filter(
        (m) =>
          m.binding_status === 'bound' && checks.has(`${id}:${m.statement_id}`),
      )
      .map((m) => ({ start: m.start, end: m.end, kind: 'statement' as const })),
    ...(record.analysis?.argument?.links ?? [])
      .filter((l) => l.connective && links.has(`${id}:${l.id}`))
      .map((l) => ({
        start: l.connective!.start,
        end: l.connective!.end,
        kind: 'link' as const,
      })),
  ].sort((a, b) => a.start - b.start);
  const chars = Array.from(record.source.text);
  const segments: Segment[] = [];
  let at = 0;
  for (const span of spans) {
    if (span.start < at || span.end > chars.length) continue;
    if (span.start > at)
      segments.push({
        text: chars.slice(at, span.start).join(''),
        kind: 'plain',
      });
    segments.push({
      text: chars.slice(span.start, span.end).join(''),
      kind: span.kind,
    });
    at = span.end;
  }
  if (at < chars.length)
    segments.push({ text: chars.slice(at).join(''), kind: 'plain' });
  return segments;
}
