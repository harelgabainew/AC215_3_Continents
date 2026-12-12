'use client';
import { useMemo, useState, type ReactNode, type SyntheticEvent } from 'react';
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
  /** Service status, shown beside the submit button. */
  status?: ReactNode;
};

/**
 * A discussion as "Name: comment" text, plus the parts text cannot carry:
 * its rows with reply targets, its reference date, time zone and comparison.
 */
function draftFrom(request: DiscussionRequest) {
  const sources = [
    ...(request.main_post ? [request.main_post] : []),
    ...request.comments,
  ];
  const topic =
    request.focus && !request.focus.source_id ? request.focus.text : null;
  const focusMode = request.facts_only
    ? 'facts'
    : topic !== null
      ? 'topic'
      : request.main_post
        ? 'main'
        : 'infer';
  return {
    text: sources.map((s) => `${s.author}: ${s.text}`).join('\n\n'),
    rows: sources.map((s) => ({ ...s, included: true, origins: [] })),
    reference: request.reference_date ?? '',
    timeZone: request.time_zone,
    focusMode,
    topic: topic ?? '',
  };
}
const browserTimeZone = () =>
  new Intl.DateTimeFormat().resolvedOptions().timeZone;
const exampleDraft = draftFrom(DISCUSSION_EXAMPLE);

/**
 * Discussion input: paste or write the discussion in one box, then analyze
 * it. Contributions are split locally (see discussion-import.ts). The first
 * contribution is the original post for a new discussion.
 */
export default function DiscussionImport({
  capabilities,
  busy,
  initial,
  onSubmit,
  status,
}: DiscussionInputProps) {
  // The box opens with the example, or with the submitted discussion being
  // edited. That draft's rows (reply targets), date and time zone are used
  // while its text is unchanged; other text uses today and this browser's
  // time zone, except an edited job, which keeps its own date and zone.
  const [draft, setDraft] = useState(() =>
    draftFrom(initial ?? DISCUSSION_EXAMPLE),
  );
  const [raw, setRaw] = useState(draft.text);
  const { focusMode, topic } = draft;
  const saved = draft.text === raw ? draft : null;
  const showingExample =
    raw === exampleDraft.text &&
    saved?.reference === exampleDraft.reference &&
    saved?.timeZone === exampleDraft.timeZone;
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
  const { rows, invalid } = useMemo(() => {
    try {
      if (saved) {
        const invalid = rawProblem(raw);
        return { rows: invalid ? null : saved.rows, invalid };
      }
      return { rows: parseDiscussion(raw), invalid: null };
    } catch (failure) {
      return { rows: null, invalid: (failure as Error).message };
    }
  }, [raw, saved]);
  const contributionProblem =
    rows && rows.length > maxSources
      ? `This discussion has ${rows.length} contributions. Remove ${rows.length - maxSources} to meet the limit of ${maxSources}.`
      : null;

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
    const chars = (row: DraftSource) => Array.from(row.text.trim()).length;
    if (
      rows.some((row) => chars(row) > maxChars) ||
      rows.reduce((sum, row) => sum + chars(row), 0) > maxTotal
    )
      return 'The text exceeds the service character limit. Shorten it.';
    return tokenProblem(rows, tokenLimits);
  }
  function loadExample() {
    const example = draftFrom(DISCUSSION_EXAMPLE);
    setDraft(example);
    setRaw(example.text);
    setError('');
  }
  async function analyze(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !capabilities?.enabled || !rows || contributionProblem) return;
    try {
      const problem = sizeProblem(rows);
      if (problem) {
        setError(problem);
        return;
      }
      const payload = inputRequest(
        rows,
        saved?.reference ?? initial?.reference_date ?? '',
        saved?.timeZone ?? initial?.time_zone ?? browserTimeZone(),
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
          {showingExample && (
            <aside
              className="discussion-example"
              aria-label="About this example"
            >
              <p className="discussion-example-kicker">The AI economy debate</p>
              <h3>AI boom: better jobs or bigger bills?</h3>
              <p>
                Four fictional voices. Two for faster adoption, two against.
                Explore their arguments using economic data available in
                December 2026.
              </p>
              <ul aria-label="Topics in this discussion">
                <li>Productivity</li>
                <li>Jobs &amp; retraining</li>
                <li>Household costs</li>
              </ul>
            </aside>
          )}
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
          {raw && (invalid || contributionProblem) && (
            <p className="notice error" role="alert">
              {invalid || contributionProblem}
            </p>
          )}
        </section>
      </fieldset>
      {/* Outside the fieldset so the status's Retry stays usable while the
          service is unavailable. */}
      <div className="input-bottom input-submit">
        {status}
        <button
          type="submit"
          className="primary"
          disabled={
            !capabilities?.enabled || !rows || !!contributionProblem || busy
          }
        >
          {busy ? 'Submitting discussion…' : 'Analyze discussion'}{' '}
          <ArrowRight size={17} />
        </button>
      </div>
      {error && (
        <p role="alert" className="notice error">
          {error}
        </p>
      )}
    </form>
  );
}
