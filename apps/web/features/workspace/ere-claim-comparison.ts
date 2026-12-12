import type {
  ClaimResult,
  EREModelFit,
  EREModelRequest,
  EREModelVariable,
} from '@/api/generated/analysis_response';

export type ClaimMovement = {
  direction: 'higher' | 'lower';
  transform: 'level' | 'yoy';
  periods: [string, string];
};

type InputComparison =
  | 'aligned'
  | 'different'
  | 'different-measures'
  | 'different-periods'
  | 'unclear-movement'
  | 'no-estimate'
  | 'left-out';

export type ClaimComparison = {
  state: InputComparison | 'mixed' | 'partial';
  aligned: number;
  different: number;
};

function claimedMovement(result?: ClaimResult): ClaimMovement | undefined {
  const check = result?.claim.verification_check;
  if (
    result?.verdict !== 'SUPPORTED' ||
    !check ||
    check.right ||
    check.left.magnitude ||
    check.left.series.length !== 1 ||
    check.periods.length !== 2
  )
    return;

  const direction =
    check.kind === 'change' && Number(check.scale ?? '1') > 0
      ? check.direction === -1
        ? 'lower'
        : 'higher'
      : check.kind === 'compare' &&
          (check.operator === 'higher' || check.operator === 'lower')
        ? check.operator
        : undefined;
  if (!direction) return;

  const [first, second] = check.periods;
  if (first === second) return;
  if (first < second)
    return {
      direction,
      transform: check.left.transform ?? 'level',
      periods: [first, second],
    };
  return {
    direction: direction === 'higher' ? 'lower' : 'higher',
    transform: check.left.transform ?? 'level',
    periods: [second, first],
  };
}

/** Comparing a rise or fall in a level with a coefficient on a growth rate is ambiguous. */
function usesSameMeasure(
  move: ClaimMovement,
  variable: EREModelVariable | undefined,
  frequency: EREModelFit['sample']['frequency'],
) {
  const native = { MS: 'M', QS: 'Q', YS: 'A' }[frequency];
  return (
    move.transform === 'level' &&
    variable?.transform === 'level' &&
    variable.aggregation === 'native' &&
    variable.native_frequency === native
  );
}

export function compareClaimWithModel(
  fit: EREModelFit,
  request: EREModelRequest,
  claimResults: ReadonlyArray<ClaimResult>,
) {
  const byId = new Map(
    claimResults.map((result) => [result.claim.claim_id, result]),
  );
  const variables = new Map(
    fit.variables.map((variable) => [variable.series_id, variable]),
  );
  const target = byId.get(request.conclusion_statement_id);
  const outcome =
    target?.claim.verification_check?.left.series[0] === request.target
      ? claimedMovement(target)
      : undefined;
  const premises = request.premise_statement_ids.map((id) => byId.get(id));
  const movements = new Map<string, ClaimMovement>();
  const directions = new Map<string, InputComparison>();

  for (const input of fit.explanatory) {
    const id = input.series_id;
    const matching = premises.filter(
      (result) => result?.claim.verification_check?.left.series[0] === id,
    );
    const move =
      matching.length === 1 ? claimedMovement(matching[0]) : undefined;
    if (move) movements.set(id, move);

    if (!input.relevant) directions.set(id, 'left-out');
    else if (!input.direction) directions.set(id, 'no-estimate');
    else if (!move || !outcome) directions.set(id, 'unclear-movement');
    else if (
      !usesSameMeasure(move, variables.get(id), fit.sample.frequency) ||
      !usesSameMeasure(
        outcome,
        variables.get(request.target),
        fit.sample.frequency,
      )
    )
      directions.set(id, 'different-measures');
    else if (
      move.periods.some((period, index) => period !== outcome.periods[index])
    )
      directions.set(id, 'different-periods');
    else {
      // This compares directions only. It does not test the causal or joint inference.
      const claimedSign =
        move.direction === outcome.direction ? 'positive' : 'negative';
      directions.set(
        id,
        input.direction === claimedSign ? 'aligned' : 'different',
      );
    }
  }

  const comparisons = [...directions.values()];
  const aligned = comparisons.filter((state) => state === 'aligned').length;
  const different = comparisons.filter((state) => state === 'different').length;
  const reasons = [
    'different-measures',
    'different-periods',
    'unclear-movement',
    'no-estimate',
  ] as const;
  const state =
    aligned + different === 0
      ? (reasons.find((reason) => comparisons.includes(reason)) ?? 'left-out')
      : aligned + different < comparisons.length
        ? 'partial'
        : aligned && different
          ? 'mixed'
          : aligned
            ? 'aligned'
            : 'different';
  const comparison: ClaimComparison = { state, aligned, different };
  return { comparison, movements, directions, outcome };
}
