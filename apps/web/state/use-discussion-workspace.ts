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
  readSavedDiscussion,
  saveDiscussionId,
  submitDiscussion,
  newDiscussionSubmissionKey,
  updateDiscussionPreparation,
} from '@/api/discussion-client';

/** Only the opaque job ID is stored. Source text and tokens are never persisted by this hook. */
export function useDiscussionWorkspace() {
  const [capabilities, setCapabilities] =
    useState<DiscussionCapabilities | null>(null);
  const [job, setJob] = useState<DiscussionJob | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [jobId, setJobId] = useState<string | null>(() =>
    readSavedDiscussion(),
  );
  const [draft, setDraft] = useState<DiscussionRequest | null>(null);
  const operation = useRef<AbortController | null>(null);
  const generation = useRef(0);
  const submissionKey = useRef<{ input: string; key: string } | null>(null);
  const actionKeys = useRef(new Map<string, string>());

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
        setJob((previous) => acceptDiscussionRevision(previous, next));
        setError('');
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
          saveDiscussionId(null);
          setJobId(null);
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
      saveDiscussionId(next.job_id);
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
    operation.current?.abort();
    const controller = new AbortController();
    operation.current = controller;
    const epoch = generation.current;
    setBusy(true);
    setError('');
    try {
      const next = await cancelDiscussion(job.job_id, controller.signal);
      if (!controller.signal.aborted && epoch === generation.current) {
        setJob((previous) => acceptDiscussionRevision(previous, next));
        setRefresh((n) => n + 1);
      }
    } catch (e) {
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
    saveDiscussionId(null);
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
    reconnect: () => {
      setError('');
      setRefresh((n) => n + 1);
    },
  };
}
