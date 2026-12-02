/**
 * Rotating captions for the claim-screening loading scene. They are jokes
 * about checking in general, never statements about the submitted claim.
 */
export const CHECKPOINT_CAPTIONS = [
  'Please remove any hidden assumptions from your pockets.',
  'Checking for undeclared assumptions.',
  'Your emotional attachment to this claim may require additional screening.',
  'Correlation and causation must travel separately.',
  'Checking whether the percentages brought their denominators.',
  'Inspecting the chart beyond the screenshot.',
  'Looking for any conveniently omitted years.',
] as const;

/** How long each caption stays readable before the next one fades in. */
export const CAPTION_INTERVAL_MS = 5500;
/** Fade-out length; matches `cp-caption-out` in app/checkpoint.css. */
export const CAPTION_FADE_MS = 350;

/**
 * Shuffle-bag order over `count` captions: each round shows every caption
 * once, and a caption never follows itself, including across rounds.
 * `first` is the caption already on screen when the deck starts.
 */
export function captionDeck(
  count: number,
  first = 0,
  random: () => number = Math.random,
): () => number {
  let bag: number[] = [];
  let last = first;
  return () => {
    if (!bag.length) {
      bag = Array.from({ length: count }, (_, i) => i);
      for (let i = bag.length - 1; i > 0; i--) {
        const j = Math.floor(random() * (i + 1));
        [bag[i], bag[j]] = [bag[j], bag[i]];
      }
      if (count > 1 && bag[0] === last) bag.push(bag.shift() as number);
    }
    last = bag.shift() as number;
    return last;
  };
}
