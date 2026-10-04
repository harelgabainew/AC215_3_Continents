import type { ExecutionMode } from '../types/analysis';

const MODE_LABELS: Record<ExecutionMode, string> = {
  disabled: 'Disabled',
  fixture: 'Fixture',
  snapshot: 'Snapshot',
  live: 'Live',
};

export function modeLabel(mode: ExecutionMode | null | undefined): string {
  return mode ? (MODE_LABELS[mode] ?? mode) : 'Unknown mode';
}

interface SourceBadgeProps {
  mode: ExecutionMode;
  provider?: string | null;
  seriesId?: string | null;
}

/** Compact "mode · provider · series" label. Fixture mode is always spelled out (REQ-UI-003). */
export default function SourceBadge({ mode, provider, seriesId }: SourceBadgeProps) {
  const parts = [provider, seriesId].filter(Boolean).join(' · ');
  return (
    <span className="small-label">
      {mode === 'fixture' ? (
        <span className="fixture-tag">FIXTURE · synthetic</span>
      ) : (
        modeLabel(mode)
      )}
      {parts ? ` · ${parts}` : ''}
    </span>
  );
}
