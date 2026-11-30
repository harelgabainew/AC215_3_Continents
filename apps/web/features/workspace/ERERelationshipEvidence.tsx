import type {
  EREHistoricalFit,
  RelationshipAssessment,
} from '@/api/generated/analysis_response';
import StatusBadge from '@/features/input/StatusBadge';

/** Claim results carry the FRED title of each grounded series. */
type ClaimResultLike = {
  selected_series?: { series_id: string; title: string } | null;
};

const HOW_IT_WORKS =
  'One regression explains the conclusion’s series from its own recent values, recent values of every premise series together and several other economic indicators, over the whole period shown rather than only the dates in the claim. Each series is first put in a stable form (its level or its change). An indicator is kept only if it improves the model by more than a penalty for the extra terms (BIC). “Pattern found” means that premise series was kept. Its direction is the long-run effect: the sum of its lag coefficients, adjusted for the conclusion series’ own lags. This is a fit to past data, not a forecast test or proof of cause.';

const PLAIN_REASON: Record<string, string> = {
  missing_data:
    'A month is missing from the published data, and gaps are never filled in.',
  singular_design:
    'A premise series moves in step with another series in the model, so their contributions cannot be separated.',
  too_many_predictors:
    'Statistical context fits at most three premise series at once.',
};

const listed = (names: string[]) =>
  names.length <= 2
    ? names.join(' and ')
    : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`;

const monthYear = (iso: string) =>
  new Date(`${iso.slice(0, 10)}T00:00:00Z`).toLocaleDateString('en-US', {
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  });

/**
 * The plain-language answer shown by default. A relevant series is reported as
 * a pattern in past data: never as causation, a forecast or a significance test.
 */
function Verdict({
  predictors,
  target,
  frequency,
  lags,
  start,
  end,
}: {
  predictors: {
    name: string;
    relevant: boolean;
    direction: 'positive' | 'negative' | null;
  }[];
  target: string;
  frequency: 'monthly' | 'quarterly' | 'annual';
  lags: number;
  start: string;
  end: string;
}) {
  const unit = { monthly: 'month', quarterly: 'quarter', annual: 'year' }[
    frequency
  ];
  const window =
    lags === 1 ? `the previous ${unit}` : `the previous ${lags} ${unit}s`;
  const period = `${monthYear(start)}–${monthYear(end)} (${frequency} data)`;
  const anyKept = predictors.some((p) => p.relevant);
  const anyDropped = predictors.some((p) => !p.relevant);
  const [only] = predictors;
  const finding = (p: (typeof predictors)[number]) =>
    !p.relevant
      ? `Past values of ${p.name} added no clear explanatory value for ${target}.`
      : p.direction
        ? `Past values of ${p.name} helped explain ${target}, with a ${p.direction} long-run relationship.`
        : `Past values of ${p.name} helped explain ${target}; no long-run direction could be determined.`;
  return (
    <>
      {predictors.map((predictor) => (
        <p className="ere-verdict" key={predictor.name}>
          <span className={`fact-pill${predictor.relevant ? ' is-ok' : ''}`}>
            {predictor.relevant ? 'Pattern found' : 'No pattern found'}
          </span>
          <strong>{finding(predictor)}</strong>
        </p>
      ))}
      {predictors.length === 1 ? (
        <p>
          Over {period}, adding {window} of {only.name}{' '}
          {only.relevant ? 'improved' : 'did not improve'} a model of {target}{' '}
          enough to be kept, after considering the recent values of {target}{' '}
          itself and other economic indicators.
        </p>
      ) : (
        <p>
          Over {period}, {listed(predictors.map((p) => p.name))} entered one
          model of {target} together, each with {window}, alongside the recent
          values of {target} itself and other economic indicators. Each was kept
          only if it improved that model enough.
        </p>
      )}
      <p className="small-label">
        {anyKept &&
          'This is a pattern in past data, not proof that one causes the other, and it does not test the specific dates in the claim.'}
        {anyKept && anyDropped && ' '}
        {anyDropped &&
          'This does not show that there is no link; this test found no added value.'}
      </p>
    </>
  );
}

function HistoricalEvidence({
  fit,
  name,
}: {
  fit: EREHistoricalFit;
  name: (seriesId: string) => string;
}) {
  const observation = (
    { MS: 'monthly', QS: 'quarterly', YS: 'annual' } as const
  )[fit.sample.frequency];
  const effects = fit.explanatory.filter(
    (item) => item.long_run_effect != null,
  );
  return (
    <>
      <Verdict
        predictors={fit.explanatory.map((item) => ({
          name: name(item.series_id),
          relevant: item.relevant,
          direction: item.direction ?? null,
        }))}
        target={name(fit.equation.target.series_id)}
        frequency={observation}
        lags={fit.equation.terms[0].coefficients.length}
        start={fit.sample.start}
        end={fit.sample.end}
      />
      <details className="live-disclosure ere-details">
        <summary>Model details</summary>
        <dl>
          <dt>Final model</dt>
          <dd>
            <code className="ere-equation">{fit.equation.text}</code>
          </dd>
          {effects.length > 0 && (
            <>
              <dt>Long-run effect</dt>
              <dd>
                {effects
                  .map(
                    (item) =>
                      `${item.series_id}: ${Number(item.long_run_effect).toPrecision(3)}`,
                  )
                  .join('; ')}
              </dd>
            </>
          )}
          <dt>Fitted data</dt>
          <dd>
            Fitted on demand: {fit.sample.start} to {fit.sample.end} ·{' '}
            {fit.sample.observations} {observation} observations
          </dd>
          <dt>Data vintage</dt>
          <dd>{fit.data_vintage}</dd>
        </dl>
        <p className="small-label">
          This is in-sample model selection across the fitted history: models
          were compared by BIC on the same observations. Neither a kept series
          nor its direction is a significance test, and this does not establish
          causation.
        </p>
      </details>
    </>
  );
}

/** The diagnostic is statistical context, separate from each claim's factual result. */
export default function ERERelationshipEvidence({
  assessment,
  claimResults = [],
}: {
  assessment: RelationshipAssessment;
  claimResults?: ReadonlyArray<ClaimResultLike>;
}) {
  const fit = assessment.ere_live?.response.result;
  const status = assessment.ere_status;
  const titles = new Map(
    claimResults.flatMap((r) =>
      r.selected_series
        ? [[r.selected_series.series_id, r.selected_series.title] as const]
        : [],
    ),
  );
  const name = (seriesId: string) => titles.get(seriesId) ?? seriesId;
  const fallback = {
    blocked: 'Required factual or extraction checks prevent this assessment.',
    unsupported:
      'This relationship is outside the supported statistical analysis.',
    unavailable: 'Statistical analysis is unavailable for this request.',
    error:
      'Statistical analysis could not be completed. The factual checks remain available.',
    completed: '',
  }[status];
  const completed = status === 'completed' && fit;
  return (
    <section
      className="ere-context"
      aria-label={`Statistical context for ${assessment.link_id}`}
    >
      <div className="ere-head">
        <h4>Statistical context</h4>
        {completed && (
          <span className="ere-help">
            <StatusBadge label="How this works" detail={HOW_IT_WORKS} />
          </span>
        )}
      </div>
      {status === 'completed' && fit ? (
        <HistoricalEvidence fit={fit} name={name} />
      ) : (
        <>
          <p className="ere-verdict">
            <span className="fact-pill">Not tested</span>
            <span>
              <strong>
                {status === 'blocked'
                  ? 'Not run'
                  : status === 'unsupported'
                    ? 'Not supported'
                    : status === 'error'
                      ? 'Could not complete'
                      : 'Unavailable'}
                .
              </strong>{' '}
              {(assessment.ere_code && PLAIN_REASON[assessment.ere_code]) ||
                assessment.ere_message ||
                fallback}
            </span>
          </p>
          <p className="small-label">
            Each claim keeps its own factual result. No statistical or causal
            conclusion is available for this relationship.
          </p>
        </>
      )}
    </section>
  );
}
