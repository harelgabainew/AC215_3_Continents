import { flushSync } from 'react-dom';

/** Class on <html> during the handoff; scopes the transition CSS in app/checkpoint.css. */
const HANDOFF = 'cp-handoff';

/**
 * Apply the state update that replaces the claim-screening scene with results,
 * and animate the swap with a view transition: the claim card leaves the
 * scanner and settles as the argument quote while the page crossfades.
 *
 * The update is applied on the next frame and the results are live at once;
 * only the visual swap is animated (about 0.6 s), so nothing waits for the
 * scene. Without view-transition support, with reduced motion, or when the
 * scene is not on screen, the update is applied directly.
 */
export function handOffToResults(update: () => void) {
  if (
    typeof document === 'undefined' ||
    typeof document.startViewTransition !== 'function' ||
    window.matchMedia('(prefers-reduced-motion: reduce)').matches ||
    !document.querySelector('.checkpoint')
  ) {
    update();
    return;
  }
  const root = document.documentElement;
  root.classList.add(HANDOFF);
  const transition = document.startViewTransition(() => flushSync(update));
  // A skipped transition rejects `ready`; the update has still been applied.
  transition.ready.catch(() => {});
  const done = () => root.classList.remove(HANDOFF);
  transition.finished.then(done, done);
}
