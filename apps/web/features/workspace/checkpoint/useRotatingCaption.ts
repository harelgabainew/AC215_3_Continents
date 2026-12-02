import { useEffect, useState } from 'react';
import { CAPTION_FADE_MS, CAPTION_INTERVAL_MS, captionDeck } from './captions';

/**
 * One of `count` captions at a time, shuffled; frozen on the first one when
 * motion is reduced. Shared by the claim and discussion screening scenes.
 */
export function useRotatingCaption(count: number) {
  const [caption, setCaption] = useState({ index: 0, leaving: false });
  useEffect(() => {
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return;
    const next = captionDeck(count);
    let swap: ReturnType<typeof setTimeout> | undefined;
    const rotate = setInterval(() => {
      setCaption((c) => ({ ...c, leaving: true }));
      swap = setTimeout(
        () => setCaption({ index: next(), leaving: false }),
        CAPTION_FADE_MS,
      );
    }, CAPTION_INTERVAL_MS);
    return () => {
      clearInterval(rotate);
      clearTimeout(swap);
    };
  }, [count]);
  return caption;
}
