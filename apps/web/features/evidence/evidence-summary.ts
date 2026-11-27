import type { LiveAnalysis } from '@/api/contracts';

type ClaimResult = LiveAnalysis['claim_results'][number];

/** Thousands separators for a decimal string, without parsing or rounding it. */
export function groupDigits(value: string) {
  return value.replace(
    /^(-?)(\d+)/,
    (_, sign: string, digits: string) =>
      sign + digits.replace(/\B(?=(\d{3})+(?!\d))/g, ','),
  );
}

/** "Mar 2020" for monthly data, "Q1 2020" quarterly, "2020" annual; else the date. */
export function periodLabel(date: string, frequency?: string | null) {
  const [year, month] = date.split('-');
  const f = (frequency ?? '').toLowerCase();
  if (f.startsWith('monthly') && month)
    return new Date(`${date.slice(0, 10)}T00:00:00Z`).toLocaleDateString(
      'en-US',
      { month: 'short', year: 'numeric', timeZone: 'UTC' },
    );
  if (f.startsWith('quarterly') && month)
    return `Q${Math.ceil(Number(month) / 3)} ${year}`;
  if (f.startsWith('annual')) return year;
  return date;
}

/** Display rounding of the verifier's own result; the exact value stays in the details. */
function signed(result: string, unit: string) {
  const n = Number(result);
  if (!Number.isFinite(n)) return `${result} ${unit}`;
  const text = new Intl.NumberFormat('en-US', {
    maximumFractionDigits: 2,
    signDisplay: 'exceptZero',
  })
    .format(n)
    .replace('-', '−');
  return unit === 'percent change' ? `${text}%` : `${text} ${unit}`;
}

/**
 * A plain reading of the common case: one series observed at two dates. Other
 * shapes (several readings, aggregates, missing values) return null so the
 * caller shows the full table instead. Nothing here decides a verdict.
 */
export function evidenceSummary(result: ClaimResult) {
  const { observations, calculation, claim, selected_series: series } = result;
  if (observations.length !== 2) return null;
  const [first, second] = observations;
  if (
    first.series_id !== second.series_id ||
    first.value === null ||
    second.value === null
  )
    return null;
  const check = claim.verification_check;
  // Only a "change" check's result is the change between the two dates.
  const change =
    calculation &&
    check?.kind === 'change' &&
    check.measure !== 'percent_or_pp' &&
    observations.every((o) =>
      calculation.evidence_ids.includes(o.observation_id),
    )
      ? signed(calculation.result, calculation.unit)
      : null;
  return {
    title: series?.title ?? claim.metric ?? first.series_id,
    seriesId: first.series_id,
    units: first.units === second.units ? first.units : null,
    points: observations.map((o) => ({
      id: o.observation_id,
      label: periodLabel(o.date, o.frequency),
      date: o.date,
      value: groupDigits(o.value ?? ''),
      units: o.units,
    })),
    change,
  };
}

/** One plain sentence per decided outcome; undecided checks keep the service's own words. */
const VERDICT_SENTENCES: Record<string, string> = {
  SUPPORTED: 'The published data confirms this claim.',
  REFUTED: 'The published data contradicts this claim.',
  INSUFFICIENT_EVIDENCE: 'The published data is not enough to decide.',
};

export function verdictSentence(result: ClaimResult) {
  if (result.eligibility !== 'in_scope' || !result.calculation) return null;
  return VERDICT_SENTENCES[result.verdict ?? ''] ?? null;
}
