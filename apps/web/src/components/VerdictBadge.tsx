import type { Eligibility, Verdict } from '../types/analysis';

export interface VerdictDisplay {
  symbol: string;
  label: string;
  tone: 'supported' | 'refuted' | 'insufficient' | 'unchecked';
}

/**
 * Verdict → symbol + label + tone (SRS §6.5). A null verdict is a deliberate non-decision,
 * shown by eligibility, never as "false". No confidence percentage (REQ-ML-009).
 */
export function verdictDisplay(verdict: Verdict | null, eligibility: Eligibility): VerdictDisplay {
  switch (verdict) {
    case 'SUPPORTED':
      return { symbol: '✓', label: 'Supported', tone: 'supported' };
    case 'REFUTED':
      return { symbol: '×', label: 'Refuted', tone: 'refuted' };
    case 'INSUFFICIENT_EVIDENCE':
      return { symbol: '!', label: 'Insufficient evidence', tone: 'insufficient' };
  }
  switch (eligibility) {
    case 'out_of_scope':
      return { symbol: '○', label: 'Not checkable by this method', tone: 'unchecked' };
    case 'not_verifiable':
      return { symbol: '○', label: 'Not a checkable factual claim', tone: 'unchecked' };
    case 'ambiguous':
      return { symbol: '?', label: 'Needs clarification', tone: 'insufficient' };
    default:
      return { symbol: '!', label: 'No verdict', tone: 'insufficient' };
  }
}

interface VerdictBadgeProps {
  verdict: Verdict | null;
  eligibility: Eligibility;
}

export default function VerdictBadge({ verdict, eligibility }: VerdictBadgeProps) {
  const { symbol, label, tone } = verdictDisplay(verdict, eligibility);
  return (
    <span className={`verdict ${tone}`}>
      <span aria-hidden="true">{symbol}</span>
      {label}
    </span>
  );
}
