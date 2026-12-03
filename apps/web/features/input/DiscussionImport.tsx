'use client';
import { useRef, useState, type SyntheticEvent } from 'react';
import { ArrowRight } from 'lucide-react';
import {
  isDiscussionRequest,
  type DiscussionCapabilities,
  type DiscussionRequest,
} from '@/api/discussion-contracts';
import { DISCUSSION_EXAMPLE } from './discussion-example';
import ChatPasteBox from './ChatPasteBox';
import {
  CLASSIFIER_LIMITS,
  parseDiscussion,
  rawProblem,
  reviewedRequest,
  tokenProblem,
  type DraftSource,
} from './discussion-import';

export type DiscussionInputProps = {
  capabilities: DiscussionCapabilities | null;
  busy: boolean;
  /** A submitted discussion being edited for a new job, or null. */
  initial: DiscussionRequest | null;
  onSubmit: (input: DiscussionRequest) => Promise<void>;
};

/**
 * A discussion as "Name: comment" text, plus the parts text cannot carry:
 * its rows with reply targets, its reference date and its time zone.
 */
function draftFrom(request: DiscussionRequest) {
  const sources = [
    ...(request.main_post ? [request.main_post] : []),
    ...request.comments,
  ];
  return {
    text: sources.map((s) => `${s.author}: ${s.text}`).join('\n\n'),
    rows: sources.map((s) => ({ ...s, included: true, origins: [] })),
    reference: request.reference_date ?? '',
    timeZone: request.time_zone,
  };
}
type Draft = ReturnType<typeof draftFrom>;
const browserTimeZone = () =>
  new Intl.DateTimeFormat().resolvedOptions().timeZone;

/**
 * Discussion input: paste or write the discussion in one box, then analyze
 * it. Contributions are split locally (see discussion-import.ts); users can
 * include an original post or ask for a shared topic. No separate review step.
 */
export default function DiscussionImport({
  capabilities,
  busy,
  initial,
  onSubmit,
}: DiscussionInputProps) {
  // The box opens with the example, or with the submitted discussion being
  // edited. That draft's rows (reply targets), date and time zone are used
  // while its text is unchanged; other text uses today and this browser's
  // time zone, except an edited job, which keeps its own date and zone.
  const [start] = useState(() => draftFrom(initial ?? DISCUSSION_EXAMPLE));
  const [raw, setRaw] = useState(start.text);
  const kept = useRef<Draft | null>(start);
  const [focusMode, setFocusMode] = useState<
    'infer' | 'main' | 'topic' | 'facts'
  >(
    !initial
      ? 'main'
      : initial.facts_only
        ? 'facts'
        : initial.focus && !initial.focus.source_id
          ? 'topic'
          : initial.main_post
            ? 'main'
            : 'infer',
  );
  const topic =
    initial?.focus && !initial.focus.source_id ? initial.focus.text : '';
  const modern = !!capabilities?.preparation_enabled;
  const [error, setError] = useState('');
  const maxSources = Math.min(5, capabilities?.limits.max_sources ?? 5);
  const maxChars = capabilities?.limits.max_source_characters ?? 8000;
  const maxTotal = capabilities?.limits.max_total_characters ?? 16000;
  const tokenLimits = {
    sourceTokens:
      capabilities?.limits.max_source_tokens ?? CLASSIFIER_LIMITS.sourceTokens,
    totalTokens:
      capabilities?.limits.max_total_tokens ?? CLASSIFIER_LIMITS.totalTokens,
  };
  const invalid = rawProblem(raw);

  function inputRequest(
    rows: DraftSource[],
    reference: string,
    timeZone: string,
  ) {
    const mainId = rows[0].id;
    if (!modern) return reviewedRequest(rows, mainId, reference, timeZone);
    if (focusMode === 'main') {
      const legacy = reviewedRequest(rows, mainId, reference, timeZone);
      return {
        ...legacy,
        schema_version: 'discussion-2.0' as const,
        evidence_first: true,
        facts_only: false,
        suggest_focus: false,
        context: [],
        focus: {
          text: legacy.main_post!.text,
          source_id: legacy.main_post!.id,
          kind: 'unclear' as const,
        },
      };
    }
    return {
      schema_version: 'discussion-2.0' as const,
      evidence_first: true,
      main_post: null,
      comments: rows.map((row) => ({
        id: row.id,
        author: row.author.trim(),
        text: row.text.trim(),
        reply_to: row.reply_to,
      })),
      reference_date: reference || null,
      time_zone: timeZone,
      context: [],
      facts_only: focusMode === 'facts',
      suggest_focus: focusMode === 'infer',
      focus:
        focusMode === 'topic'
          ? { text: topic.trim(), source_id: null, kind: 'unclear' as const }
          : null,
    };
  }
  /** Service limits, stated in terms of the text so it can be fixed in place. */
  function sizeProblem(rows: DraftSource[]): string | null {
    if (rows.length > maxSources)
      return `This discussion has ${rows.length} contributions. Analyze at most ${maxSources} at a time${modern ? '' : `: the main post and ${maxSources - 1} comments`}. Remove some from the text.`;
    const chars = (row: DraftSource) => Array.from(row.text.trim()).length;
    if (
      rows.some((row) => chars(row) > maxChars) ||
      rows.reduce((sum, row) => sum + chars(row), 0) > maxTotal
    )
      return 'The text exceeds the service character limit. Shorten it.';
    return tokenProblem(rows, tokenLimits);
  }
  function loadExample() {
    const draft = draftFrom(DISCUSSION_EXAMPLE);
    kept.current = draft;
    setRaw(draft.text);
    setFocusMode('main');
    setError('');
  }
  async function analyze(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !capabilities?.enabled || invalid) return;
    try {
      const draft = kept.current?.text === raw ? kept.current : null;
      const rows = draft?.rows ?? parseDiscussion(raw);
      const problem = sizeProblem(rows);
      if (problem) {
        setError(problem);
        return;
      }
      const payload = inputRequest(
        rows,
        draft?.reference ?? initial?.reference_date ?? '',
        draft?.timeZone ?? initial?.time_zone ?? browserTimeZone(),
      );
      if (!isDiscussionRequest(payload))
        throw new Error(
          'Check that every contribution has an author label and text.',
        );
      setError('');
      await onSubmit(payload);
    } catch (failure) {
      setError((failure as Error).message);
    }
  }
  return (
    <form
      className="discussion-input discussion-import"
      onSubmit={(event) => void analyze(event)}
    >
      <fieldset disabled={busy || !capabilities?.enabled}>
        <section className="discussion-paste">
          <ChatPasteBox
            id="discussion-paste-text"
            label="Paste the post and comments"
            value={raw}
            onChange={(next) => {
              setRaw(next);
              setError('');
            }}
            onLoadExample={loadExample}
            placeholder={
              'Post author: The original economic argument…\n\nAlex: I agree because…\n\nSam: I see it differently…'
            }
          />
          {modern && (
            <label className="discussion-main-choice">
              <input
                type="checkbox"
                checked={focusMode === 'main'}
                onChange={(event) =>
                  setFocusMode(event.target.checked ? 'main' : 'infer')
                }
              />{' '}
              First contribution is the original post
            </label>
          )}
          <p className="demo-note">
            {modern
              ? `Up to ${maxSources} contributions at a time.${focusMode === 'infer' ? ' We will suggest a shared topic from all comments.' : ' Uncheck if you only have comments.'}`
              : `The first contribution is the main post; up to ${maxSources - 1} comments can follow.`}
          </p>
          {raw && invalid && (
            <p className="notice error" role="alert">
              {invalid}
            </p>
          )}
          <div className="input-bottom">
            <button
              type="submit"
              className="primary"
              disabled={!raw.trim() || !!invalid || busy}
            >
              {busy ? 'Submitting discussion…' : 'Analyze live discussion'}{' '}
              <ArrowRight size={17} />
            </button>
          </div>
        </section>
      </fieldset>
      {error && (
        <p role="alert" className="notice error">
          {error}
        </p>
      )}
    </form>
  );
}
