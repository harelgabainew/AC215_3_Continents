'use client';
import { useEffect, useRef, useState } from 'react';
import { ApiError, isAbortError } from '@/api/client';
import {
  acceptDiscussionRevision,
  terminalDiscussion,
  type DiscussionCapabilities,
  type DiscussionJob,
  type DiscussionRequest,
} from '@/api/discussion-contracts';
import {
  cancelDiscussion,
  getDiscussion,
  getDiscussionCapabilities,
  restorableDiscussionId,
  clearLegacyDiscussion,
  linkDiscussion,
  submitDiscussion,
  newDiscussionSubmissionKey,
  updateDiscussionPreparation,
} from '@/api/discussion-client';
import { forgetHistory, recordHistory } from '@/api/history';
import { handOffToResults } from '@/features/workspace/checkpoint/handoff';
import {
  flyToResults,
  keepInPlace,
  moveToPerspectives,
  watchingCheckpoint,
  type Flight,
} from '@/features/discussion/flight';
import {
  finishedReports,
  opensPerspectives,
  processedIds,
} from '@/features/discussion/screening';

/**
 * The open job is linked in the address (`?discussion=<id>`), so a plain
 * `/app` starts at the input step after one legacy session migration. Request history (api/history.ts) keeps the
 * job ID and a short preview of the first post in localStorage. Tokens and
 * full discussion text are never persisted.
 */
export function useDiscussionWorkspace() {
  const [capabilities, setCapabilities] =
    useState<DiscussionCapabilities | null>(null);
  const [job, setJob] = useState<DiscussionJob | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [jobId, setJobId] = useState<string | null>(restorableDiscussionId);
  const [draft, setDraft] = useState<DiscussionRequest | null>(null);
  const operation = useRef<AbortController | null>(null);
  const generation = useRef(0);
  const submissionKey = useRef<{ input: string; key: string } | null>(null);
  const actionKeys = useRef(new Map<string, string>());
  const latest = useRef<DiscussionJob | null>(null);
  /** A job the reader cancelled: once it stops, return to its input. */
  const returnOnStop = useRef<string | null>(null);
  /** Like Claim: a cancelled job returns to its input, ready to edit. */
  function backToInput(stopped: DiscussionJob) {
    returnOnStop.current = null;
    generation.current++;
    operation.current?.abort();
    setDraft(stopped.request);
    setJob(null);
    setJobId(null);
    linkDiscussion(null);
    submissionKey.current = null;
    setError('');
    setBusy(false);
  }
  // A job whose Results were being read when Perspectives began.
  const [heldOnEvidence, setHeldOnEvidence] = useState<string | null>(null);
  useEffect(() => {
    latest.current = job;
  }, [job]);

  useEffect(() => {
    const controller = new AbortController();
    getDiscussionCapabilities(controller.signal)
      .then(setCapabilities)
      .catch((e: unknown) => {
        if (!controller.signal.aborted)
          setError(
            e instanceof Error
              ? e.message
              : 'Discussion capabilities are unavailable.',
          );
      });
    return () => controller.abort();
  }, [refresh]);
  useEffect(
    () => () => {
      generation.current++;
      operation.current?.abort();
    },
    [],
  );
  useEffect(() => {
    if (!jobId) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | null = null;
    let delay = 1500;
    const epoch = generation.current;
    async function poll() {
      try {
        const next = await getDiscussion(jobId!, controller.signal);
        if (controller.signal.aborted || generation.current !== epoch) return;
        if (clearLegacyDiscussion(next.job_id)) {
          linkDiscussion(next.job_id);
          const posts = [
            ...(next.request.main_post ? [next.request.main_post] : []),
            ...next.request.comments,
          ];
          recordHistory({
            kind: 'discussion',
            id: next.job_id,
            text: posts[0]?.text ?? '',
            posts: posts.length,
            expiresAt: next.expires_at,
          });
        }
        if (
          returnOnStop.current === next.job_id &&
          terminalDiscussion(next.status)
        ) {
          backToInput(next);
          return;
        }
        const apply = () => {
          setJob((previous) => acceptDiscussionRevision(previous, next));
          setError('');
        };
        const before = latest.current;
        // A result box is created when its result arrives: a contribution's
        // evidence, then each Perspectives report. When the evidence is
        // complete the page moves on to Perspectives with the checkpoint in
        // place; the checkpoint leaves only when the whole job has finished.
        const flights: Flight[] = before
          ? [
              ...processedIds(next)
                .filter((id) => !processedIds(before).includes(id))
                .map((id) => ({ tray: id, box: `discussion-source-${id}` })),
              ...finishedReports(next)
                .filter((id) => !finishedReports(before).includes(id))
                .map((id) => ({ tray: id, box: `discussion-role-${id}` })),
            ]
          : [];
        if (
          before &&
          !terminalDiscussion(before.status) &&
          terminalDiscussion(next.status)
        ) {
          if (document.querySelector('.checkpoint')) handOffToResults(apply);
          else keepInPlace(apply);
        } else if (
          before &&
          !opensPerspectives(before) &&
          opensPerspectives(next)
        ) {
          // Watching the checkpoint: it carries on into Perspectives. Reading
          // the results below: stay, and let the Perspectives step show it.
          if (watchingCheckpoint()) moveToPerspectives(apply);
          else
            keepInPlace(() => {
              setHeldOnEvidence(next.job_id);
              apply();
            });
        } else if (flights.length && next.result) flyToResults(flights, apply);
        else apply();
        if (!terminalDiscussion(next.status) && next.status !== 'waiting') {
          timer = setTimeout(() => void poll(), delay);
          delay = Math.min(delay * 1.4, 8000);
        }
      } catch (e) {
        if (
          controller.signal.aborted ||
          isAbortError(e) ||
          generation.current !== epoch
        )
          return;
        setError(
          e instanceof Error
            ? e.message
            : 'Status could not be loaded. Refresh to reconnect.',
        );
        if (
          e instanceof ApiError &&
          [401, 403, 404, 410].includes(e.status ?? 0)
        ) {
          // 401 is an expired sign-in: the job itself may still be served.
          if (e.status !== 401) {
            forgetHistory('discussion', jobId!);
            clearLegacyDiscussion(jobId!);
            linkDiscussion(null);
            setJobId(null);
          }
        }
        // Stop on errors. An explicit refresh avoids unbounded retries or overwriting known evidence.
      }
    }
    void poll();
    return () => {
      controller.abort();
      if (timer) clearTimeout(timer);
    };
  }, [jobId, refresh]);

  async function submit(input: DiscussionRequest) {
    if (busy) return;
    generation.current++;
    const epoch = generation.current;
    operation.current?.abort();
    const controller = new AbortController();
    operation.current = controller;
    setBusy(true);
    setError('');
    const identity = JSON.stringify(input);
    try {
      if (submissionKey.current?.input !== identity)
        submissionKey.current = {
          input: identity,
          key: newDiscussionSubmissionKey(),
        };
      const next = await submitDiscussion(
        input,
        submissionKey.current.key,
        controller.signal,
      );
      if (controller.signal.aborted || generation.current !== epoch) return;
      setJob(next);
      setJobId(next.job_id);
      linkDiscussion(next.job_id);
      const posts = [
        ...(next.request.main_post ? [next.request.main_post] : []),
        ...next.request.comments,
      ];
      recordHistory({
        kind: 'discussion',
        id: next.job_id,
        text: posts[0]?.text ?? '',
        posts: posts.length,
        expiresAt: next.expires_at,
      });
      setDraft(null);
    } catch (e) {
      if (!controller.signal.aborted && generation.current === epoch)
        setError(
          e instanceof Error
            ? e.message
            : 'The discussion could not be submitted.',
        );
    } finally {
      if (generation.current === epoch) setBusy(false);
    }
  }
  async function cancel() {
    if (!job || busy || terminalDiscussion(job.status)) return;
    returnOnStop.current = job.job_id;
    operation.current?.abort();
    const controller = new AbortController();
    operation.current = controller;
    const epoch = generation.current;
    setBusy(true);
    setError('');
    try {
      const next = await cancelDiscussion(job.job_id, controller.signal);
      if (
        !controller.signal.aborted &&
        epoch === generation.current &&
        terminalDiscussion(next.status)
      ) {
        backToInput(next);
        return;
      }
      if (!controller.signal.aborted && epoch === generation.current) {
        setJob((previous) => acceptDiscussionRevision(previous, next));
        setRefresh((n) => n + 1);
      }
    } catch (e) {
      returnOnStop.current = null;
      if (!controller.signal.aborted && epoch === generation.current)
        setError(
          e instanceof Error
            ? e.message
            : 'Cancellation could not be confirmed.',
        );
    } finally {
      if (epoch === generation.current) setBusy(false);
    }
  }
  function edit() {
    if (job && !terminalDiscussion(job.status)) return;
    generation.current++;
    operation.current?.abort();
    setDraft(job?.request ?? null);
    setJob(null);
    setJobId(null);
    linkDiscussion(null);
    submissionKey.current = null;
    setError('');
    setBusy(false);
  }
  async function preparationAction(action: Record<string, unknown>) {
    if (!job || busy) return;
    generation.current++;
    const epoch = generation.current;
    operation.current?.abort();
    const controller = new AbortController();
    operation.current = controller;
    setBusy(true);
    setError('');
    const payload = {
      ...action,
      expected_revision: job.evidence_revision ?? 0,
    };
    const signature = JSON.stringify([job.job_id, payload]);
    if (!actionKeys.current.has(signature))
      actionKeys.current.set(signature, newDiscussionSubmissionKey());
    try {
      const next = await updateDiscussionPreparation(
        job.job_id,
        payload,
        actionKeys.current.get(signature)!,
        controller.signal,
      );
      if (!controller.signal.aborted && epoch === generation.current) {
        setJob(next);
        return next;
      }
    } catch (e) {
      if (!controller.signal.aborted && epoch === generation.current)
        setError(
          e instanceof Error ? e.message : 'Could not save this answer.',
        );
    } finally {
      if (epoch === generation.current) {
        setBusy(false);
        setRefresh((n) => n + 1);
      }
    }
  }
  return {
    capabilities,
    job,
    jobId,
    error,
    busy,
    draft,
    submit,
    cancel,
    edit,
    preparationAction,
    heldOnEvidence,
    reconnect: () => {
      setError('');
      setRefresh((n) => n + 1);
    },
  };
}
