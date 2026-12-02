import type {
  EREExplanatory,
  EREModelFit,
  ERESeries,
} from '@/api/generated/analysis_response';
import EREModelSummary from './EREModelSummary';

const transforms = {
  level: 'observed level',
  monthly_percentage_change: 'monthly change (%)',
  period_percentage_change: 'change from previous period (%)',
};

function describeLongRunEstimate(
  item: EREExplanatory,
  fit: EREModelFit,
  name: (id: string) => string,
  frequency: string,
) {
  if (!item.relevant) return;
  if (item.direction_reason === 'zero_effect')
    return 'The model estimated no long-run change in the outcome for this input.';
  if (!item.direction)
    return 'The model could not reliably estimate a long-run direction for this input.';

  const term = fit.equation.terms.find(
    (term) => term.series_id === item.series_id,
  );
  if (!term) return;
  const measure = (
    series: ERESeries,
    direction: 'higher' | 'lower',
    label: string,
  ) =>
    series.transform === 'level'
      ? `a ${direction} level of ${label}`
      : `${direction} ${frequency} growth in ${label}`;
  const input = measure(
    term,
    'higher',
    fit.explanatory.length > 1 ? 'this series' : name(item.series_id),
  );
  const outcome = measure(
    fit.equation.target,
    item.direction === 'positive' ? 'higher' : 'lower',
    name(fit.equation.target.series_id),
  );
  return `The model’s long-run estimate pairs ${input} with ${outcome}.`;
}

export default function EREModelEvidence({
  fit,
  name,
  compact = false,
}: {
  fit: EREModelFit;
  name: (id: string) => string;
  compact?: boolean;
}) {
  const target = fit.equation.target;
  const frequency = ({ MS: 'monthly', QS: 'quarterly', YS: 'annual' } as const)[
    fit.sample.frequency
  ];
  return (
    <>
      {compact ? (
        <EREModelSummary
          outcome={name(target.series_id)}
          frequency={frequency}
          sample={fit.sample}
          inputs={fit.explanatory.map((item) => ({
            seriesId: item.series_id,
            name: name(item.series_id),
            retained: item.relevant,
            estimate: describeLongRunEstimate(item, fit, name, frequency),
          }))}
        />
      ) : (
        <>
          <p className="small-label">
            Model fitted · {fit.sample.observations} {frequency} observations ·{' '}
            {fit.sample.start} to {fit.sample.end}
          </p>
          {fit.explanatory.map((item) => (
            <div key={item.series_id}>
              <p className="ere-verdict">
                <span className={`fact-pill${item.relevant ? ' is-ok' : ''}`}>
                  {item.relevant ? 'Retained in model' : 'Not retained'}
                </span>
                <strong>
                  {name(item.series_id)} → {name(target.series_id)}
                </strong>
              </p>
              <p>
                {!item.relevant
                  ? 'This selection procedure did not retain this indicator after considering the other inputs. That does not establish that no relationship exists.'
                  : item.direction
                    ? `The fitted model has a ${item.direction} long-run estimate for this input. This describes the transformed series over the fitted history.`
                    : item.direction_reason === 'zero_effect'
                      ? 'The estimated long-run quantity is zero in this fitted model.'
                      : 'The indicator was retained, but a reliable long-run direction cannot be reported because the fitted dynamics are unstable or too close to a unit root.'}
              </p>
            </div>
          ))}
          <p className="small-label">
            This is an in-sample model result, not a correlation coefficient,
            causal proof or forecast test. It does not establish the argument’s
            reasoning or test only the dates in the claim.
          </p>
        </>
      )}
      <details className="live-disclosure ere-details">
        <summary>Model details</summary>
        <dl>
          {compact && (
            <>
              <dt>Fitted data</dt>
              <dd>
                {fit.sample.start} to {fit.sample.end} ·{' '}
                {fit.sample.observations} {frequency} observations
              </dd>
            </>
          )}
          <dt>Target</dt>
          <dd>
            {name(target.series_id)} · {transforms[target.transform]}
          </dd>
          <dt>Data vintage</dt>
          <dd>{fit.data_vintage}</dd>
          <dt>Selected lags</dt>
          <dd>
            {fit.diagnostics.selected_lags} {frequency} periods
          </dd>
          <dt>Method</dt>
          <dd>{fit.method_version}</dd>
          <dt>Evaluation</dt>
          <dd>In sample; uncertainty and held-out forecasting not evaluated</dd>
          <dt>Equation</dt>
          <dd>{fit.equation.text}</dd>
        </dl>
        <h5>Inputs and transformations</h5>
        <ul>
          {fit.variables.map((v) => (
            <li key={v.variable}>
              {name(v.series_id)} · {transforms[v.transform]} · {v.units} ·{' '}
              {v.seasonal_adjustment} ·{' '}
              {v.aggregation === 'native'
                ? 'native observation periods'
                : `${v.aggregation} within each model period`}
            </li>
          ))}
        </ul>
        <h5>Long-run model quantities</h5>
        <ul>
          {fit.explanatory.map((item) => (
            <li key={item.series_id}>
              {name(item.series_id)}:{' '}
              {item.long_run_effect == null
                ? 'not reported'
                : item.long_run_effect.toPrecision(5)}
            </li>
          ))}
        </ul>
        <p className="small-label">
          Each quantity is the sum of predictor lag coefficients divided by one
          minus the sum of target lag coefficients. Units are target transformed
          units per predictor transformed unit, holding other model inputs
          fixed. Retention is not a significance test.
        </p>
        <dl>
          <dt>Final BIC</dt>
          <dd>{fit.diagnostics.bic.toFixed(2)}</dd>
          <dt>AR dynamics</dt>
          <dd>
            {fit.diagnostics.ar_stable ? 'Stable' : 'Unstable'} (radius{' '}
            {fit.diagnostics.ar_spectral_radius.toPrecision(5)})
          </dd>
          <dt>Report SHA-256</dt>
          <dd>{fit.diagnostics.report_sha256}</dd>
        </dl>
      </details>
    </>
  );
}
