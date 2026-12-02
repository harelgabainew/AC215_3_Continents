import type { ReactNode } from 'react';
import AuthorAvatar, { authorTone } from './AuthorAvatar';

/**
 * A submitted discussion, read-only, drawn exactly like the input chat box
 * (ChatPasteBox): the same compose frame, avatars, bubbles and coloured
 * “Name:” labels, with one bubble per contribution.
 */
export default function ChatTranscript({
  sources,
  action,
}: {
  sources: readonly { id: string; author: string; text: string }[];
  /** Shown at the right of the bar. */
  action?: ReactNode;
}) {
  return (
    <section
      className="compose-box chat-transcript-box"
      aria-label="Original discussion"
    >
      <div className="compose-bar">
        <span className="compose-label">
          Discussion
          <span className="compose-count">
            {' '}
            · {sources.length}{' '}
            {sources.length === 1 ? 'contribution' : 'contributions'}
          </span>
        </span>
        {action}
      </div>
      <ol className="compose-canvas chat-transcript">
        {sources.map((source, index) => (
          <li key={source.id} className="chat-line">
            {index === 0 || sources[index - 1].author !== source.author ? (
              <span className="compose-avatar">
                <AuthorAvatar name={source.author} />
              </span>
            ) : (
              <span aria-hidden="true" />
            )}
            <p className="compose-bubble chat-line-bubble">
              <span className={`chat-name tone-${authorTone(source.author)}`}>
                {source.author}:
              </span>{' '}
              {source.text}
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}
