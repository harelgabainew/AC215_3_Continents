import type { Readiness } from '../api/client';
import { modeLabel } from './SourceBadge';

interface TopBarProps {
  fixtureMode: boolean;
  /** null while the first readiness check is in flight. */
  readiness: Readiness | null;
  onRecheck: () => void;
}

/** Brand, system status (text + dot, never color alone), and a short "how it works" note. */
export default function TopBar({ fixtureMode, readiness, onRecheck }: TopBarProps) {
  return (
    <header className="topbar">
      <div className="brand" aria-label="Antagonist">
        antagonist<span>.</span>
      </div>
      <div className="topbar-right">
        <span className="system-status" aria-live="polite">
          {fixtureMode ? (
            <span className="fixture-tag">FIXTURE MODE · API not used</span>
          ) : readiness === null ? (
            <span className="status-dot checking">Checking…</span>
          ) : readiness.state === 'ready' ? (
            <>
              <span className="mode-label">{modeLabel(readiness.mode)} · FRED</span>
              <span className="status-dot ready" title={readiness.snapshotId ?? undefined}>
                Ready
              </span>
            </>
          ) : (
            <>
              <span className="status-dot not-ready" title={readiness.reason ?? undefined}>
                {readiness.state === 'unreachable' ? 'API unreachable' : 'Not ready'}
              </span>
              <button type="button" className="text-button" style={{ fontSize: '0.75rem' }} onClick={onRecheck}>
                Retry
              </button>
            </>
          )}
        </span>
        <details className="about-info">
          <summary>How it works</summary>
          <p>
            Your claim is matched to candidate FRED series, interpreted as an exact comparison, and checked with a
            deterministic calculation on live FRED observations. Use explicit IDs for 1,000 series, or natural-language
            examples for U.S. unemployment, nonfarm payroll employment and the consumer price index.
            Every result shows its data and arithmetic. Claims
            the method can’t check get a reason, not a guess. This page doesn’t store what you type.
          </p>
        </details>
      </div>
    </header>
  );
}
