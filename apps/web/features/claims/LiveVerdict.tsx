import { verdictDisplay, type ClaimResult } from '@/api/contracts';
export default function LiveVerdict({ result }: { result: ClaimResult }) {
  const verdict = verdictDisplay(result);
  return (
    <span className={`verdict ${verdict.tone}`}>
      <span aria-hidden="true">{verdict.symbol}</span>
      {verdict.label}
    </span>
  );
}
