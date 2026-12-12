import type { ReactNode } from 'react';
import {
  ArrowDownRight,
  ArrowDownUp,
  ArrowUpRight,
  CalendarDays,
  Check,
  ChevronDown,
  Minus,
  X,
} from 'lucide-react';
import EREFlowConnections from './EREFlowConnections';

type ModelVariable = {
  name: string;
  measure?: string;
  /** Whether the model uses the series' level or its change between periods. */
  kind?: 'level' | 'change';
};

export type ModelInput = ModelVariable & {
  seriesId: string;
  retained: boolean;
  direction?: 'positive' | 'negative' | null;
  zero?: boolean;
};

type Frequency = 'monthly' | 'quarterly' | 'annual';
const periodUnit = {
  monthly: 'months',
  quarterly: 'quarters',
  annual: 'years',
};

/** Two arrows rising together: the output moved with the input. */
export function SameDirection({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="m3 8 4-4 4 4M7 4v16m6-12 4-4 4 4m-4-4v16" />
    </svg>
  );
}

type Status = 'positive' | 'negative' | 'zero' | 'unknown' | 'omitted';

/** What the link between an input and the output says. */
const VERDICTS = {
  positive: {
    icon: SameDirection,
    said: 'Helped explain',
    how: 'same direction',
  },
  negative: {
    icon: ArrowDownUp,
    said: 'Helped explain',
    how: 'opposite direction',
  },
  zero: { icon: Minus, said: 'Helped explain', how: 'zero long-run estimate' },
  unknown: {
    icon: Check,
    said: 'Helped explain',
    how: 'direction unavailable',
  },
  omitted: { icon: X, said: 'Did not help explain', how: 'left out' },
};

function statusOf(input: ModelInput): Status {
  if (!input.retained) return 'omitted';
  return input.direction ?? (input.zero ? 'zero' : 'unknown');
}

/**
 * Inputs enter the model only at earlier periods, and a direction is the sign
 * of their summed long-run effect: hence "over the following periods, on
 * balance". A lone input has room to say so under its link.
 */
function explanation(status: Status, frequency: Frequency) {
  if (status === 'positive' || status === 'negative')
    return [
      VERDICTS[status].how,
      `over the following ${periodUnit[frequency]}, on balance`,
    ];
  if (status === 'omitted')
    return [
      'its past values did not improve the fit;',
      'another model or period could still find a link',
    ];
  return [VERDICTS[status].how];
}

/** "grew faster" for a change, "was higher" for a level. */
function moved(variable: ModelVariable) {
  return variable.kind === 'level' ? 'was higher' : 'grew faster';
}
function followed(variable: ModelVariable, up: boolean) {
  if (variable.kind === 'level')
    return up ? 'tended to be higher' : 'tended to be lower';
  return up ? 'tended to grow faster' : 'tended to grow more slowly';
}

function Movement({ up, children }: { up: boolean; children: ReactNode }) {
  const Arrow = up ? ArrowUpRight : ArrowDownRight;
  return (
    <span className="ere-flow-move">
      <span className="ere-flow-arrow" aria-hidden="true">
        <Arrow size={15} strokeWidth={2.4} />
      </span>
      {children}
    </span>
  );
}

/** Kept controls are held fixed; the rest were left out of the fit. */
function controlsLabel(controls: ModelInput[]) {
  const kept = controls.filter((control) => control.retained).length;
  const left = controls.length - kept;
  const inputs = (count: number) => (count === 1 ? 'input' : 'inputs');
  if (!kept) return `${left} other ${inputs(left)} left out`;
  return `${kept} other ${inputs(kept)} held fixed${left ? `, ${left} left out` : ''}`;
}

const CONTROL_LABELS = {
  positive: 'same direction',
  negative: 'opposite direction',
  zero: 'zero estimate',
  unknown: 'direction unavailable',
  omitted: 'left out',
};

export default function EREModelSummary({
  outcome,
  inputs,
  controls = [],
  frequency,
  sample,
  details,
}: {
  outcome: ModelVariable;
  inputs: ModelInput[];
  controls?: ModelInput[];
  frequency: Frequency;
  sample: { start: string; end: string; observations: number };
  /** Model details, shown at the end of the footer line. */
  details?: ReactNode;
}) {
  const period = new Intl.DateTimeFormat('en-US', {
    ...(frequency !== 'annual' && { month: 'short' }),
    year: 'numeric',
    timeZone: 'UTC',
  });
  const single = inputs.length === 1;
  // One kept input with a sign reads as a sentence across the two cards.
  const lead = single && inputs[0].retained ? inputs[0].direction : null;
  const held = Math.min(
    controls.filter((control) => control.retained).length,
    6,
  );
  return (
    <div className="ere-model-summary">
      <figure
        className="ere-flow"
        aria-label="Historical model flow"
        data-single={single || undefined}
      >
        <div className="ere-flow-body">
          <EREFlowConnections />
          <ul className="ere-flow-inputs" aria-label="Claim inputs">
            {inputs.map((input) => {
              const status = statusOf(input);
              const { icon: Icon, said, how } = VERDICTS[status];
              const lines = single ? explanation(status, frequency) : [how];
              return (
                <li
                  key={input.seriesId}
                  className="ere-flow-input"
                  data-status={status}
                >
                  <div className="ere-flow-node">
                    {single && (
                      <span className="ere-flow-role">Claim input</span>
                    )}
                    <strong className="ere-flow-name">{input.name}</strong>
                    {lead && <Movement up>When it {moved(input)}</Movement>}
                    {input.measure && (
                      <span className="ere-flow-measure">{input.measure}</span>
                    )}
                  </div>
                  <div className="ere-flow-link">
                    <span className="ere-flow-wire" aria-hidden="true" />
                    <strong className="ere-flow-said">{said}</strong>
                    <span className="ere-flow-badge" aria-hidden="true">
                      <Icon size={single ? 19 : 14} />
                    </span>
                    <span className="ere-flow-how">
                      {lines.map((line) => (
                        <span key={line}>{line}</span>
                      ))}
                    </span>
                  </div>
                </li>
              );
            })}
          </ul>
          <div className="ere-flow-end">
            <div className="ere-flow-outcome">
              <span className="ere-flow-role">Output</span>
              <strong className="ere-flow-name">{outcome.name}</strong>
              {lead && (
                <Movement up={lead === 'positive'}>
                  it {followed(outcome, lead === 'positive')}
                </Movement>
              )}
              {outcome.measure && (
                <span className="ere-flow-measure">{outcome.measure}</span>
              )}
            </div>
            {controls.length > 0 && (
              <details className="ere-flow-controls">
                <summary>
                  {held > 0 && (
                    <span className="ere-flow-stubs" aria-hidden="true">
                      {Array.from({ length: held }, (_, index) => (
                        <span key={index} className="ere-flow-stub" />
                      ))}
                    </span>
                  )}
                  <span>
                    {controlsLabel(controls)}
                    {/* Keeps the chevron with the last word. */}
                    {'\u00a0'}
                    <ChevronDown size={15} aria-hidden="true" />
                  </span>
                </summary>
                <ul className="ere-flow-others" aria-label="Other model inputs">
                  {controls.map((control) => {
                    const status = statusOf(control);
                    return (
                      <li key={control.seriesId} data-status={status}>
                        <strong>{control.name}</strong>
                        <span>
                          {[control.measure, CONTROL_LABELS[status]]
                            .filter(Boolean)
                            .join(' · ')}
                        </span>
                      </li>
                    );
                  })}
                </ul>
              </details>
            )}
          </div>
        </div>
      </figure>
      <div className="ere-model-foot">
        <p className="ere-model-scope">
          <CalendarDays size={14} aria-hidden="true" />
          <span>
            {sample.observations.toLocaleString('en-US')} {frequency}{' '}
            observations,{' '}
            {period.formatRange(new Date(sample.start), new Date(sample.end))} ·
            in-sample fit · association, not causation
          </span>
        </p>
        {details}
      </div>
    </div>
  );
}
