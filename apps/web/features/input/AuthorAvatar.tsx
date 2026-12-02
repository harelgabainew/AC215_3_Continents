const AVATAR_TONES = 5;

/** The colour tone (0–4) an author label gets everywhere it is drawn. */
export function authorTone(name: string): number {
  let hash = 0;
  for (const ch of name.trim())
    hash = (hash * 31 + (ch.codePointAt(0) ?? 0)) >>> 0;
  return hash % AVATAR_TONES;
}

/**
 * Decorative initials badge for a discussion source; the visible author name
 * next to it carries the meaning. Shared by the input and the review.
 */
export default function AuthorAvatar({
  name,
  main = false,
}: {
  name: string;
  main?: boolean;
}) {
  const words = name.trim().split(/\s+/).filter(Boolean);
  const final = words.length > 1 ? (words.at(-1) ?? '') : '';
  // "Participant A" reads better as "A" than as initials shared with "Post author".
  const initials =
    final.length === 1
      ? final
      : (words[0]?.[0] ?? '') + (final ? (final[0] ?? '') : '');
  return (
    <span
      className={`source-avatar ${main ? 'is-main' : `tone-${authorTone(name)}`}`}
      aria-hidden="true"
    >
      {initials.toUpperCase() || '?'}
    </span>
  );
}
