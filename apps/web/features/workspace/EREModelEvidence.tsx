import type {
  ClaimResult,
  EREModelFit,
  EREModelRequest,
  ERESeries,
} from '@/api/generated/analysis_response';
import EREClaimComparison from './EREClaimComparison';
import EREModelSummary, { type ModelInput } from './EREModelSummary';
import { compareClaimWithModel } from './ere-claim-comparison';

const transforms = {
  level: 'observed level',
  monthly_percentage_change: 'monthly change (%)',
  period_percentage_change: 'change from previous period (%)',
};

export default function EREModelEvidence({
  fit,
  request,
  claimResults,
  name,
}: {
  fit: EREModelFit;
  request: EREModelRequest;
  claimResults?: ReadonlyArray<ClaimResult>;
  name: (id: string) => string;
}) {
  const target = fit.equation.target;
  const outputName = name(target.series_id);
  const frequency = ({ MS: 'monthly', QS: 'quarterly', YS: 'annual' } as const)[
    fit.sample.frequency
  ];
  const measure = (transform?: ERESeries['transform']) =>
    transform === 'level'
      ? 'Observed level'
      : transform
        ? `${frequency} growth (%)`
        : undefined;
  const kind = (transform?: ERESeries['transform']) =>
    transform === 'level' ? ('level' as const) : ('change' as const);
  const claim =
    claimResults && compareClaimWithModel(fit, request, claimResults);
  const variables = new Map(
    fit.variables.map((variable) => [variable.series_id, variable]),
  );
  const inputs: ModelInput[] = fit.explanatory.map((item) => ({
    seriesId: item.series_id,
    name: name(item.series_id),
    measure: measure(variables.get(item.series_id)?.transform),
    kind: kind(variables.get(item.series_id)?.transform),
    retained: item.relevant,
    direction: item.direction,
    zero: item.direction_reason === 'zero_effect',
  }));
  const { ar_stable: stable, effect_denominator: denominator } =
    fit.diagnostics;
  const controls: ModelInput[] = fit.variables
    .filter(
      (variable) =>
        variable.series_id !== target.series_id &&
        !request.predictors.includes(variable.series_id),
    )
    .map((variable) => {
      const term = fit.equation.terms.find(
        (term) => term.series_id === variable.series_id,
      );
      // The service uses this same long-run calculation for the claim inputs.
      const estimate =
        term && stable && denominator > 1e-6
          ? term.coefficients.reduce(
              (sum, coefficient) => sum + coefficient,
              0,
            ) / denominator
          : NaN;
      const label = variable.variable.replaceAll('_', ' ');
      return {
        seriesId: variable.series_id,
        name: `${label[0].toUpperCase()}${label.slice(1)} (${variable.series_id})`,
        measure: measure(variable.transform),
        kind: kind(variable.transform),
        retained: !!term,
        direction:
          Number.isFinite(estimate) && estimate !== 0
            ? estimate > 0
              ? 'positive'
              : 'negative'
            : null,
        zero: estimate === 0,
      };
    });

  return (
    <EREModelSummary
      outcome={{
        name: outputName,
        measure: measure(target.transform),
        kind: kind(target.transform),
      }}
      frequency={frequency}
      sample={fit.sample}
      inputs={inputs}
      controls={controls}
      details={
        <details className="live-disclosure ere-details">
          <summary>Model details</summary>
          {claim && (
            <EREClaimComparison
              claim={claim}
              inputs={inputs}
              outputName={outputName}
            />
          )}
          <h5>Long-run estimates</h5>
          <div className="ere-table-scroll">
            <table className="ere-estimates">
              <thead>
                <tr>
                  <th scope="col">Input</th>
                  <th scope="col">In model</th>
                  <th scope="col">Long-run effect</th>
                </tr>
              </thead>
              <tbody>
                {fit.explanatory.map((item) => (
                  <tr key={item.series_id}>
                    <th scope="row">{name(item.series_id)}</th>
                    <td>{item.relevant ? 'Kept' : 'Left out'}</td>
                    <td>
                      {item.long_run_effect == null
                        ? 'Not reported'
                        : item.long_run_effect.toPrecision(5)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="small-label">
            Each effect is the sum of the input’s lag coefficients divided by
            one minus the sum of the target’s own lag coefficients, in target
            units per input unit, holding other model inputs fixed. Retention is
            not a significance test.
          </p>
          <h5>Fit</h5>
          <dl>
            <dt>Fitted data</dt>
            <dd>
              {fit.sample.start} to {fit.sample.end} · {fit.sample.observations}{' '}
              {frequency} observations
            </dd>
            <dt>Target</dt>
            <dd>
              {outputName} · {transforms[target.transform]}
            </dd>
            <dt>Selected lags</dt>
            <dd>
              {fit.diagnostics.selected_lags} {frequency} periods
            </dd>
            <dt>Final BIC</dt>
            <dd>{fit.diagnostics.bic.toFixed(2)}</dd>
            <dt>AR dynamics</dt>
            <dd>
              {stable ? 'Stable' : 'Unstable'} (radius{' '}
              {fit.diagnostics.ar_spectral_radius.toPrecision(5)})
            </dd>
            <dt>Evaluation</dt>
            <dd>
              In sample; uncertainty and held-out forecasting not evaluated
            </dd>
          </dl>
          <h5>Equation</h5>
          <p className="ere-equation">
            <code>{fit.equation.text}</code>
          </p>
          <h5>Data and transformations</h5>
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
          <h5>Reproducibility</h5>
          <dl className="ere-provenance">
            <dt>Method</dt>
            <dd>{fit.method_version}</dd>
            <dt>Data vintage</dt>
            <dd>{fit.data_vintage}</dd>
            <dt>Report SHA-256</dt>
            <dd>{fit.diagnostics.report_sha256}</dd>
          </dl>
        </details>
      }
    />
  );
}
