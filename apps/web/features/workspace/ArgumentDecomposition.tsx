import { ArrowRight, Check, FileSearch, X } from 'lucide-react';
import { useEffect, useId, useRef, useState } from 'react';
import type { ClaimResult } from '@/api/contracts';
import { verdictDisplay } from '@/api/contracts';
import type {
  Link,
  RelationshipAssessment,
  Statement,
  StatementExecution,
} from '@/api/generated/analysis_response';
import {
  evidenceSummary,
  groupDigits,
  periodLabel,
} from '@/features/evidence/evidence-summary';
import type { PreparedCheckDisplay } from '@/features/evidence/preparation-view';
import ReviewInfo from '@/features/evidence/ReviewInfo';
import ERERelationshipEvidence from './ERERelationshipEvidence';

const gates = {
  passed: 'Factual checks passed',
  failed: 'Factual checks failed',
  unresolved: 'Factual checks unresolved',
  unsupported: 'Factual gate unsupported',
};

const statementModes = {
  asserted: '',
  hypothetical: 'Hypothetical',
  alternative: 'Alternative',
  uncertain: 'Uncertain',
};

export function statementStatus(
  result?: ClaimResult,
  execution?: StatementExecution,
  prepared?: PreparedCheckDisplay,
) {
  if (result) {
    const status = verdictDisplay(result);
    return status.symbol === '○'
      ? { label: status.label, tone: 'unavailable', symbol: '–' }
      : status;
  }
  if (prepared?.label) {
    const symbol =
      prepared.status === 'clarification'
        ? '?'
        : prepared.status === 'insufficient'
          ? '!'
          : '–';
    return {
      label: prepared.label,
      tone: symbol === '–' ? 'unavailable' : 'insufficient',
      symbol,
    };
  }
  const labels = {
    provider_error: 'Check unavailable',
    skipped: 'Not checked',
    verified: 'Check unavailable',
    needs_clarification: 'Needs clarification',
  };
  const needsClarification =
    !execution || execution.status === 'needs_clarification';
  return {
    label: execution ? labels[execution.status] : 'Needs clarification',
    tone: needsClarification ? 'insufficient' : 'unavailable',
    symbol: needsClarification ? '?' : '–',
  };
}

/** Mark the original connective spans, whose offsets count Unicode code points. */
export function ArgumentQuote({
  text,
  links,
}: {
  text: string;
  links: Link[];
}) {
  const characters = Array.from(text);
  const spans = links
    .flatMap(({ connective }) => (connective ? [connective] : []))
    .sort((a, b) => a.start - b.start || a.end - b.end);
  const merged: Array<{ start: number; end: number }> = [];
  for (const { start, end } of spans) {
    const previous = merged.at(-1);
    if (previous && start < previous.end)
      previous.end = Math.max(end, previous.end);
    else merged.push({ start, end });
  }
  let cursor = 0;
  return (
    <blockquote>
      {merged.map(({ start, end }) => {
        const plain = characters.slice(cursor, start).join('');
        cursor = end;
        return (
          <span key={start}>
            {plain}
            <mark>{characters.slice(start, end).join('')}</mark>
          </span>
        );
      })}
      {characters.slice(cursor).join('')}
    </blockquote>
  );
}

function ClaimData({ result }: { result: ClaimResult }) {
  const summary = evidenceSummary(result);
  const { observations, calculation, selected_series: series } = result;
  if (!observations.length) return null;
  return (
    <div className="argument-data">
      {summary ? (
        <>
          <p className="argument-data-title">{summary.title}</p>
          <div className="argument-data-pair">
            <div>
              <time dateTime={summary.points[0].date}>
                {summary.points[0].label}
              </time>
              <strong>{summary.points[0].value}</strong>
            </div>
            <ArrowRight size={17} aria-hidden="true" />
            <div>
              <time dateTime={summary.points[1].date}>
                {summary.points[1].label}
              </time>
              <strong>{summary.points[1].value}</strong>
            </div>
          </div>
          {(summary.units || summary.change) && (
            <p className="argument-data-units">
              {summary.units}
              {summary.units && summary.change && ' · '}
              {summary.change && <>Change {summary.change}</>}
            </p>
          )}
        </>
      ) : observations.length <= 2 ? (
        <ul className="argument-data-observations">
          {observations.map((observation) => (
            <li key={observation.observation_id}>
              <p className="argument-data-title">
                {series?.series_id === observation.series_id
                  ? series.title
                  : observation.series_id}
              </p>
              <time dateTime={observation.date}>
                {periodLabel(observation.date, observation.frequency)}
              </time>
              {observation.value === null ? (
                <span className="argument-data-units">Missing observation</span>
              ) : (
                <strong>{groupDigits(observation.value)}</strong>
              )}
              <span className="argument-data-units">{observation.units}</span>
            </li>
          ))}
        </ul>
      ) : (
        <>
          <p className="argument-data-title">
            {series?.title ?? 'Evidence summary'}
          </p>
          {calculation && (
            <p className="argument-data-units">
              Calculated result{' '}
              <strong>{groupDigits(calculation.result)}</strong>{' '}
              {calculation.unit}
            </p>
          )}
          <p className="argument-data-units">
            {observations.length} source observations
          </p>
        </>
      )}
    </div>
  );
}

function VerdictIcon({
  label,
  tone,
  symbol,
  detail,
}: ReturnType<typeof statementStatus> & { detail?: string }) {
  const [open, setOpen] = useState(false);
  const tooltipId = useId();
  const control = useRef<HTMLDivElement>(null);
  const Icon = tone === 'supported' ? Check : tone === 'refuted' ? X : null;

  useEffect(() => {
    if (!open) return;
    function dismissOutside(event: PointerEvent) {
      if (
        event.target instanceof Node &&
        !control.current?.contains(event.target)
      )
        setOpen(false);
    }
    function dismissOnEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') setOpen(false);
    }
    document.addEventListener('pointerdown', dismissOutside);
    document.addEventListener('keydown', dismissOnEscape);
    return () => {
      document.removeEventListener('pointerdown', dismissOutside);
      document.removeEventListener('keydown', dismissOnEscape);
    };
  }, [open]);

  return (
    <div
      ref={control}
      className="argument-verdict-control"
      onPointerLeave={(event) => {
        if (event.pointerType === 'mouse') setOpen(false);
      }}
    >
      <button
        type="button"
        className={'argument-verdict-icon ' + tone}
        aria-label={label}
        aria-describedby={detail ? tooltipId : undefined}
        onPointerEnter={(event) => {
          if (event.pointerType === 'mouse') setOpen(true);
        }}
        onFocus={(event) => {
          if (event.currentTarget.matches(':focus-visible')) setOpen(true);
        }}
        onBlur={() => setOpen(false)}
        onClick={() => setOpen(true)}
      >
        {Icon ? (
          <Icon size={22} strokeWidth={3} aria-hidden="true" />
        ) : (
          <span aria-hidden="true">{symbol}</span>
        )}
      </button>
      <span className="argument-verdict-tooltip" role="tooltip" hidden={!open}>
        {label}
        {detail && <span id={tooltipId}>{detail}</span>}
      </span>
    </div>
  );
}

function ClaimCard({
  statement,
  result,
  execution,
  prepared,
  onEvidence,
}: {
  statement: Statement;
  result?: ClaimResult;
  execution?: StatementExecution;
  prepared?: PreparedCheckDisplay;
  onEvidence: (id: string) => void;
}) {
  const status = statementStatus(result, execution, prepared);
  const qualifier =
    statementModes[statement.assertion_mode] ||
    (statement.statement_type === 'forecast' ? 'Forecast' : '');
  return (
    <article
      className="claim-review source-card argument-node"
      id={'claim-card-' + statement.id}
      tabIndex={-1}
      aria-labelledby={'argument-' + statement.id}
    >
      <div className="argument-claim-header">
        <span className="source-avatar claim-number" aria-hidden="true">
          {statement.id}
        </span>
        <VerdictIcon {...status} />
        {qualifier && <span className="fact-pill">{qualifier}</span>}
      </div>
      <h2 id={'argument-' + statement.id}>
        <span className="sr-only">{statement.id} — </span>
        {statement.text}
      </h2>
      {result && <ClaimData result={result} />}
      <div className="claim-actions">
        {prepared?.reused && (
          <span className="fact-pill">Earlier evidence retained</span>
        )}
        <button
          type="button"
          className="text-button"
          onClick={() => onEvidence(statement.id)}
          aria-label={'View evidence for ' + statement.id}
        >
          <FileSearch size={16} aria-hidden="true" /> View evidence
        </button>
      </div>
    </article>
  );
}

const relationLabels = {
  asserted_inference: 'Asserted relationship',
  conditional: 'Conditional relationship',
  contrast: 'Contrast',
};

type RelationshipTone = 'found' | 'not-found' | 'not-evaluated';

const relationshipIcons = {
  found: { tone: 'supported', symbol: '✓' },
  'not-found': { tone: 'refuted', symbol: '×' },
  'not-evaluated': { tone: 'insufficient', symbol: '?' },
};

const relationshipInterpretation: Record<RelationshipTone, string> = {
  found:
    'At least one input helped explain the outcome in the fitted historical data. See Statistical context for each input’s result.',
  'not-found':
    'The fit retained none of the tested inputs. A different model or historical period could yield a different finding.',
  'not-evaluated':
    'There is no completed model fit for this relationship. The claim badges still show the individual factual checks.',
};

function relationshipStatus(assessment?: RelationshipAssessment): {
  label: string;
  tone: RelationshipTone;
  summary?: string;
} {
  if (!assessment)
    return { label: 'Factual gate unavailable', tone: 'not-evaluated' };
  if (assessment.gate !== 'passed')
    return { label: gates[assessment.gate], tone: 'not-evaluated' };

  if (assessment.ere_status === 'completed') {
    const fitted = assessment.ere_model?.response.result;
    if (fitted) {
      const total = fitted.explanatory.length;
      const retained = fitted.explanatory.filter(
        (input) => input.relevant,
      ).length;
      if (total > 1)
        return {
          label: retained
            ? 'Historical pattern found'
            : 'No pattern found in this fit',
          tone: retained > 0 ? 'found' : 'not-found',
          summary: `${retained} of ${total} inputs retained.`,
        };
    }
    const retained =
      fitted?.explanatory[0]?.relevant ??
      assessment.ere_live?.response.result?.claim_predictor_retained ??
      assessment.ere_response?.result?.predictor_retained;
    if (typeof retained === 'boolean')
      return {
        label: retained
          ? 'Historical pattern found'
          : 'No pattern found in this fit',
        tone: retained ? 'found' : 'not-found',
      };
  }

  const availability = {
    completed: 'Model unavailable',
    unavailable: 'Model unavailable',
    blocked: 'Model not run',
    unsupported: 'Model not supported',
    error: 'Model could not complete',
  };
  return { label: availability[assessment.ere_status], tone: 'not-evaluated' };
}

function RelationshipCard({
  link,
  assessment,
}: {
  link: Link;
  assessment?: RelationshipAssessment;
}) {
  const contrast = link.relation === 'contrast';
  const conditional = link.relation === 'conditional';
  const alternative = link.premise_combination === 'any_of';
  const denied = link.polarity === 'negative';
  const relation = relationLabels[link.relation];
  const label = !denied
    ? relation
    : link.relation === 'asserted_inference'
      ? 'Denied inference'
      : 'Denied ' + relation.toLowerCase();
  const status = relationshipStatus(assessment);
  const tooltipDetail =
    status.tone === 'not-evaluated'
      ? undefined
      : [status.summary, 'No causation implied.'].filter(Boolean).join(' ');
  const operator = contrast
    ? denied
      ? 'Not in contrast with'
      : 'vs'
    : denied
      ? 'Does not imply'
      : conditional
        ? 'Then'
        : 'Therefore';
  const claimAnchor = (id: string) => (
    <a
      className="argument-link-claim"
      href={'#claim-card-' + encodeURIComponent(id)}
    >
      {id}
    </a>
  );
  return (
    <article
      className="argument-relationship-card"
      aria-label={label + ' ' + link.id}
    >
      <h3 className="sr-only">{label}</h3>
      <div className="argument-link-route">
        {conditional && !denied && (
          <span className="argument-link-join">If</span>
        )}{' '}
        <span className="argument-link-premises">
          {link.premise_ids.map((id, index) => (
            <span className="argument-link-premise" key={id}>
              {index > 0 && (
                <span className="argument-link-join">
                  {alternative ? 'or' : 'and'}
                </span>
              )}{' '}
              {claimAnchor(id)}{' '}
            </span>
          ))}
        </span>{' '}
        <span className="argument-link-operator">{operator}</span>{' '}
        {claimAnchor(link.conclusion_id)}
      </div>
      <div className="argument-relationship-status">
        <VerdictIcon
          label={status.label}
          detail={tooltipDetail}
          {...relationshipIcons[status.tone]}
        />
        <ReviewInfo
          label="Relationship details"
          title={'Relationship ' + link.id}
          iconOnly
        >
          <p>{relationshipInterpretation[status.tone]}</p>
          {assessment && (
            <p>
              <strong>{gates[assessment.gate]}.</strong> {assessment.reason}
            </p>
          )}
          {link.connective && (
            <p>The argument uses “{link.connective.text}”.</p>
          )}
          {link.inference_kind !== 'unspecified' && (
            <p>
              The speaker {denied ? 'denies' : 'states'} a {link.inference_kind}{' '}
              inference.
            </p>
          )}
          {link.premise_ids.length > 1 && (
            <p>
              {alternative
                ? 'The speaker offered these premises as alternatives.'
                : 'The speaker used these premises together.'}
            </p>
          )}
          {assessment?.ere_status !== 'completed' &&
            assessment?.ere_message && <p>{assessment.ere_message}</p>}
          {status.tone !== 'not-evaluated' && (
            <p>
              Establishing causation or validating the stated inference would
              require separate evidence.
            </p>
          )}
          {!assessment && (
            <p>The factual checks for this relationship are unavailable.</p>
          )}
        </ReviewInfo>
      </div>
    </article>
  );
}

export default function ArgumentDecomposition({
  statements,
  links,
  results,
  executions,
  assessments,
  preparedChecks,
  onEvidence,
}: {
  statements: Statement[];
  links: Link[];
  results: ReadonlyMap<string, ClaimResult>;
  executions: ReadonlyMap<string, StatementExecution>;
  assessments: RelationshipAssessment[];
  preparedChecks?: Record<string, PreparedCheckDisplay>;
  onEvidence: (id: string) => void;
}) {
  if (!statements.length) return null;

  const assessmentByLink = new Map(
    assessments.map((item) => [item.link_id, item]),
  );
  const claimResults = [...results.values()];
  const claimCard = (statement: Statement) => (
    <ClaimCard
      key={statement.id}
      statement={statement}
      result={results.get(statement.id)}
      execution={executions.get(statement.id)}
      prepared={preparedChecks?.[statement.id]}
      onEvidence={onEvidence}
    />
  );
  const relationship = (link: Link) => (
    <RelationshipCard link={link} assessment={assessmentByLink.get(link.id)} />
  );
  const statisticalContext = (link: Link) => {
    const assessment = assessmentByLink.get(link.id);
    return assessment ? (
      <ERERelationshipEvidence
        assessment={assessment}
        claimResults={claimResults}
        compact
      />
    ) : null;
  };

  if (
    statements.length === 2 &&
    links.length === 1 &&
    links[0].premise_ids.length === 1
  ) {
    const [first, second] = statements;
    const [link] = links;
    return (
      <section
        className="argument-claims argument-claims-pair"
        aria-label="Claim review"
      >
        {claimCard(first)}
        <div className="argument-relationships argument-pair-relationship">
          {relationship(link)}
        </div>
        {claimCard(second)}
        {assessmentByLink.has(link.id) && (
          <span className="argument-context-rail" aria-hidden="true" />
        )}
        {statisticalContext(link)}
      </section>
    );
  }

  return (
    <>
      <section
        className="argument-claims"
        data-card-count={statements.length <= 2 ? statements.length : 'many'}
        aria-label="Claim review"
      >
        {statements.map(claimCard)}
      </section>
      {links.length > 0 && (
        <section
          className="argument-relationships argument-relationship-list"
          aria-label="Relationships between claims"
        >
          {links.map((link) => (
            <div className="argument-relationship-group" key={link.id}>
              {relationship(link)}
              {statisticalContext(link)}
            </div>
          ))}
        </section>
      )}
    </>
  );
}
