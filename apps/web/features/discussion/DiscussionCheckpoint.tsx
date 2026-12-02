'use client';
import { useState, type CSSProperties, type ReactNode } from 'react';
import { Scale, ThumbsDown, ThumbsUp } from 'lucide-react';
import type { DiscussionJob } from '@/api/discussion-contracts';
import AuthorAvatar from '@/features/input/AuthorAvatar';
import {
  CheckpointBack,
  CheckpointFront,
} from '@/features/workspace/checkpoint/CheckpointScene';
import { useRotatingCaption } from '@/features/workspace/checkpoint/useRotatingCaption';
import {
  PERSPECTIVE_CAPTIONS,
  REPORT_LABELS,
  SCREENING_CAPTIONS,
  SCREENING_LABELS,
  perspectivesScene,
  screeningScene,
  type ReportId,
  type ScreeningSlot,
} from './screening';

type SceneTray = {
  id: string;
  slot: ScreeningSlot;
  /** Position in the collection stack, or -1. */
  stacked: number;
  /** Finished with a gap the server reported (amber completion mark). */
  gaps: boolean;
  avatar: ReactNode;
  label: string;
  lead?: string;
  text: string;
};
type RosterEntry = {
  id: string;
  avatar: ReactNode;
  name: string;
  tone: 'waiting' | 'active' | 'done' | 'gaps';
  state: string;
};

/**
 * The discussion checkpoint: the Single claim scene with one tray per item.
 * Trays queue at the scanner, the item the server is working on sits inside
 * it, and finished trays stack after it. Every move follows a stage status
 * the server reported; each new arrival replays the checkpoint's entrance
 * (the officer looks and adjusts the glasses, the curtain swings). It never
 * estimates time or shows a finding.
 */
function Checkpoint({
  label,
  status,
  count,
  progress,
  trays,
  waitingHidden,
  folder,
  arrival,
  rosterLabel,
  roster,
  captions,
  note,
}: {
  label: string;
  status: string;
  count: string;
  progress: { value: number; max: number; label: string };
  trays: SceneTray[];
  waitingHidden: number;
  /** Shown in the scanner once every tray is through (evidence assembly). */
  folder?: ReactNode;
  arrival: string;
  rosterLabel: string;
  roster: RosterEntry[];
  captions: readonly string[];
  note: string;
}) {
  const caption = useRotatingCaption(captions.length);
  // The tray in the scanner when the scene appeared arrives from off-screen,
  // like the claim card; later ones only step in from the scanner mouth.
  const [firstArrival] = useState(arrival);
  const stage = [
    'checkpoint-stage',
    arrival === firstArrival ? 'is-first' : '',
    folder ? 'is-assembling' : '',
  ].join(' ');
  return (
    <section
      className="panel checkpoint discussion-checkpoint"
      aria-label={label}
    >
      <div className="dcp-status-row">
        <output className="checkpoint-status">
          <span className="checkpoint-status-dot" aria-hidden="true" />
          {status}
        </output>
        <span className="dcp-count">{count}</span>
      </div>
      <progress
        className="sr-only"
        aria-label={progress.label}
        value={progress.value}
        max={progress.max}
      />
      {/* Decorative: the status line and the list below carry the same facts. */}
      <div className="checkpoint-frame" aria-hidden="true">
        <div className={stage}>
          <CheckpointBack key={`back:${arrival}`} />
          {trays.map((tray) => (
            <div
              key={tray.id}
              className={`dcp-tray is-${tray.slot}`}
              data-tray={tray.id}
            >
              {tray.slot === 'scan' && (
                <span className="dcp-tucked">
                  <span className="dcp-tucked-q">?</span>
                </span>
              )}
              <div className="checkpoint-card dcp-card">
                <div className="checkpoint-card-main">
                  <span className="checkpoint-card-label">
                    {tray.avatar}
                    <span>{tray.label}</span>
                  </span>
                  <p className="checkpoint-card-text">
                    {tray.lead && <strong>{tray.lead}</strong>} {tray.text}
                  </p>
                </div>
                <span className="checkpoint-card-stub">
                  <span />
                </span>
              </div>
              <span className="dcp-tray-lip" />
            </div>
          ))}
          {trays
            .filter((tray) => tray.slot === 'out')
            .map((tray) => (
              <span
                key={`stacked:${tray.id}`}
                className={`dcp-stacked${tray.gaps ? ' has-gaps' : ''}`}
                style={{ '--i': tray.stacked } as CSSProperties}
              />
            ))}
          {waitingHidden > 0 && (
            <span className="dcp-more">+{waitingHidden} waiting</span>
          )}
          {folder && (
            <div className="dcp-tray is-scan dcp-folder-tray">
              {folder}
              <span className="dcp-tray-lip" />
            </div>
          )}
          <CheckpointFront key={`front:${arrival}`} />
        </div>
      </div>
      <ol className="dcp-roster" aria-label={rosterLabel}>
        {roster.map((entry) => (
          <li key={entry.id} className={`dcp-roster-item is-${entry.tone}`}>
            {entry.avatar}
            <span className="dcp-roster-who">
              <span className="dcp-roster-name">{entry.name}</span>
              <span className="dcp-roster-state">{entry.state}</span>
            </span>
          </li>
        ))}
      </ol>
      {/* Not a live region: the rotating jokes are not announced. */}
      <p
        key={caption.index}
        className={`checkpoint-caption${caption.leaving ? ' is-leaving' : ''}`}
      >
        {captions[caption.index]}
      </p>
      <p className="dcp-next">{note}</p>
    </section>
  );
}

const SCREENING_TONE = {
  waiting: 'waiting',
  identifying: 'active',
  identified: 'active',
  checking: 'active',
  processed: 'done',
  gaps: 'gaps',
} as const;

/**
 * Claims & evidence while it is being produced: one tray per contribution;
 * once every contribution is processed, they are gathered into one
 * discussion folder while the evidence is assembled.
 */
export default function DiscussionCheckpoint({ job }: { job: DiscussionJob }) {
  const scene = screeningScene(job);
  return (
    <Checkpoint
      label="Discussion screening"
      status={scene.status}
      count={`${scene.processed} of ${scene.total} contributions processed${scene.gaps ? ` · ${scene.gaps} with gaps` : ''}`}
      progress={{
        value: scene.processed,
        max: scene.total,
        label: 'Contributions processed',
      }}
      trays={scene.trays.map((tray) => ({
        id: tray.id,
        slot: tray.slot,
        stacked: tray.stacked,
        gaps: tray.state === 'gaps',
        avatar: <AuthorAvatar name={tray.author} />,
        label: tray.label,
        lead: tray.author,
        text: tray.text,
      }))}
      waitingHidden={scene.waitingHidden}
      folder={
        scene.assembling && (
          <div className="dcp-folder">
            <span className="checkpoint-card-label">Discussion folder</span>
            <span className="dcp-folder-avatars">
              {scene.entries.map((entry) => (
                <AuthorAvatar key={entry.id} name={entry.author} />
              ))}
            </span>
            <span className="dcp-folder-count">
              {scene.total} contributions
            </span>
          </div>
        )
      }
      arrival={scene.arrival}
      rosterLabel="Contributions"
      roster={scene.entries.map((entry) => ({
        id: entry.id,
        avatar: <AuthorAvatar name={entry.author} />,
        name: `${entry.label} · ${entry.author}`,
        tone: SCREENING_TONE[entry.state],
        state: SCREENING_LABELS[entry.state],
      }))}
      captions={SCREENING_CAPTIONS}
      note={
        job.request.facts_only
          ? 'The checks for each contribution open below as soon as they are ready.'
          : 'The checks for each contribution open below as soon as they are ready. Perspectives opens next, on its own.'
      }
    />
  );
}

/** The icon badge used for a report in the scene and in Perspectives. */
export function ReportAvatar({ id }: { id: ReportId }) {
  return (
    <span className={`source-avatar role-avatar is-${id}`} aria-hidden="true">
      {id === 'support' ? (
        <ThumbsUp size={12} />
      ) : id === 'oppose' ? (
        <ThumbsDown size={12} />
      ) : (
        <Scale size={12} />
      )}
    </span>
  );
}

const REPORT_TONE = {
  waiting: 'waiting',
  writing: 'active',
  ready: 'done',
  rejected: 'gaps',
  unavailable: 'gaps',
} as const;

/**
 * Perspectives while it is being produced: the three reports go through the
 * same checkpoint, in the order the server writes them.
 */
export function PerspectivesCheckpoint({ job }: { job: DiscussionJob }) {
  const scene = perspectivesScene(job);
  return (
    <Checkpoint
      label="Perspectives in progress"
      status={scene.status}
      count={`${scene.done} of ${scene.total} reports done`}
      progress={{ value: scene.done, max: scene.total, label: 'Reports done' }}
      trays={scene.trays.map((tray) => ({
        id: tray.id,
        slot: tray.slot,
        stacked: tray.stacked,
        gaps: tray.state === 'rejected' || tray.state === 'unavailable',
        avatar: <ReportAvatar id={tray.id} />,
        label: tray.label,
        text: tray.text,
      }))}
      waitingHidden={scene.waitingHidden}
      arrival={scene.arrival}
      rosterLabel="Reports"
      roster={scene.entries.map((entry) => ({
        id: entry.id,
        avatar: <ReportAvatar id={entry.id} />,
        name: entry.label,
        tone: REPORT_TONE[entry.state],
        state: REPORT_LABELS[entry.state],
      }))}
      captions={PERSPECTIVE_CAPTIONS}
      note="Each report opens below as soon as it is ready. The checked evidence stays in Claims & evidence."
    />
  );
}
