/**
 * Compact status pill shared by the input screens. The full sentence is
 * screen-reader text and appears as a tooltip on hover or keyboard focus.
 */
export default function StatusBadge({
  label,
  detail,
  tone,
  live = false,
}: {
  label: string;
  detail: string;
  tone?: 'on' | 'off';
  /** Render as an <output> so status changes are announced. */
  live?: boolean;
}) {
  const Tag = live ? 'output' : 'span';
  return (
    <Tag
      className={`status-badge${tone ? ` ${tone}` : ''}`}
      tabIndex={0}
      data-tooltip={detail}
    >
      <span aria-hidden="true">{label}</span>
      <span className="sr-only">{detail}</span>
    </Tag>
  );
}
