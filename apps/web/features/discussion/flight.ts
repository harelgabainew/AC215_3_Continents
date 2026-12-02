import { flushSync } from 'react-dom';

/** Class on <html> during a flight; scopes the transition CSS in app/discussion.css. */
const FLYING = 'dcp-flying';
/** A scene tray and the id of the result box it becomes. */
export type Flight = { tray: string; box: string };

const trayCard = (id: string) =>
  document.querySelector<HTMLElement>(
    `.dcp-tray[data-tray="${CSS.escape(id)}"] .dcp-card`,
  );
function tag(element: HTMLElement | null, name: string | null) {
  if (!element) return;
  element.style.setProperty('view-transition-name', name);
  element.style.setProperty(
    'view-transition-class',
    name ? 'dcp-result' : null,
  );
}

/**
 * Apply the status update that publishes results, and animate each tray's
 * card out of the checkpoint scene into the result box the update creates:
 * a contribution's evidence, or a Perspectives report. The update is applied
 * at once; only the visual move is animated. Without view-transition support,
 * with reduced motion or with the scene off screen, the update is applied
 * directly and the box simply appears.
 */
export function flyToResults(flights: Flight[], update: () => void) {
  if (
    typeof document === 'undefined' ||
    typeof document.startViewTransition !== 'function' ||
    window.matchMedia('(prefers-reduced-motion: reduce)').matches ||
    !document.querySelector('.discussion-checkpoint')
  ) {
    update();
    return;
  }
  const root = document.documentElement;
  const name = (i: number) => `dcp-result-${i}`;
  flights.forEach((f, i) => tag(trayCard(f.tray), name(i)));
  root.classList.add(FLYING);
  const transition = document.startViewTransition(() => {
    // The card's snapshot flies; the tray stays behind in the new scene.
    flights.forEach((f) => tag(trayCard(f.tray), null));
    flushSync(update);
    flights.forEach((f, i) => tag(document.getElementById(f.box), name(i)));
  });
  // A skipped transition rejects `ready`; the update has still been applied.
  transition.ready.catch(() => {});
  const done = () => {
    root.classList.remove(FLYING);
    flights.forEach((f) => tag(document.getElementById(f.box), null));
  };
  transition.finished.then(done, done);
}

/**
 * Apply the update that completes Claims & evidence and opens Perspectives,
 * keeping the scene in place while the page around it changes: the live
 * Perspectives flow (or a case-coverage checkpoint) takes the evidence
 * checkpoint's position on screen. Without this, scroll anchoring would
 * follow the results below the scene, which move far up, and jump the page.
 */
export function moveToPerspectives(update: () => void) {
  if (typeof document === 'undefined') {
    update();
    return;
  }
  const scene = () =>
    document
      .querySelector('.pv-flow.is-live, .discussion-checkpoint')
      ?.getBoundingClientRect().top;
  const before = scene();
  const apply = () => {
    flushSync(update);
    const after = scene();
    if (before !== undefined && after !== undefined)
      window.scrollBy(0, after - before);
  };
  if (
    typeof document.startViewTransition !== 'function' ||
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  ) {
    apply();
    return;
  }
  const root = document.documentElement;
  root.classList.add('dcp-switching');
  const transition = document.startViewTransition(apply);
  transition.ready.catch(() => {});
  const done = () => root.classList.remove('dcp-switching');
  transition.finished.then(done, done);
}

/**
 * Whether the person is watching the checkpoint (at least half of it is on
 * screen and no drawer is open) rather than reading results below it. Only
 * then may the page move on to Perspectives by itself.
 */
export function watchingCheckpoint(): boolean {
  if (typeof document === 'undefined') return true;
  if (document.querySelector('[role="dialog"]')) return false;
  const scene = document.querySelector('.discussion-checkpoint');
  if (!scene) return false;
  const box = scene.getBoundingClientRect();
  const visible =
    Math.min(box.bottom, window.innerHeight) - Math.max(box.top, 0);
  return visible >= Math.min(box.height, window.innerHeight) * 0.5;
}

/**
 * Switch between Claims & evidence and Perspectives: the content slides in
 * from the side of the step it belongs to while the sticky switch stays put.
 * `after` runs once the new view is rendered (to restore its scroll).
 */
export function slideBetweenViews(
  direction: 'forward' | 'back',
  update: () => void,
  after: () => void,
) {
  if (
    typeof document === 'undefined' ||
    typeof document.startViewTransition !== 'function' ||
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  ) {
    flushSync(update);
    after();
    return;
  }
  const root = document.documentElement;
  const classes = ['dcp-tabbing', `dcp-tabbing-${direction}`];
  root.classList.add(...classes);
  const transition = document.startViewTransition(() => {
    flushSync(update);
    after();
  });
  transition.ready.catch(() => {});
  const done = () => root.classList.remove(...classes);
  transition.finished.then(done, done);
}

/**
 * Apply an update that changes content above the reader (the checkpoint
 * leaving, a notice appearing) without moving what they are reading: the
 * first result card still on screen keeps its position. Browsers without
 * scroll anchoring (Safari) need this; where anchoring already held the card
 * in place the correction is zero.
 */
export function keepInPlace(update: () => void) {
  if (typeof document === 'undefined') {
    update();
    return;
  }
  const anchor = [
    ...document.querySelectorAll<HTMLElement>(
      '.discussion-contribution, .discussion-role',
    ),
  ].find((el) => el.getBoundingClientRect().bottom > 0);
  const before = anchor?.getBoundingClientRect().top;
  flushSync(update);
  if (anchor?.isConnected && before !== undefined)
    window.scrollBy(0, anchor.getBoundingClientRect().top - before);
}
