import type { DiscussionJob, SourceRecord } from '@/api/discussion-contracts';
import { contributionGaps } from '../evidence/coverage.ts';

type Status = DiscussionJob['status'];
type Stage = { id: string; status?: string; error_code?: string | null };
type Role = { status: string; error_code?: string | null };

/** Explain the recorded outcome without exposing rejected generated prose. */
export function reportUnavailableReason(role: Role): string {
  if (role.error_code === 'BUDGET_EXHAUSTED')
    return 'An analysis usage limit was reached before this report could run. This is not a verdict on the discussion.';
  if (role.error_code === 'uncited_number_rejected')
    return 'The generated report included a number that could not be matched to its cited evidence, so it was withheld.';
  if (role.error_code === 'inference_kind_upgrade_rejected')
    return 'The report used cause-and-effect wording that did not match the extracted argument, so it was withheld.';
  if (role.error_code === 'case_unavailable')
    return 'The comparison needs both cases. At least one case was unavailable or did not pass the evidence checks.';
  if (role.status === 'rejected')
    return 'The generated report did not pass the evidence or format checks, so it was withheld.';
  return 'The report could not be completed.';
}
type Source = SourceRecord;
/** The fields this copy reads; a full DiscussionJob satisfies it. */
export interface StatusJob {
  status: Status;
  stages: readonly Stage[];
  result: null | {
    roles: Record<string, Role>;
    sources: readonly Source[];
  };
}

const TITLES: Record<Status, string> = {
  queued: 'Waiting to start',
  running: 'Analyzing the discussion',
  waiting: 'Ready for your review',
  cancel_requested: 'Cancelling',
  completed: 'Analysis complete',
  partial: 'Analysis finished with gaps',
  failed: 'Analysis failed',
  cancelled: 'Analysis cancelled',
  expired: 'Analysis expired',
};

/** Plain-language heading for a job status. */
export function discussionStatusTitle(status: Status): string {
  return TITLES[status];
}

const ROLE_STAGES = new Set(['support', 'oppose', 'arbiter']);
const count = (n: number, one: string, many = `${one}s`) =>
  `${n} ${n === 1 ? one : many}`;
const sentenceList = (items: string[]) =>
  items.length < 2
    ? (items[0] ?? '')
    : `${items.slice(0, -1).join(', ')} and ${items.at(-1)}`;

function stageLabel(id: string): string {
  if (id.startsWith('classify:')) return 'Understanding input';
  if (id.startsWith('verify:')) return 'Checking facts';
  if (id.startsWith('prepare:')) return 'Preparing the checks';
  if (id === 'assemble') return 'Bringing the evidence together';
  if (id === 'support' || id === 'oppose') return 'Preparing cases';
  if (id === 'arbiter') return 'Preparing assessment';
  return 'Processing the discussion';
}

/** Describe only stages the server says are running, including concurrent work. */
function activeStageSummary(stages: readonly Stage[]): string {
  const labels = [
    ...new Set(
      stages.filter((s) => s.status === 'running').map((s) => stageLabel(s.id)),
    ),
  ];
  return labels.length ? labels.join(' · ') : 'Waiting for the next step';
}

/** What is missing from a job that finished with gaps, most specific first. */
export function discussionGaps(job: StatusJob): string[] {
  const gaps: string[] = [];
  const roles = job.result ? Object.values(job.result.roles) : [];
  const off = roles.filter(
    (r) => r.status === 'unavailable' && r.error_code === 'synthesis_disabled',
  ).length;
  const rejected = roles.filter((r) => r.status === 'rejected').length;
  const unavailable = roles.filter(
    (r) => r.status === 'unavailable' && r.error_code !== 'synthesis_disabled',
  ).length;
  // What the analysis left undone; low classifier confidence is not a gap.
  const sourceGaps = (job.result?.sources ?? []).map(contributionGaps);
  const incomplete = sourceGaps.filter(
    (g) => g.incomplete || g.unavailable,
  ).length;
  const clarification = sourceGaps.reduce((n, g) => n + g.clarification, 0);
  const failed = job.stages.filter((s) => s.status === 'failed').length;
  const uncertain = job.stages.filter((s) => s.status === 'uncertain').length;
  const skipped = job.stages.filter(
    // Report stages skipped because synthesis is off are covered above.
    (s) => s.status === 'skipped' && !(off && ROLE_STAGES.has(s.id)),
  ).length;
  if (off) gaps.push('case generation is turned off');
  if (rejected)
    gaps.push(
      `${count(rejected, 'generated report')} ${rejected === 1 ? 'was' : 'were'} not accepted`,
    );
  if (unavailable)
    gaps.push(
      `${count(unavailable, 'generated report')} ${unavailable === 1 ? 'is' : 'are'} unavailable`,
    );
  if (incomplete)
    gaps.push(
      `${count(incomplete, 'contribution')} could only be partly analyzed`,
    );
  if (clarification)
    gaps.push(
      `${count(clarification, 'claim')} ${clarification === 1 ? 'needs' : 'need'} clarification`,
    );
  if (failed) gaps.push(`${count(failed, 'step')} failed`);
  if (uncertain)
    gaps.push(`${count(uncertain, 'step')} could not be confirmed`);
  if (skipped)
    gaps.push(
      `${count(skipped, 'step')} ${skipped === 1 ? 'was' : 'were'} skipped`,
    );
  return gaps;
}

/**
 * The status to show. The service reports a finished job as partial when any
 * contribution is partial, and a contribution is partial when any single
 * classifier choice is below its confidence threshold. When that is the only
 * shortfall, every step finished and nothing is missing, so it reads as done.
 */
export function discussionDisplayStatus(job: StatusJob): Status {
  if (job.status !== 'partial' || !job.result) return job.status;
  const sources = job.result.sources;
  const classifierOnly = (s: Source) =>
    s.status === 'partial' && s.classification.status === 'partial';
  return job.stages.every((s) => s.status === 'completed') &&
    discussionGaps(job).length === 0 &&
    sources.some(classifierOnly) &&
    sources.every((s) => s.status === 'completed' || classifierOnly(s))
    ? 'completed'
    : job.status;
}

/** One plain sentence on where the job stands and, if it has gaps, why. */
export function discussionStatusSummary(job: StatusJob): string {
  switch (job.status) {
    case 'waiting':
      return 'Review the available checks and any limitations below. Unresolved comments stay marked.';
    case 'queued':
      return 'Waiting for the server to start. This page updates automatically.';
    case 'running':
      return `${activeStageSummary(job.stages)}. Evidence appears below as it becomes available. This page updates automatically.`;
    case 'cancel_requested':
      return 'Stopping the job. Evidence finished so far is kept.';
    case 'completed':
      return 'Every step finished. Review the evidence below.';
    case 'cancelled':
      return 'Stopped at your request. Evidence finished before cancelling is kept below.';
    case 'expired':
      return 'This job is past its retention period, so its results may no longer be available.';
    case 'failed':
      return 'The job stopped with an error. Any evidence it finished is still shown below.';
    case 'partial': {
      const gaps = discussionGaps(job);
      return gaps.length
        ? `Finished, but ${sentenceList(gaps)}. Everything that did finish is shown below.`
        : 'Finished, but some results are incomplete. Everything that did finish is shown below.';
    }
  }
}

/**
 * Why a finished job's failed steps failed, in plain words, or null. The
 * usage limit gets its own message: it is an operating limit, not an error
 * in the discussion, and it resets at midnight UTC.
 */
export function failedStepsNotice(
  job: StatusJob,
): { title: string; detail: string } | null {
  const failed = job.stages.filter((s) => s.status === 'failed');
  if (!failed.length) return null;
  const steps = count(failed.length, 'step');
  if (failed.some((s) => s.error_code === 'BUDGET_EXHAUSTED'))
    return {
      title: 'The service’s daily usage limit was reached.',
      detail: `${steps} could not run, so their results are missing below. Missing results are not verdicts. The limit resets at 00:00 UTC; submit the discussion again after that.`,
    };
  const codes = [
    ...new Set(failed.map((s) => s.error_code).filter(Boolean)),
  ].join(', ');
  return {
    title: `${steps} did not finish.`,
    detail: `Their results are missing below; missing results are not verdicts.${codes ? ` Service outcome: ${codes}.` : ''}`,
  };
}
