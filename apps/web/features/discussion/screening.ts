import type { DiscussionJob } from '@/api/discussion-contracts';
import { CHECKPOINT_CAPTIONS } from '../workspace/checkpoint/captions.ts';

/**
 * Where each contribution stands in the discussion-screening scene, read only
 * from the stage statuses the server reports. Nothing here is timed or
 * estimated, and a finished stage is never read as a verdict: "processed"
 * means the server finished its steps for that contribution, nothing more.
 */
export type ScreeningState =
  | 'waiting'
  | 'identifying'
  | 'identified'
  | 'checking'
  | 'processed'
  | 'gaps';
export const SCREENING_LABELS: Record<ScreeningState, string> = {
  waiting: 'Waiting',
  identifying: 'Identifying statements',
  identified: 'Statements identified',
  checking: 'Checking evidence',
  processed: 'Processed',
  gaps: 'Processed with gaps',
};

/** Tray positions: in the scanner, queued at its mouth, or stacked after it. */
export type ScreeningSlot = 'scan' | 'next' | 'q1' | 'hidden' | 'out';

type ScreeningJob = Pick<DiscussionJob, 'status' | 'stages' | 'request'>;

const DISCUSSION_CAPTIONS = [
  'Please place each argument in a separate tray.',
  'Replies to replies are also subject to inspection.',
  'Agreement does not qualify for priority boarding.',
  'Checking whether everyone is arguing about the same thing.',
  'All participants are subject to the same screening.',
];
/** One at a time, with the claim scene's captions; jokes, never status. */
export const SCREENING_CAPTIONS: readonly string[] = [
  ...DISCUSSION_CAPTIONS,
  ...CHECKPOINT_CAPTIONS,
];

const ACTIVE = new Set<ScreeningState>(['identifying', 'checking']);
const FINISHED = new Set<ScreeningState>(['processed', 'gaps']);

/** A contribution's own stages in server order: classify, then prepare/verify. */
function stateOf(statuses: (string | undefined)[]): ScreeningState {
  if (statuses.some((s) => s === 'running'))
    return statuses[0] === 'running' ? 'identifying' : 'checking';
  if (statuses.every((s) => s === 'completed')) return 'processed';
  // Failed, skipped or unconfirmed steps are gaps the server reported.
  if (statuses.every((s) => s !== 'pending')) return 'gaps';
  return statuses[0] === 'completed' ? 'identified' : 'waiting';
}

export function screeningScene(job: ScreeningJob) {
  const { main_post, comments } = job.request;
  const sources = [...(main_post ? [main_post] : []), ...comments];
  const stage = (id: string) => job.stages.find((s) => s.id === id)?.status;
  const entries = sources.map((source, index) => ({
    id: source.id,
    author: source.author,
    text: source.text,
    label:
      main_post && index === 0
        ? 'Main post'
        : `Comment ${index + (main_post ? 0 : 1)}`,
    state: stateOf(
      job.stages
        .filter((s) => s.id.endsWith(`:${source.id}`))
        .map((s) => s.status),
    ),
  }));
  const total = entries.length;
  const finished = entries.filter((e) => FINISHED.has(e.state));
  const gaps = finished.filter((e) => e.state === 'gaps').length;
  const active = entries.filter((e) => ACTIVE.has(e.state));
  // One contribution is spotlit; any others in progress stay listed as such.
  const current = active[0] ?? entries.find((e) => e.state === 'identified');
  // Once every contribution is processed, no new trays arrive: the folder
  // stays in the scanner while the evidence and the reports are prepared.
  const assembling = total > 0 && finished.length === total;
  const after = (['assemble', 'support', 'oppose', 'arbiter'] as const).find(
    (id) => stage(id) === 'running',
  );

  // The two trays nearest the scanner mouth are shown; the rest wait unseen.
  const queue: ScreeningSlot[] = ['next', 'q1'];
  let queued = 0;
  const trays = entries.map((entry) => {
    const slot: ScreeningSlot =
      entry === current
        ? 'scan'
        : FINISHED.has(entry.state)
          ? 'out'
          : (queue[queued++] ?? 'hidden');
    return {
      ...entry,
      slot,
      // Position in the collection stack, in the order trays finished.
      stacked: slot === 'out' ? finished.indexOf(entry) : -1,
    };
  });

  const more = active.length - 1;
  const status =
    job.status === 'cancel_requested'
      ? 'Cancelling · finished work is kept'
      : job.status === 'queued'
        ? 'Waiting for the server to start'
        : stage('focus') === 'running'
          ? 'Choosing a topic for comparison'
          : current
            ? `${SCREENING_LABELS[current.state]} · ${current.label}${more > 0 ? ` · ${more} more in progress` : ''}`
            : !assembling
              ? 'Moving to the next contribution'
              : after === 'assemble'
                ? 'Bringing the discussion together'
                : after === 'arbiter'
                  ? 'Preparing the arbiter assessment'
                  : after
                    ? 'Preparing the cases for Perspectives'
                    : 'Preparing the discussion report';
  return {
    entries,
    trays,
    total,
    processed: finished.length,
    gaps,
    /** Queued trays beyond the two shown at the scanner mouth. */
    waitingHidden: trays.filter((t) => t.slot === 'hidden').length,
    assembling,
    /** Changes whenever a new tray (or the folder) enters the scanner. */
    arrival: assembling ? 'folder' : (current?.id ?? 'idle'),
    status,
  };
}

/** Contributions whose own stages are done, so their result can be shown. */
export function processedIds(job: ScreeningJob): string[] {
  return screeningScene(job)
    .entries.filter((e) => FINISHED.has(e.state))
    .map((e) => e.id);
}

/*
 * Perspectives phase: once the evidence record is assembled, the reports that
 * build Perspectives go through the same checkpoint, one tray per report.
 */
type PhaseJob = Pick<DiscussionJob, 'status' | 'stages' | 'request' | 'result'>;
export const REPORT_IDS = ['support', 'oppose', 'arbiter'] as const;
export type ReportId = (typeof REPORT_IDS)[number];
const REPORTS: { id: ReportId; label: string; text: string }[] = [
  {
    id: 'support',
    label: 'Supporting case',
    text: 'The strongest case for the main claim, built only from the checked evidence.',
  },
  {
    id: 'oppose',
    label: 'Opposing case',
    text: 'The strongest case against it, from the same evidence.',
  },
  {
    id: 'arbiter',
    label: 'Arbiter assessment',
    text: 'Weighs both cases against that evidence.',
  },
];
export type ReportState =
  | 'waiting'
  | 'writing'
  | 'ready'
  | 'rejected'
  | 'unavailable';
export const REPORT_LABELS: Record<ReportState, string> = {
  waiting: 'Waiting',
  writing: 'Writing',
  ready: 'Ready',
  rejected: 'Not accepted',
  unavailable: 'Unavailable',
};
const PERSPECTIVE_JOKES = [
  'Each side may bring one carry-on of evidence.',
  'Both cases are screened against the same evidence.',
  'Strong opinions must be declared at the counter.',
  'The arbiter does not accept unattended arguments.',
  'Rhetoric over the weight limit is checked separately.',
];
/** One at a time, with the claim scene's captions; jokes, never status. */
export const PERSPECTIVE_CAPTIONS: readonly string[] = [
  ...PERSPECTIVE_JOKES,
  ...CHECKPOINT_CAPTIONS,
];

const stageOf = (job: Pick<DiscussionJob, 'stages'>, id: string) =>
  job.stages.find((s) => s.id === id)?.status;

/** Claims & evidence is complete once the evidence record is assembled. */
export function evidenceDone(job: PhaseJob): boolean {
  return !!job.result && stageOf(job, 'assemble') === 'completed';
}

/** The reports were attempted, not skipped because case generation is off. */
export function perspectivesAttempted(job: PhaseJob): boolean {
  return REPORT_IDS.some((id) => {
    const status = stageOf(job, id);
    return !!status && status !== 'skipped';
  });
}

export function perspectivesScene(job: PhaseJob) {
  const entries = REPORTS.map((report) => {
    const status = stageOf(job, report.id);
    const role = job.result?.roles[report.id];
    const state: ReportState =
      status === 'running'
        ? 'writing'
        : status === 'completed'
          ? role?.status === 'completed'
            ? 'ready'
            : role?.status === 'rejected'
              ? 'rejected'
              : 'unavailable'
          : status === 'pending' || status === undefined
            ? 'waiting'
            : 'unavailable';
    return { ...report, state };
  });
  const done = entries.filter(
    (e) => e.state !== 'waiting' && e.state !== 'writing',
  );
  const current = entries.find((e) => e.state === 'writing');
  const queue: ScreeningSlot[] = ['next', 'q1'];
  let queued = 0;
  const trays = entries.map((entry) => {
    const slot: ScreeningSlot =
      entry === current
        ? 'scan'
        : done.includes(entry)
          ? 'out'
          : (queue[queued++] ?? 'hidden');
    return {
      ...entry,
      slot,
      stacked: slot === 'out' ? done.indexOf(entry) : -1,
    };
  });
  const status =
    job.status === 'cancel_requested'
      ? 'Cancelling · finished work is kept'
      : current?.id === 'support'
        ? 'Writing the supporting case'
        : current?.id === 'oppose'
          ? 'Writing the opposing case'
          : current?.id === 'arbiter'
            ? 'Weighing both cases'
            : done.length === entries.length
              ? 'Finishing the report'
              : 'Moving to the next report';
  return {
    entries,
    trays,
    total: entries.length,
    done: done.length,
    ready: done.filter((e) => e.state === 'ready').length,
    waitingHidden: trays.filter((t) => t.slot === 'hidden').length,
    arrival: current?.id ?? 'idle',
    status,
  };
}

export type PerspectivesProgress = ReturnType<typeof perspectivesScene>;

/** Reports whose stage has finished, so their panel can be shown. */
export function finishedReports(job: PhaseJob): ReportId[] {
  return perspectivesScene(job)
    .entries.filter((e) => e.state !== 'waiting' && e.state !== 'writing')
    .map((e) => e.id);
}

/**
 * Perspectives opens on its own only when it has something to argue from:
 * the evidence is assembled, the reports were attempted, and at least one
 * contribution was analyzed (not every one failed, e.g. on a usage limit).
 */
export function opensPerspectives(job: PhaseJob): boolean {
  return (
    !job.request.facts_only &&
    evidenceDone(job) &&
    perspectivesAttempted(job) &&
    !!job.result?.sources.some(
      (s) => s.status !== 'error' && s.status !== 'pending',
    )
  );
}
