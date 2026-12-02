'use client';
import { CHECKPOINT_CAPTIONS } from './captions';
import { CheckpointBack, CheckpointFront } from './CheckpointScene';
import { useRotatingCaption } from './useRotatingCaption';

/**
 * Loading scene while a claim is analyzed: the submitted claim rides a
 * boarding-pass card into a small X-ray checkpoint. It is decoration around an
 * honest status line; it reports no progress, timing or verdict, and it never
 * delays the results, which replace it as soon as they arrive.
 */
export default function ClaimCheckpoint({
  claim,
  status = 'Analyzing your claim',
}: {
  claim: string;
  status?: string;
}) {
  const caption = useRotatingCaption(CHECKPOINT_CAPTIONS.length);
  return (
    <section className="panel checkpoint" aria-label="Claim screening">
      <output className="checkpoint-status">
        <span className="checkpoint-status-dot" aria-hidden="true" />
        {status}
      </output>
      {/* No value: the service reports no intermediate progress. */}
      <progress className="sr-only" aria-label="Analyzing claim" />
      <div className="checkpoint-frame">
        <div className="checkpoint-stage">
          <CheckpointBack />
          <div className="checkpoint-card">
            <div className="checkpoint-card-main">
              <span className="checkpoint-card-label">Claim</span>
              <p className="checkpoint-card-text">{claim}</p>
            </div>
            <span className="checkpoint-card-stub" aria-hidden="true">
              <span />
            </span>
          </div>
          <CheckpointFront />
        </div>
      </div>
      {/* Not a live region: the rotating jokes are not announced. */}
      <p
        key={caption.index}
        className={`checkpoint-caption${caption.leaving ? ' is-leaving' : ''}`}
      >
        {CHECKPOINT_CAPTIONS[caption.index]}
      </p>
    </section>
  );
}
