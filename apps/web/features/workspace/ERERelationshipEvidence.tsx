import EREModelEvidence from './EREModelEvidence';
import EREModelSummary from './EREModelSummary';
import type {
  EREHistoricalFit,
  RelationshipAssessment,
  EREMetric,
} from '@/api/generated/analysis_response';
import StatusBadge from '@/features/input/StatusBadge';
import ReviewInfo from '@/features/evidence/ReviewInfo';

/** Claim results carry the FRED title of each grounded series. */
type ClaimResultLike = {
  selected_series?: { series_id: string; title: string } | null;
};

const HOW_IT_WORKS =
  'A regression explains the second series from its own recent values, recent values of the first series and several other economic indicators, over the whole period shown rather than only the dates in the claim. Each series is first put in a stable form (its level or its change). An indicator is kept only if it improves the model by more than a penalty for the extra terms (BIC). “Pattern found” means the first series was kept. This is a fit to past data, not a forecast test or proof of cause.';
const MODEL_HOW_IT_WORKS =
  'The regression uses recent values of the target, the proposed indicators and other economic controls over the fitted history. It tests levels and percentage changes, then selects lagged inputs using BIC. A signed long-run estimate is reported only when the fitted dynamics satisfy the stability checks. Retention does not establish significance, correlation or cause.';

const PLAIN_REASON: Partial<Record<string, string>> = {
  missing_data:
    'The published data are missing an observation required by the model.',
  singular_design:
    'Some inputs move too closely together for the model to estimate their separate contributions.',
};

function metricLabel(metric: EREMetric) {
  const transformation = {
    level: 'observed level',
    monthly_percentage_change: 'percentage change from the previous month',
    yoy: 'year-over-year percentage change',
  }[metric.transform];
  return `${metric.series_id} — ${transformation}`;
}

const monthYear = (iso: string) =>
  new Date(`${iso.slice(0, 10)}T00:00:00Z`).toLocaleDateString('en-US', {
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  });

/**
 * The plain-language answer shown by default. "Retained" is reported as a
 * pattern in past data: never as causation, a forecast or a significance test.
 */
function Verdict({
  retained,
  predictor,
  predictorId,
  target,
  frequency,
  lags,
  start,
  end,
  observations,
  compact,
}: {
  retained: boolean;
  predictor: string;
  predictorId: string;
  target: string;
  frequency: 'monthly' | 'quarterly' | 'annual';
  lags: number;
  start: string;
  end: string;
  observations: number;
  compact: boolean;
}) {
  if (compact)
    return (
      <EREModelSummary
        outcome={target}
        frequency={frequency}
        sample={{ start, end, observations }}
        inputs={[{ seriesId: predictorId, name: predictor, retained }]}
      />
    );
  const unit = { monthly: 'month', quarterly: 'quarter', annual: 'year' }[
    frequency
  ];
  const window =
    lags === 1 ? `the previous ${unit}` : `the previous ${lags} ${unit}s`;
  return (
    <>
      <p className="ere-verdict">
        <span className={`fact-pill${retained ? ' is-ok' : ''}`}>
          {retained ? 'Pattern found' : 'No pattern found'}
        </span>
        <strong>
          {retained
            ? `Past values of ${predictor} helped explain ${target}.`
            : `Past values of ${predictor} added no clear explanatory value for ${target}.`}
        </strong>
      </p>
      <p>
        Over {monthYear(start)}–{monthYear(end)} ({frequency} data), adding{' '}
        {window} of {predictor} {retained ? 'improved' : 'did not improve'} a
        model of {target} enough to be kept, after considering the recent values
        of {target} itself and other economic indicators.
      </p>
      <p className="small-label">
        {retained
          ? 'This is a pattern in past data, not proof that one causes the other, and it does not test the specific dates in the claim.'
          : 'This does not show that there is no link; this test found no added value.'}
      </p>
    </>
  );
}

function HistoricalEvidence({
  fit,
  name,
  compact,
}: {
  fit: EREHistoricalFit;
  name: (seriesId: string) => string;
  compact: boolean;
}) {
  const { observation, lagUnit } = {
    MS: { observation: 'monthly', lagUnit: 'month' },
    QS: { observation: 'quarterly', lagUnit: 'quarter' },
    YS: { observation: 'annual', lagUnit: 'year' },
  }[fit.frequency] as {
    observation: 'monthly' | 'quarterly' | 'annual';
    lagUnit: string;
  };
  const [target, predictor, ...controls] = fit.variables;
  const retained = new Set<string>(fit.retained_predictors);
  const describe = (series: (typeof fit.variables)[number]) => {
    const transform = fit.adf.find(
      (row) => row.variable === series.variable,
    )?.transformation;
    return `${series.series_id} (${transform === 'level' ? 'level' : 'change from previous period (%)'})`;
  };
  return (
    <>
      <Verdict
        compact={compact}
        retained={fit.claim_predictor_retained}
        predictor={name(predictor.series_id)}
        predictorId={predictor.series_id}
        target={name(target.series_id)}
        frequency={observation}
        lags={fit.selected_lags}
        start={fit.sample.start}
        end={fit.sample.end}
        observations={fit.sample.nobs}
      />
      <details className="live-disclosure ere-details">
        <summary>Model details</summary>
        <dl>
          <dt>Model result</dt>
          <dd>
            Predictor{' '}
            {fit.claim_predictor_retained ? 'retained' : 'not retained'} in this
            model.
          </dd>
          <dt>Fitted data</dt>
          <dd>
            Fitted on demand: {fit.sample.start} to {fit.sample.end} ·{' '}
            {fit.sample.nobs} {observation} observations
          </dd>
          <dt>Predictor</dt>
          <dd>{describe(predictor)}</dd>
          <dt>Target</dt>
          <dd>{describe(target)}</dd>
          <dt>Selected lags</dt>
          <dd>
            {fit.selected_lags} {lagUnit}
            {fit.selected_lags === 1 ? '' : 's'}
          </dd>
          <dt>Data vintage</dt>
          <dd>{fit.data_vintage}</dd>
          <dt>Method version</dt>
          <dd>{fit.method_version}</dd>
        </dl>
        {controls.length > 0 && (
          <>
            <h5>Control variables considered</h5>
            <ul>
              {controls.map((control) => (
                <li key={control.variable}>
                  {describe(control)} ·{' '}
                  {retained.has(control.variable) ? 'retained' : 'removed'}
                </li>
              ))}
            </ul>
          </>
        )}
        <p className="small-label">
          This is in-sample model selection across the fitted history: models
          were compared by BIC on the same observations. Retention is not a
          significance test, and it does not establish causation or effect
          direction.
        </p>
      </details>
    </>
  );
}

/** The diagnostic is statistical context, separate from each claim's factual result. */
export default function ERERelationshipEvidence({
  assessment,
  claimResults = [],
  compact = false,
}: {
  assessment: RelationshipAssessment;
  claimResults?: ReadonlyArray<ClaimResultLike>;
  compact?: boolean;
}) {
  const result = assessment.ere_response?.result;
  const fit = assessment.ere_live?.response.result;
  const modelFit = assessment.ere_model?.response.result;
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
  const completed = status === 'completed' && (fit || result || modelFit);
  const statusLabel = {
    blocked: 'Not run',
    unsupported: 'Not supported',
    error: 'Could not complete',
    unavailable: 'Unavailable',
    completed: 'Unavailable',
  }[status];
  const compactStatus = {
    blocked:
      'The model skipped this relationship because it did not pass the required checks.',
    unsupported:
      'This relationship is outside what the historical model can test.',
    error: 'The historical model could not complete the fit.',
    unavailable: 'The historical model was unavailable for this request.',
    completed: 'No completed model result is available for this relationship.',
  }[status];
  const plainReason = assessment.ere_code && PLAIN_REASON[assessment.ere_code];
  const reason = plainReason || assessment.ere_message || fallback;
  const needsSeriesClarification =
    status === 'unsupported' && assessment.ere_code === 'ambiguous_series';
  return (
    <section
      className={compact ? 'ere-context ere-context-compact' : 'ere-context'}
      aria-label={`Statistical context for ${assessment.link_id}`}
    >
      <div className="ere-head">
        <h4>Statistical context</h4>
        {compact ? (
          <ReviewInfo
            label={completed ? 'How this works' : 'Status details'}
            title={'Statistical context for ' + assessment.link_id}
          >
            {completed ? (
              <>
                <p>{modelFit ? MODEL_HOW_IT_WORKS : HOW_IT_WORKS}</p>
                <p>
                  The model uses all observations in the displayed period.
                  Causation requires separate evidence. An input left out of
                  this fit may still be related to the outcome.
                </p>
              </>
            ) : (
              <>
                <p>{status === 'blocked' ? assessment.reason : reason}</p>
                <p>Each claim keeps its own factual result.</p>
              </>
            )}
          </ReviewInfo>
        ) : (
          completed && (
            <span className="ere-help">
              <StatusBadge
                label="How this works"
                detail={modelFit ? MODEL_HOW_IT_WORKS : HOW_IT_WORKS}
              />
            </span>
          )
        )}
      </div>
      {status === 'completed' && modelFit ? (
        <EREModelEvidence fit={modelFit} name={name} compact={compact} />
      ) : status === 'completed' && fit ? (
        <HistoricalEvidence fit={fit} name={name} compact={compact} />
      ) : status === 'completed' && result ? (
        <>
          <Verdict
            compact={compact}
            retained={result.predictor_retained}
            predictor={name(result.predictor.series_id)}
            predictorId={result.predictor.series_id}
            target={name(result.target.series_id)}
            frequency="monthly"
            lags={result.selected_lags}
            start={result.sample.start}
            end={result.sample.end}
            observations={result.sample.nobs}
          />
          <details className="live-disclosure ere-details">
            <summary>Model details</summary>
            <dl>
              <dt>Model result</dt>
              <dd>
                Predictor{' '}
                {result.predictor_retained ? 'retained' : 'not retained'} in
                this model.
              </dd>
              <dt>Predictor</dt>
              <dd>{metricLabel(result.predictor)}</dd>
              <dt>Target</dt>
              <dd>{metricLabel(result.target)}</dd>
              <dt>Claim window</dt>
              <dd>
                {assessment.ere_request?.claim_window.start} to{' '}
                {assessment.ere_request?.claim_window.end}
              </dd>
              <dt>Fitted data window</dt>
              <dd>
                {result.sample.start} to {result.sample.end} ·{' '}
                {result.sample.nobs} monthly observations
              </dd>
              <dt>Data vintage</dt>
              <dd>{result.data_vintage}</dd>
              <dt>Selected lags</dt>
              <dd>{result.selected_lags} months</dd>
              <dt>Final BIC</dt>
              <dd>{result.bic}</dd>
              <dt>Evaluation</dt>
              <dd>In sample; no held-out forecast evaluation</dd>
            </dl>
            <h5>Control variables considered</h5>
            {result.controls.length ? (
              <ul>
                {result.controls.map((control) => (
                  <li key={control.variable}>
                    {metricLabel(control.metric)} ·{' '}
                    {result.retained_predictors.includes(control.variable)
                      ? 'retained'
                      : 'removed'}
                  </li>
                ))}
              </ul>
            ) : (
              <p>No additional control variables.</p>
            )}
            <h5>Model selection history</h5>
            <p className="small-label">
              Lower BIC was preferred among candidate models fitted to the same
              observations. Retention does not establish causation or the
              direction of an effect.
            </p>
            <ol>
              {result.selection_history.map((item, index) => (
                <li key={`${index}-${item.removed}`}>
                  {index === 0
                    ? 'Full candidate model'
                    : `Removed ${item.removed.replaceAll('_', ' ')}`}{' '}
                  · BIC {item.bic} · {item.nobs} observations
                </li>
              ))}
            </ol>
            <h5>Limitations</h5>
            <p className="small-label">
              This is an in-sample model-selection result from a frozen report,
              not a test of whether the argument is true. Context only.
              Causation is not established; effect direction and forecast
              uncertainty are not assessed.
            </p>
            <ul>
              {result.limitations.map((item, index) => (
                <li key={index}>{item}</li>
              ))}
            </ul>
            <h5>Reproducibility</h5>
            <dl className="ere-provenance">
              <dt>Profile</dt>
              <dd>{result.profile_id}</dd>
              <dt>Method version</dt>
              <dd>{result.method_version}</dd>
              <dt>Run ID</dt>
              <dd>{result.run_id}</dd>
              <dt>Data snapshot</dt>
              <dd>{result.snapshot_id}</dd>
              <dt>Report SHA-256</dt>
              <dd>{result.report_sha256}</dd>
            </dl>
          </details>
        </>
      ) : compact ? (
        <div className="ere-model-summary">
          <div className="ere-model-result" data-tone="not-evaluated">
            <p className="ere-model-takeaway">
              {needsSeriesClarification
                ? 'Clarify the data series to run the model.'
                : plainReason
                  ? 'The model could not fit these data.'
                  : compactStatus}
            </p>
            {(needsSeriesClarification || plainReason) && <p>{reason}</p>}
          </div>
        </div>
      ) : (
        <>
          <p className="ere-verdict">
            <span className="fact-pill">Not tested</span>
            <span>
              <strong>{statusLabel}.</strong> {reason}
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
