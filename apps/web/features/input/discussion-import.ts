import type {
  DiscussionRequest,
  DiscussionSource,
} from '../../api/discussion-contracts.ts';

export type ImportFormat = 'auto' | 'paragraphs' | 'lines';
export type DraftSource = DiscussionSource & {
  included: boolean;
  // UTF-16 offsets into the unchanged browser draft, not backend claim spans.
  origins: { start: number; end: number }[];
};
export const IMPORT_LIMITS = { bytes: 65536, tokens: 10000, sources: 100 };
// Matches the production discussion classifier's admission bounds/tokenizer.
export const CLASSIFIER_LIMITS = { sourceTokens: 240, totalTokens: 600 };
export function countTokens(text: string): number {
  return (
    text.match(
      // Python re's whitespace includes control separators that JavaScript \s omits.
      // eslint-disable-next-line no-control-regex
      /[\p{L}\p{N}_]+(?:['’.-][\p{L}\p{N}_]+)*|[^\p{L}\p{N}_\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]/gu,
    ) ?? []
  ).length;
}
export function tokenProblem(
  sources: DiscussionSource[],
  limits = CLASSIFIER_LIMITS,
): string | null {
  const oversized = sources.find(
    (source) => countTokens(source.text) > limits.sourceTokens,
  );
  if (oversized)
    return `${oversized.author || 'A contribution'} is too long for analysis. Shorten it to ${limits.sourceTokens} tokens or fewer.`;
  if (
    sources.reduce((sum, source) => sum + countTokens(source.text), 0) >
    limits.totalTokens
  )
    return `The selected discussion is too long for analysis. Select fewer comments or shorten the text to ${limits.totalTokens} tokens in total.`;
  return null;
}
export function rawProblem(raw: string): string | null {
  if (new TextEncoder().encode(raw).length > IMPORT_LIMITS.bytes)
    return 'This paste is larger than 64 KB. Your text is still here; paste a smaller section to review.';
  if (countTokens(raw) > IMPORT_LIMITS.tokens)
    return 'This paste exceeds 10,000 tokens. Your text is still here; paste a smaller section to review.';
  if (!raw.trim()) return 'Paste the original post and its comments first.';
  return null;
}

function authorPrefix(line: string): { author: string; body: string } | null {
  // Deliberately conservative: never interpret block quotes, URLs or timestamps as authors.
  const match = line.match(
    /^\s*(?:\*\*)?([@\p{L}_][\p{L}\p{N}_ @./’'()-]{0,99}?)(?:\*\*)?:(?:\*\*)?[ \t]*(.*)$/u,
  );
  if (!match || /^(https?|ftp)$/i.test(match[1]) || match[2].startsWith('//'))
    return null;
  return { author: match[1].trim(), body: match[2] };
}

/** Local draft segmentation only. No truth, stance or reply inference, and no paid calls. */
export function parseDiscussion(
  raw: string,
  format: ImportFormat = 'auto',
): DraftSource[] {
  const problem = rawProblem(raw);
  if (problem) throw new Error(problem);
  let fenced = false;
  const lines = [...raw.matchAll(/[^\r\n]*(?:\r\n|\r|\n|$)/g)]
    .filter((match) => match[0].length)
    .map((match) => {
      const text = match[0].replace(/[\r\n]+$/, '');
      const fence = /^\s*(```|~~~)/.test(text);
      const protectedLine = fenced || fence || /^\s*>/.test(text);
      if (fence) fenced = !fenced;
      return {
        start: match.index!,
        text,
        protectedLine,
        prefix: protectedLine ? null : authorPrefix(text),
      };
    });
  const named = format === 'auto' && lines.some((line) => line.prefix);
  const starts: number[] = [];
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line.text.trim()) continue;
    if (
      !starts.length ||
      (!line.protectedLine &&
        (named
          ? !!line.prefix
          : format === 'lines' || (i > 0 && !lines[i - 1].text.trim())))
    )
      starts.push(line.start);
  }
  if (starts.length > IMPORT_LIMITS.sources)
    throw new Error(
      'More than 100 contributions were detected. Your text is still here; review a smaller section.',
    );
  return starts.map((start, index) => {
    const end = starts[index + 1] ?? raw.length;
    const chunk = raw.slice(start, end).trim();
    const firstEnd = chunk.search(/[\r\n]/);
    const first = firstEnd < 0 ? chunk : chunk.slice(0, firstEnd);
    const prefix = authorPrefix(first);
    return {
      id: index === 0 ? 'post' : `comment_${index}`,
      author: prefix?.author ?? `Unnamed contributor ${index + 1}`,
      text: prefix
        ? `${prefix.body}${firstEnd < 0 ? '' : chunk.slice(firstEnd)}`.trim()
        : chunk,
      reply_to: null,
      included: true,
      origins: [{ start, end }],
    };
  });
}

export function reviewedRequest(
  rows: DraftSource[],
  mainId: string,
  reference: string,
  timeZone: string,
): DiscussionRequest {
  const main = rows.find((row) => row.id === mainId && row.included);
  if (!main)
    throw new Error(
      'Select the original main post and include it in the analysis.',
    );
  const source = (row: DraftSource): DiscussionSource => ({
    id: row.id,
    author: row.author.trim(),
    text: row.text.trim(),
    reply_to: row.reply_to,
  });
  return {
    schema_version: 'discussion-1.0',
    main_post: { ...source(main), reply_to: null },
    comments: rows
      .filter((row) => row.included && row.id !== mainId)
      .map(source),
    reference_date: reference || null,
    time_zone: timeZone,
  };
}

export function splitSource(
  rows: DraftSource[],
  id: string,
  cursor: number,
  newId: string,
): DraftSource[] {
  const row = rows.find((item) => item.id === id);
  if (!row || rows.some((item) => item.id === newId)) return rows;
  // Never split a surrogate pair in an emoji.
  if (
    /[\uD800-\uDBFF]/.test(row.text[cursor - 1] ?? '') &&
    /[\uDC00-\uDFFF]/.test(row.text[cursor] ?? '')
  )
    cursor++;
  const left = row.text.slice(0, cursor).trim();
  const right = row.text.slice(cursor).trim();
  if (!left || !right) return rows;
  return rows.flatMap((item) =>
    item.id !== id
      ? [item]
      : [
          { ...item, text: left },
          {
            ...item,
            id: newId,
            author: 'Unnamed contributor',
            text: right,
            reply_to: null,
          },
        ],
  );
}

export function mergeNext(rows: DraftSource[], id: string): DraftSource[] {
  const index = rows.findIndex((item) => item.id === id);
  const first = rows[index],
    second = rows[index + 1];
  if (!first || !second) return rows;
  // A referenced source must be corrected explicitly before it can disappear.
  if (rows.some((row) => row.reply_to === second.id))
    throw new Error(
      'Change replies to the next contribution before merging it.',
    );
  if (first.included !== second.included)
    throw new Error(
      'Both contributions must have the same inclusion choice before merging.',
    );
  return rows.flatMap((row, i) =>
    i === index
      ? [
          {
            ...first,
            author:
              first.author === second.author
                ? first.author
                : 'Unnamed contributor',
            text: `${first.text}\n\n${second.text}`,
            origins: [...first.origins, ...second.origins],
          },
        ]
      : i === index + 1
        ? []
        : [row],
  );
}
