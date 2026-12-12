import { ArrowLeftRight, Check, CircleHelp, Minus } from 'lucide-react';
import type { ModelInput } from './EREModelSummary';
import type {
  ClaimMovement,
  compareClaimWithModel,
} from './ere-claim-comparison';

const comparisonLabels = {
  aligned: { icon: Check, label: 'Historical direction aligns' },
  different: { icon: ArrowLeftRight, label: 'Historical direction differs' },
  mixed: { icon: ArrowLeftRight, label: 'Mixed directions across inputs' },
  partial: { icon: ArrowLeftRight, label: 'Partial direction comparison' },
  'different-measures': {
    icon: ArrowLeftRight,
    label: 'Different measures',
    description: 'The claim and model use different quantities or time scales.',
  },
  'different-periods': {
    icon: ArrowLeftRight,
    label: 'Different claim periods',
    description: 'A direction comparison needs movements over the same period.',
  },
  'unclear-movement': {
    icon: CircleHelp,
    label: 'No clear directions to compare',
    description:
      'A comparison needs a supported rise or fall for both measures.',
  },
  'no-estimate': {
    icon: Minus,
    label: 'No signed estimate to compare',
    description: 'The fit records which inputs it kept.',
  },
  'left-out': {
    icon: Minus,
    label: 'Claim inputs left out of this fit',
    description: 'A different model or time period could find a relationship.',
  },
};

function describeMovement(movement: ClaimMovement) {
  const measure =
    movement.transform === 'level' ? 'level' : 'year-over-year growth';
  const change = movement.direction === 'higher' ? 'rose' : 'fell';
  return `Claimed ${measure} ${change} from ${movement.periods.join(' to ')}`;
}

export default function EREClaimComparison({
  claim,
  inputs,
  outputName,
}: {
  claim: ReturnType<typeof compareClaimWithModel>;
  inputs: ModelInput[];
  outputName: string;
}) {
  const { state, aligned, different } = claim.comparison;
  const result = comparisonLabels[state];
  const Icon = result.icon;
  const inputMovements = inputs.flatMap(({ seriesId, name }) => {
    const movement = claim.movements.get(seriesId);
    if (!movement) return [];
    return [
      { seriesId, name, movement, direction: claim.directions.get(seriesId) },
    ];
  });
  return (
    <section
      className="ere-comparison"
      data-state={state}
      aria-label="Claim and model comparison"
    >
      <span className="ere-comparison-icon">
        <Icon size={20} aria-hidden="true" />
      </span>
      <div className="ere-comparison-text">
        <span className="ere-flow-label">Claim vs. model</span>
        <strong>{result.label}</strong>
        {'description' in result && <p>{result.description}</p>}
        {inputs.length > 1 && aligned + different > 0 && (
          <p>
            {aligned} aligned · {different} differed ·{' '}
            {inputs.length - aligned - different} without comparison
          </p>
        )}
        {(inputMovements.length > 0 || claim.outcome) && (
          <ul>
            {inputMovements.map(({ seriesId, name, movement, direction }) => (
              <li key={seriesId}>
                {name} · {describeMovement(movement)}
                {direction === 'aligned' && ' · Direction aligns'}
                {direction === 'different' && ' · Direction differs'}
              </li>
            ))}
            {claim.outcome && (
              <li>
                {outputName} · {describeMovement(claim.outcome)}
              </li>
            )}
          </ul>
        )}
      </div>
    </section>
  );
}
