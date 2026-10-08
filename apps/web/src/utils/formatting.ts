/**
 * Display-only formatting. Values arrive from the API as decimal strings and are shown
 * exactly as given; nothing here rounds or recomputes evidence (SRS §7.3).
 */

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** "2023-12-01" → "Dec 2023" (monthly), "2023" (annual), "Q4 2023" (quarterly), else "1 Dec 2023". */
export function formatPeriod(date: string | null | undefined, frequency?: string | null): string {
  if (!date) return '—';
  const match = /^(\d{4})-(\d{2})(?:-(\d{2}))?/.exec(date);
  if (!match) return date;
  const [, year, month, day] = match;
  const monthIndex = Number(month) - 1;
  const freq = (frequency ?? '').toLowerCase();
  if (freq.startsWith('annual') || freq.startsWith('year')) return year;
  if (freq.startsWith('quarter')) return `Q${Math.floor(monthIndex / 3) + 1} ${year}`;
  if (freq.startsWith('month') || !day || day === '01') return `${MONTHS[monthIndex]} ${year}`;
  return `${Number(day)} ${MONTHS[monthIndex]} ${year}`;
}

/** Exact decimal string, or null when the observation is missing. Never "0" for missing. */
export function formatValue(value: string | null): string | null {
  return value === null ? null : value;
}

/** Numeric value for proportional bars only; never used for verification. */
export function toNumber(value: string | null): number | null {
  if (value === null) return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}

/** Compact unit label: FRED-style "Percent" → "%", otherwise unchanged. */
export function formatUnit(units: string | null | undefined): string {
  if (!units) return '';
  return /^percent$/i.test(units.trim()) ? '%' : units;
}

/** "2026-10-14T09:30:00Z" → "2026-10-14 09:30 UTC". */
export function formatTimestamp(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return `${d.toISOString().slice(0, 10)} ${d.toISOString().slice(11, 16)} UTC`;
}

const OPERATOR_LABELS: Record<string, string> = {
  higher: 'higher (b > a)',
  increased: 'increased (b > a)',
  lower: 'lower (b < a)',
  decreased: 'decreased (b < a)',
  unchanged: 'unchanged (b = a)',
};

/** Human label for a ClaimSpec operator, showing the predicate it stands for. */
export function operatorLabel(operator: string | null | undefined): string | null {
  if (!operator) return null;
  return OPERATOR_LABELS[operator] ?? operator.replace(/_/g, ' ');
}

/** "period_b" → "period b", for showing unresolved field names. */
export function humanizeField(field: string): string {
  return field.replace(/_/g, ' ');
}
