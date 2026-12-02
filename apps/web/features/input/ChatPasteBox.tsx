'use client';
import {
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { RotateCcw } from 'lucide-react';
import AuthorAvatar, { authorTone } from './AuthorAvatar';
import { chatSegments, type ChatSegment } from './discussion-import';

const MIN_HEIGHT = 260;
const MAX_HEIGHT = 560;

type Bubble = {
  top: number;
  left: number;
  width: number;
  height: number;
  author: string;
  avatar: boolean;
};

/**
 * The one discussion text box, always drawn as a chat. It is an ordinary
 * textarea for pasting, typing and editing; a mirror of its text sits under
 * it with the same layout, colours the “Name:” labels, and places a bubble
 * and avatar around each contribution, split exactly as it will be submitted
 * (unlabeled contributions get a “?” avatar). The textarea's own text is
 * transparent, so caret, selection, undo and paste stay native and the text
 * is never rewritten. While empty, the placeholder is drawn as a faded chat.
 */
export default function ChatPasteBox({
  id,
  label,
  value,
  placeholder,
  onChange,
  onLoadExample,
}: {
  id: string;
  label: string;
  value: string;
  placeholder: string;
  onChange: (value: string) => void;
  onLoadExample: () => void;
}) {
  const empty = !value;
  const shown = empty ? placeholder : value;
  const segments = useMemo(() => chatSegments(shown) ?? [], [shown]);
  const area = useRef<HTMLTextAreaElement>(null);
  const layer = useRef<HTMLDivElement>(null);
  const mirror = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  const [fonts, setFonts] = useState(0);
  const [bubbles, setBubbles] = useState<Bubble[]>([]);

  useEffect(() => {
    const ta = area.current;
    if (!ta) return;
    const observer = new ResizeObserver(() => setWidth(ta.clientWidth));
    observer.observe(ta);
    // Web fonts change line wrapping once they load.
    void document.fonts?.ready.then(() => setFonts((n) => n + 1));
    return () => observer.disconnect();
  }, []);

  // Grow with the text up to a cap; past it, the textarea scrolls and the
  // drawn layer follows its scroll position.
  useLayoutEffect(() => {
    const ta = area.current;
    if (!ta) return;
    ta.style.height = 'auto';
    ta.style.height = `${Math.min(Math.max(ta.scrollHeight, MIN_HEIGHT), MAX_HEIGHT)}px`;
    follow(layer.current, ta);
  }, [value, width, fonts]);

  // Measure each contribution's lines in the mirror to place its bubble.
  useLayoutEffect(() => {
    const box = layer.current?.getBoundingClientRect();
    const spans = mirror.current?.querySelectorAll('[data-segment]');
    if (!box || !spans) return;
    const next: Bubble[] = [];
    spans.forEach((span, i) => {
      const lines = [...span.getClientRects()].filter((r) => r.width > 0);
      if (!lines.length) return;
      const left = Math.min(...lines.map((r) => r.left)) - box.left;
      const right = Math.max(...lines.map((r) => r.right)) - box.left;
      const top = lines[0].top - box.top;
      const author = segments[i].author;
      next.push({
        top,
        left,
        width: right - left,
        height: lines.at(-1)!.bottom - box.top - top,
        author,
        avatar: i === 0 || !author || segments[i - 1].author !== author,
      });
    });
    setBubbles(next);
  }, [segments, width, fonts]);

  return (
    <div className={`compose-box paste-box${empty ? ' is-empty' : ''}`}>
      <div className="compose-bar">
        <span className="compose-label">
          Discussion
          <span className="compose-count" aria-live="polite">
            {empty
              ? ''
              : ` · ${segments.length} ${segments.length === 1 ? 'contribution' : 'contributions'}`}
          </span>
        </span>
        <button type="button" className="text-button" onClick={onLoadExample}>
          <RotateCcw size={14} /> Load example
        </button>
      </div>
      <div className="compose-canvas chat-field">
        <div className="chat-layer" aria-hidden="true">
          <div ref={layer} className="chat-layer-content">
            {bubbles.map((b, i) => (
              <span
                key={`bubble:${i}`}
                className="compose-bubble chat-bubble"
                style={{
                  top: b.top - 5,
                  left: b.left - 11,
                  width: b.width + 22,
                  height: b.height + 10,
                }}
              />
            ))}
            {bubbles.map(
              (b, i) =>
                b.avatar && (
                  <span
                    key={`avatar:${i}`}
                    className="compose-avatar chat-avatar"
                    style={{ top: b.top - 3 }}
                  >
                    <AuthorAvatar name={b.author} />
                  </span>
                ),
            )}
            <div
              ref={mirror}
              className="chat-mirror"
              style={{ width: width || undefined }}
            >
              {mirrorText(shown, segments)}
            </div>
          </div>
        </div>
        <textarea
          ref={area}
          id={id}
          aria-label={label}
          value={value}
          placeholder={placeholder}
          rows={1}
          spellCheck
          onScroll={(event) => follow(layer.current, event.currentTarget)}
          onChange={(event) => onChange(event.target.value)}
        />
      </div>
    </div>
  );
}

/** Keep the drawn layer under the textarea's text when it scrolls. */
function follow(layer: HTMLElement | null, area: HTMLTextAreaElement) {
  if (layer) layer.style.transform = `translateY(${-area.scrollTop}px)`;
}

/** The text exactly as typed, with each contribution and its name marked. */
function mirrorText(value: string, segments: ChatSegment[]) {
  const parts: ReactNode[] = [];
  let at = 0;
  segments.forEach((s, i) => {
    if (s.start > at) parts.push(value.slice(at, s.start));
    parts.push(
      <span key={i} data-segment={i}>
        {s.labelEnd > s.start && (
          <span className={`chat-name tone-${authorTone(s.author)}`}>
            {value.slice(s.start, s.labelEnd)}
          </span>
        )}
        {value.slice(s.labelEnd, s.end)}
      </span>,
    );
    at = s.end;
  });
  // A trailing line break needs a character after it to take up a line.
  parts.push(`${value.slice(at)}​`);
  return parts;
}
