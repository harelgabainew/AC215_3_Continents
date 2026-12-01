'use client';
import {
  useRef,
  useState,
  type ComponentProps,
  type SyntheticEvent,
} from 'react';
import { ArrowRight, RotateCcw } from 'lucide-react';
import type DiscussionStructuredInput from './DiscussionStructuredInput';
import { isDiscussionRequest } from '@/api/discussion-contracts';
import { DISCUSSION_EXAMPLE } from './discussion-example';
import AuthorAvatar from './AuthorAvatar';
import {
  CLASSIFIER_LIMITS,
  IMPORT_LIMITS,
  countTokens,
  mergeNext,
  parseDiscussion,
  rawProblem,
  reviewedRequest,
  splitSource,
  tokenProblem,
  type DraftSource,
  type ImportFormat,
} from './discussion-import';

export default function DiscussionImport({
  capabilities,
  busy,
  onSubmit,
}: ComponentProps<typeof DiscussionStructuredInput>) {
  const [raw, setRaw] = useState('');
  const [format, setFormat] = useState<ImportFormat>('auto');
  const [rows, setRows] = useState<DraftSource[]>([]);
  const parsedFrom = useRef<{ raw: string; format: ImportFormat } | null>(null);
  const [mainId, setMainId] = useState('post');
  const [focusMode, setFocusMode] = useState<
    'infer' | 'main' | 'topic' | 'facts'
  >('infer');
  const [topic, setTopic] = useState('');
  const modern = !!capabilities?.preparation_enabled;
  const [reviewing, setReviewing] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [reference, setReference] = useState('');
  const [timeZone, setTimeZone] = useState(
    new Intl.DateTimeFormat().resolvedOptions().timeZone,
  );
  const [error, setError] = useState('');
  const cursor = useRef<Record<string, number>>({});
  const nextId = useRef(1);
  const heading = useRef<HTMLHeadingElement>(null);
  const maxSources = Math.min(5, capabilities?.limits.max_sources ?? 5);
  const maxChars = capabilities?.limits.max_source_characters ?? 8000;
  const maxTotal = capabilities?.limits.max_total_characters ?? 16000;
  const tokenLimits = {
    sourceTokens:
      capabilities?.limits.max_source_tokens ?? CLASSIFIER_LIMITS.sourceTokens,
    totalTokens:
      capabilities?.limits.max_total_tokens ?? CLASSIFIER_LIMITS.totalTokens,
  };
  const selected = rows.filter((row) => row.included);
  const tokens = selected.reduce((sum, row) => sum + countTokens(row.text), 0);
  const chars = selected.reduce(
    (sum, row) => sum + Array.from(row.text.trim()).length,
    0,
  );
  function inputRequest(sourceRows = rows) {
    const selected = sourceRows.filter((row) => row.included);
    if (!modern)
      return reviewedRequest(sourceRows, mainId, reference, timeZone);
    if (focusMode === 'main') {
      const legacy = reviewedRequest(sourceRows, mainId, reference, timeZone);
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
      comments: selected.map((row) => ({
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
  function reviewProblem(): string | null {
    if (
      (!modern || focusMode === 'main') &&
      !selected.some((row) => row.id === mainId)
    )
      return 'Include and select the original main post.';
    if (selected.length > maxSources)
      return `Select at most ${maxSources} contributions${modern ? '' : `: one main post and ${maxSources - 1} comments`}. All excluded comments stay in this draft.`;
    if (
      chars > maxTotal ||
      selected.some((row) => Array.from(row.text.trim()).length > maxChars)
    )
      return 'The selected text exceeds the service character limit. Shorten it or select fewer comments.';
    const problem = tokenProblem(selected, tokenLimits);
    if (problem) return problem;
    const request = inputRequest();
    if (!isDiscussionRequest(request))
      return 'Check every selected author and text, the date and time zone. Replies must point to an earlier selected contribution.';
    return null;
  }
  const problem = reviewing ? reviewProblem() : null;
  function change(next: DraftSource[]) {
    setRows(next);
    setConfirmed(false);
    setError('');
  }
  function update(id: string, patch: Partial<DraftSource>) {
    change(rows.map((row) => (row.id === id ? { ...row, ...patch } : row)));
  }
  function review() {
    try {
      if (
        !rows.length ||
        parsedFrom.current?.raw !== raw ||
        parsedFrom.current?.format !== format
      ) {
        const parsed = parseDiscussion(raw, format);
        change(parsed);
        setMainId(parsed[0].id);
        parsedFrom.current = { raw, format };
      }
      setReviewing(true);
      setTimeout(() => heading.current?.focus(), 0);
    } catch (failure) {
      setError((failure as Error).message);
    }
  }
  function loadExample() {
    const sources = [
      DISCUSSION_EXAMPLE.main_post!,
      ...DISCUSSION_EXAMPLE.comments,
    ];
    const text = sources
      .map((source) => `${source.author}: ${source.text}`)
      .join('\n\n');
    setRaw(text);
    setFormat('auto');
    setFocusMode('main');
    setMainId('post');
    setReference(DISCUSSION_EXAMPLE.reference_date ?? '');
    setTimeZone(DISCUSSION_EXAMPLE.time_zone);
    setReviewing(false);
    change(
      sources.map((source) => ({ ...source, included: true, origins: [] })),
    );
    parsedFrom.current = { raw: text, format: 'auto' };
  }
  async function analyzeDirect() {
    if (busy || !capabilities?.enabled) return;
    try {
      const parsed =
        parsedFrom.current?.raw === raw &&
        parsedFrom.current?.format === format &&
        rows.length
          ? rows
          : parseDiscussion(raw, format);
      const chosen = parsed.filter((row) => row.included);
      const issue =
        chosen.length > maxSources
          ? `Select at most ${maxSources} contributions. Your full paste is preserved.`
          : tokenProblem(chosen, tokenLimits);
      if (issue) {
        setRows(parsed);
        parsedFrom.current = { raw, format };
        setReviewing(true);
        setError(issue);
        return;
      }
      const payload = inputRequest(parsed);
      if (!isDiscussionRequest(payload))
        throw new Error(
          'Check the comment boundaries, authors and size limits using Edit comments.',
        );
      setError('');
      await onSubmit(payload);
    } catch (failure) {
      setError((failure as Error).message);
    }
  }
  async function submit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    if (
      !reviewing ||
      (!modern && !confirmed) ||
      problem ||
      busy ||
      !capabilities?.enabled
    )
      return;
    await onSubmit(inputRequest());
  }
  return (
    <form
      className="discussion-input discussion-import"
      onSubmit={(event) => void submit(event)}
    >
      <fieldset disabled={busy || !capabilities?.enabled}>
        {!reviewing ? (
          <section className="discussion-paste">
            <div className="discussion-paste-heading">
              <label className="field-label" htmlFor="discussion-paste-text">
                Paste the post and comments
              </label>
              <button
                type="button"
                className="text-button"
                onClick={loadExample}
              >
                <RotateCcw size={14} /> Load example
              </button>
            </div>
            <p className="demo-note" id="discussion-paste-help">
              Copy the original post and its replies together. Use “Name:
              comment” or leave a blank line between contributions. You can
              correct the split before analysis.
            </p>
            <textarea
              id="discussion-paste-text"
              aria-describedby="discussion-paste-help"
              value={raw}
              onChange={(event) => {
                setRaw(event.target.value);
                setFocusMode('infer');
                setError('');
                setConfirmed(false);
              }}
              placeholder={
                'Post author: The original economic argument…\n\nAlex: I agree because…\n\nSam: I see it differently…'
              }
              rows={10}
            />
            <details className="live-disclosure input-option">
              <summary>Adjust comment boundaries (optional)</summary>
              <div className="discussion-paste-options">
                <label htmlFor="discussion-paste-format">
                  Separate contributions by
                </label>
                <select
                  id="discussion-paste-format"
                  value={format}
                  onChange={(event) => {
                    setFormat(event.target.value as ImportFormat);
                    setConfirmed(false);
                  }}
                >
                  <option value="auto">Author labels, or blank lines</option>
                  <option value="paragraphs">Blank lines</option>
                  <option value="lines">Every line</option>
                </select>
              </div>
            </details>
            <p className="demo-note">
              {modern
                ? `Analyze up to ${maxSources} selected comments at a time. A main post is optional.`
                : `Analyze one main post and up to ${maxSources - 1} comments at a time. If you only copied replies, include the original post too.`}{' '}
              Larger pastes can be reviewed and selected here.
            </p>
            {rows.length > 0 && (
              <p className="demo-note">
                Changing the pasted text or separation method replaces your
                review edits. With the same text and method, Review comments
                returns to your existing review.
              </p>
            )}
            {raw && rawProblem(raw) && (
              <p className="notice error" role="alert">
                {rawProblem(raw)}
              </p>
            )}
            <div className="input-bottom">
              {modern && (
                <button
                  type="button"
                  className="primary"
                  disabled={!raw.trim() || !!rawProblem(raw) || busy}
                  onClick={() => void analyzeDirect()}
                >
                  Analyze live discussion <ArrowRight size={17} />
                </button>
              )}
              <button
                type="button"
                className={modern ? 'text-button' : 'primary'}
                disabled={!raw.trim() || !!rawProblem(raw)}
                onClick={review}
              >
                {modern ? 'Edit comments (optional)' : 'Review comments'}{' '}
                <ArrowRight size={17} />
              </button>
            </div>
          </section>
        ) : (
          <>
            <div className="discussion-paste-heading">
              <h2 ref={heading} tabIndex={-1}>
                Review the discussion
              </h2>
              <button
                className="text-button"
                type="button"
                onClick={() => {
                  setReviewing(false);
                  setConfirmed(false);
                }}
              >
                Back to paste
              </button>
            </div>
            {modern && (
              <fieldset className="panel">
                <legend>Discussion topic</legend>
                <label>
                  <input
                    type="radio"
                    name="topic-mode"
                    checked={focusMode === 'infer'}
                    onChange={() => {
                      setFocusMode('infer');
                      setConfirmed(false);
                    }}
                  />{' '}
                  No main post or title — suggest a topic from all selected
                  comments
                </label>
                <label>
                  <input
                    type="radio"
                    name="topic-mode"
                    checked={focusMode === 'topic'}
                    onChange={() => {
                      setFocusMode('topic');
                      setConfirmed(false);
                    }}
                  />{' '}
                  I have a title or topic
                </label>
                {focusMode === 'topic' && (
                  <input
                    aria-label="Discussion title or topic"
                    maxLength={8000}
                    value={topic}
                    onChange={(e) => {
                      setTopic(e.target.value);
                      setConfirmed(false);
                    }}
                  />
                )}
                <label>
                  <input
                    type="radio"
                    name="topic-mode"
                    checked={focusMode === 'facts'}
                    onChange={() => {
                      setFocusMode('facts');
                      setConfirmed(false);
                    }}
                  />{' '}
                  Check facts without comparing sides
                </label>
                <p className="demo-note">
                  You can also choose an actual main post below. An inferred
                  topic is shown for your review before comparison.
                </p>
              </fieldset>
            )}
            <p className="demo-note">
              {modern
                ? 'Review all selected comments. If there is an actual main post, select it below. Check the authors and text, and select what to analyze.'
                : 'The first entry is suggested as the main post. Choose the actual original post, check the authors and text, and select what to analyze.'}{' '}
              Author labels are supplied names, not verified identities.
            </p>
            <output className="discussion-import-count">
              {selected.length} of {rows.length} contributions selected ·{' '}
              {tokens} / {tokenLimits.totalTokens} tokens
            </output>
            <div className="discussion-import-rows">
              {rows.map((row, index) => {
                const isMain =
                  (!modern || focusMode === 'main') && row.id === mainId;
                const prior = (
                  modern && focusMode !== 'main'
                    ? rows.slice(0, index)
                    : [
                        rows.find((item) => item.id === mainId),
                        ...rows
                          .slice(0, index)
                          .filter((item) => item.id !== mainId),
                      ]
                ).filter(
                  (item): item is DraftSource =>
                    !!item && item.included && item.id !== row.id,
                );
                const staleReply =
                  row.reply_to &&
                  !prior.some((item) => item.id === row.reply_to);
                return (
                  <section
                    className={`source-card${isMain ? ' is-main' : ''}${!row.included ? ' is-excluded' : ''}`}
                    key={row.id}
                    aria-label={`Contribution ${index + 1}`}
                  >
                    <header className="source-card-head">
                      <AuthorAvatar name={row.author} main={isMain} />
                      <div className="source-card-who">
                        <h3 className="source-card-label">
                          {isMain ? 'Main post' : `Contribution ${index + 1}`}
                          {!row.included ? ' · Excluded' : ''}
                        </h3>
                        <label
                          className="sr-only"
                          htmlFor={`import-author-${row.id}`}
                        >
                          Contribution {index + 1} author
                        </label>
                        <input
                          id={`import-author-${row.id}`}
                          className="source-author"
                          value={row.author}
                          onChange={(event) =>
                            update(row.id, { author: event.target.value })
                          }
                        />
                      </div>
                    </header>
                    <label
                      className="sr-only"
                      htmlFor={`import-text-${row.id}`}
                    >
                      Contribution {index + 1} text
                    </label>
                    <textarea
                      id={`import-text-${row.id}`}
                      className="source-text"
                      value={row.text}
                      onChange={(event) =>
                        update(row.id, { text: event.target.value })
                      }
                      onSelect={(event) => {
                        cursor.current[row.id] =
                          event.currentTarget.selectionStart;
                      }}
                    />
                    <div className="discussion-import-controls">
                      <label>
                        <input
                          type="checkbox"
                          checked={row.included}
                          onChange={(event) =>
                            update(row.id, { included: event.target.checked })
                          }
                        />{' '}
                        Include contribution {index + 1}
                      </label>
                      <label>
                        <input
                          type="radio"
                          name="discussion-main-post"
                          checked={isMain}
                          onChange={() => {
                            setMainId(row.id);
                            setFocusMode('main');
                            change(rows);
                          }}
                        />{' '}
                        Use as main post
                      </label>
                    </div>
                    <details className="live-disclosure">
                      <summary>Adjust boundaries and replies</summary>
                      <p className="demo-note">
                        Put the cursor between two comments to split them.
                        Splitting or merging different authors creates an
                        unnamed contributor; check the name afterward.
                      </p>
                      <div className="discussion-import-controls">
                        <button
                          type="button"
                          className="text-button"
                          disabled={rows.length >= IMPORT_LIMITS.sources}
                          onClick={() => {
                            const next = splitSource(
                              rows,
                              row.id,
                              cursor.current[row.id] ?? 0,
                              `split_${nextId.current++}`,
                            );
                            if (next === rows)
                              setError(
                                'Place the cursor inside the contribution text where the next comment begins.',
                              );
                            else change(next);
                          }}
                        >
                          Split at cursor
                        </button>
                        <button
                          type="button"
                          className="text-button"
                          disabled={index === rows.length - 1}
                          onClick={() => {
                            try {
                              const next = mergeNext(rows, row.id);
                              if (rows[index + 1]?.id === mainId)
                                setMainId(row.id);
                              change(next);
                            } catch (failure) {
                              setError((failure as Error).message);
                            }
                          }}
                        >
                          Merge with next
                        </button>
                      </div>
                      {!isMain && (
                        <>
                          <label
                            className="field-label"
                            htmlFor={`import-reply-${row.id}`}
                          >
                            Contribution {index + 1} replies to
                          </label>
                          <select
                            id={`import-reply-${row.id}`}
                            value={row.reply_to ?? ''}
                            onChange={(event) =>
                              update(row.id, {
                                reply_to: event.target.value || null,
                              })
                            }
                          >
                            <option value="">No explicit reply target</option>
                            {staleReply && (
                              <option value={row.reply_to!}>
                                Unavailable contribution — choose again
                              </option>
                            )}
                            {prior.map((item) => (
                              <option key={item.id} value={item.id}>
                                {(!modern || focusMode === 'main') &&
                                item.id === mainId
                                  ? 'Main post'
                                  : `Contribution ${rows.indexOf(item) + 1}`}{' '}
                                — {item.author}
                              </option>
                            ))}
                          </select>
                        </>
                      )}
                    </details>
                    <p
                      className={`demo-note${countTokens(row.text) > tokenLimits.sourceTokens ? ' import-over-limit' : ''}`}
                    >
                      {countTokens(row.text)} / {tokenLimits.sourceTokens}{' '}
                      tokens · {Array.from(row.text).length} characters
                    </p>
                  </section>
                );
              })}
            </div>
            <details className="live-disclosure">
              <summary>Original pasted text</summary>
              <p className="demo-note">
                Kept unchanged while you review. Only the selected, reviewed
                contributions are sent for analysis. Drafts are not saved after
                leaving this page.
              </p>
              <pre className="discussion-raw">{raw}</pre>
            </details>
            <details className="live-disclosure">
              <summary>Reference date and time zone</summary>
              <div className="input-option-grid">
                <div>
                  <label htmlFor="import-reference">
                    Original discussion date (optional)
                  </label>
                  <input
                    id="import-reference"
                    type="date"
                    value={reference}
                    onChange={(event) => {
                      setReference(event.target.value);
                      setConfirmed(false);
                    }}
                  />
                </div>
                <div>
                  <label htmlFor="import-timezone">Named time zone</label>
                  <input
                    id="import-timezone"
                    value={timeZone}
                    onChange={(event) => {
                      setTimeZone(event.target.value);
                      setConfirmed(false);
                    }}
                  />
                </div>
              </div>
              <p className="demo-note">
                Leave the date blank to use today. Relative phrases are
                interpreted from this date.
              </p>
            </details>
            {problem && (
              <p className="notice error" role="alert">
                {problem}
              </p>
            )}
            {!modern && (
              <label className="discussion-import-confirm">
                <input
                  type="checkbox"
                  checked={confirmed}
                  onChange={(event) => setConfirmed(event.target.checked)}
                />{' '}
                {modern
                  ? 'I reviewed the authors and comment boundaries.'
                  : 'I reviewed the main post, authors and comment boundaries.'}
              </label>
            )}
            <div className="input-bottom">
              <button
                type="submit"
                className="primary"
                disabled={(!modern && !confirmed) || !!problem || busy}
              >
                {busy ? 'Submitting discussion…' : 'Analyze live discussion'}{' '}
                <ArrowRight size={17} />
              </button>
            </div>
          </>
        )}
      </fieldset>
      {error && (
        <p role="alert" className="notice error">
          {error}
        </p>
      )}
    </form>
  );
}
