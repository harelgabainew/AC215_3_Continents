import type {
  EREHistoricalFit,
  RelationshipAssessment,
  EREMetric,
} from '@/api/generated/analysis_response';

function metricLabel(metric: EREMetric) {
  const transformation = {
    level: 'observed level',
    monthly_percentage_change: 'percentage change from the previous month',
    yoy: 'year-over-year percentage change',
  }[metric.transform];
  return `${metric.series_id} — ${transformation}`;
}

function HistoricalEvidence({ fit }: { fit: EREHistoricalFit }) {
  const { observation, lagUnit } = {
    MS: { observation: 'monthly', lagUnit: 'month' },
    QS: { observation: 'quarterly', lagUnit: 'quarter' },
    YS: { observation: 'annual', lagUnit: 'year' },
  }[fit.frequency];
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
      <p className="ere-conclusion">
        <strong>
          Predictor {fit.claim_predictor_retained ? 'retained' : 'not retained'}{' '}
          in this model.
        </strong>
      </p>
      <p>
        Fitted on demand: {fit.sample.start} to {fit.sample.end} ·{' '}
        {fit.sample.nobs} {observation} observations.
      </p>
      <p className="small-label">
        This is in-sample model selection across the fitted history. It does not
        establish causation, effect direction, or what happened during the dates
        cited in the claim.
      </p>
      <details className="live-disclosure ere-details">
        <summary>Inspect statistical evidence and limitations</summary>
        <dl>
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
          The model preferred lower BIC when comparing candidate models on the
          same observations. Retention is not a significance test.
        </p>
      </details>
    </>
  );
}

/** The diagnostic is statistical context, separate from each claim's factual result. */
export default function ERERelationshipEvidence({
  assessment,
}: {
  assessment: RelationshipAssessment;
}) {
  const result = assessment.ere_response?.result;
  const fit = assessment.ere_live?.response.result;
  const status = assessment.ere_status;
  const fallback = {
    blocked: 'Required factual or extraction checks prevent this assessment.',
    unsupported:
      'This relationship is outside the supported statistical analysis.',
    unavailable: 'Statistical analysis is unavailable for this request.',
    error:
      'Statistical analysis could not be completed. The factual checks remain available.',
    completed: '',
  }[status];
  return (
    <section
      className="ere-context"
      aria-label={`Statistical context for ${assessment.link_id}`}
    >
      <h4>Statistical context</h4>
      {status === 'completed' && fit ? (
        <HistoricalEvidence fit={fit} />
      ) : status === 'completed' && result ? (
        <>
          <p className="ere-conclusion">
            <strong>
              Predictor{' '}
              {result.predictor_retained ? 'retained' : 'not retained'} in this
              model.
            </strong>
          </p>
          <p>
            {result.predictor_retained
              ? 'The fitted model kept the predictor when comparing the candidate models.'
              : 'The fitted model removed the predictor when comparing the candidate models.'}{' '}
            This is an in-sample model-selection result, not a test of whether
            the argument is true.
          </p>
          <p className="small-label">
            Context only. Causation is not established; effect direction and
            forecast uncertainty are not assessed.
          </p>
          <details className="live-disclosure ere-details">
            <summary>Inspect statistical evidence and limitations</summary>
            <dl>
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
      ) : (
        <>
          <p>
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
            {assessment.ere_message || fallback}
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
