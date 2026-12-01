type InputFinding = {
  seriesId: string;
  name: string;
  retained: boolean;
  estimate?: string;
};

type Frequency = 'monthly' | 'quarterly' | 'annual';

export default function EREModelSummary({
  outcome,
  inputs,
  frequency,
  sample,
}: {
  outcome: string;
  inputs: InputFinding[];
  frequency: Frequency;
  sample: { start: string; end: string; observations: number };
}) {
  const retainedCount = inputs.filter((input) => input.retained).length;
  const single = inputs.length === 1 ? inputs[0] : undefined;
  const period = new Intl.DateTimeFormat('en-US', {
    ...(frequency !== 'annual' && { month: 'short' }),
    year: 'numeric',
    timeZone: 'UTC',
  });
  return (
    <div className="ere-model-summary">
      <div
        className="ere-model-result"
        data-tone={retainedCount ? 'found' : 'not-found'}
      >
        <p className="ere-model-takeaway">
          {single
            ? single.retained
              ? `Past values of ${single.name} helped the model explain ${outcome}.`
              : `Past values of ${single.name} didn’t improve the model of ${outcome} enough to be kept.`
            : retainedCount
              ? `${retainedCount} of ${inputs.length} inputs helped the model explain ${outcome}.`
              : `None of the ${inputs.length} inputs improved the model of ${outcome} enough to be kept.`}
        </p>
        {single?.estimate && <p>{single.estimate}</p>}
      </div>
      {!single && (
        <ul className="ere-input-findings" aria-label="Model findings by input">
          {inputs.map(({ seriesId, name, retained, estimate }) => (
            <li key={seriesId}>
              <div className="ere-input-heading">
                <strong>
                  {name}
                  {inputs.some(
                    (input) =>
                      input.seriesId !== seriesId && input.name === name,
                  ) && ` (${seriesId})`}
                </strong>
                <span className="ere-input-status" data-retained={retained}>
                  {retained ? 'Kept in model' : 'Left out of model'}
                </span>
              </div>
              {estimate && <p>{estimate}</p>}
            </li>
          ))}
        </ul>
      )}
      <div className="ere-model-scope">
        <p>
          {sample.observations.toLocaleString('en-US')} {frequency} observations
          {' · '}
          {period.formatRange(new Date(sample.start), new Date(sample.end))}
        </p>
        <p>
          {retainedCount
            ? 'The finding describes the fitted history. Causation requires separate evidence.'
            : 'A different model or time period could find a relationship.'}
        </p>
      </div>
    </div>
  );
}
