'use client';
import { useEffect, useRef, useState } from 'react';
import { ApiError } from '@/api/client';
import { newSubmissionKey } from '@/api/submission-key';
import { forgetHistory, recordHistory } from '@/api/history';
import {
  acceptPreparation,
  preparationRequest,
  type PreparationSession,
} from '@/api/preparation-client';
import { handOffToResults } from '@/features/workspace/checkpoint/handoff';

const waiting = (s: PreparationSession) =>
  s.status === 'queued' || s.status === 'running';
function linkedPreparationId(): string | null {
  if (typeof window === 'undefined') return null;
  const id = new URLSearchParams(window.location.search).get('preparation');
  return id && /^[a-f0-9]{32}$/.test(id) ? id : null;
}

export function usePreparation() {
  const [id, setId] = useState(linkedPreparationId);
  const [submittedId, setSubmittedId] = useState<string | null>(null);
  const [session, setSession] = useState<PreparationSession | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [refresh, setRefresh] = useState(0);
  const controller = useRef<AbortController | null>(null);
  const polling = useRef<AbortController | null>(null);
  const creating = useRef<Promise<PreparationSession | undefined> | null>(null);
  const retryKey = useRef<{ signature: string; key: string } | null>(null);
  const latest = useRef<PreparationSession | null>(null);
  useEffect(() => {
    latest.current = session;
  }, [session]);
  useEffect(() => () => controller.current?.abort(), []);
  useEffect(() => {
    try {
      const url = new URL(window.location.href);
      if (url.searchParams.get('preparation') === id) return;
      if (id) {
        url.searchParams.set('preparation', id);
        // One job per address, so a reload reopens this Claim.
        url.searchParams.delete('discussion');
      } else url.searchParams.delete('preparation');
      window.history.replaceState(window.history.state, '', url);
    } catch {
      /* The current analysis remains usable if the browser blocks URL updates. */
    }
  }, [id]);
  useEffect(() => {
    if (!id) return;
    const abort = new AbortController();
    polling.current = abort;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function poll() {
      try {
        const next = await preparationRequest(`/${id}`, abort.signal);
        if (abort.signal.aborted) return;
        const apply = () => {
          if (abort.signal.aborted) return;
          setSession((old) => acceptPreparation(old, next));
          setError('');
        };
        if (id === submittedId && next.analysis && !latest.current?.analysis)
          handOffToResults(apply);
        else apply();
        if (waiting(next)) timer = setTimeout(() => void poll(), 1500);
      } catch (e) {
        if (abort.signal.aborted) return;
        if (e instanceof ApiError && [403, 404, 410].includes(e.status ?? 0))
          forgetHistory('claim', id!);
        setError(
          e instanceof Error
            ? e.message
            : 'Status is unavailable. Reconnect to resume.',
        );
      }
    }
    void poll();
    return () => {
      abort.abort();
      clearTimeout(timer);
      polling.current = null;
    };
  }, [id, refresh, submittedId]);

  async function send(path: string, body: unknown, idempotent = false) {
    if (controller.current) return;
    const abort = new AbortController();
    controller.current = abort;
    setBusy(true);
    setError('');
    const signature = JSON.stringify([path, body]);
    if (!retryKey.current || retryKey.current.signature !== signature)
      retryKey.current = { signature, key: newSubmissionKey() };
    try {
      const next = await preparationRequest(
        path,
        abort.signal,
        body,
        idempotent ? retryKey.current.key : undefined,
      );
      if (abort.signal.aborted) return;
      setSession((old) => acceptPreparation(old, next));
      if (!path) {
        setSubmittedId(next.id);
        recordHistory({
          kind: 'claim',
          id: next.id,
          text: next.request.source.text,
          expiresAt: next.expires_at,
        });
      }
      setId(next.id);
      setRefresh((n) => n + 1);
      return next;
    } catch (e) {
      if (!abort.signal.aborted)
        setError(
          e instanceof Error
            ? e.message
            : 'The request failed. Retry to resume the same submission.',
        );
    } finally {
      if (controller.current === abort) {
        controller.current = null;
        setBusy(false);
      }
    }
  }

  async function start(
    text: string,
    referenceDate: string,
    evidenceFirst = false,
  ) {
    const creation = send(
      '',
      {
        source: { id: 'claim', text },
        reference_date: referenceDate || new Date().toLocaleDateString('en-CA'),
        time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        ...(evidenceFirst ? { evidence_first: true } : {}),
      },
      true,
    );
    creating.current = creation;
    try {
      return await creation;
    } finally {
      if (creating.current === creation) creating.current = null;
    }
  }

  const cancelSession = (active: PreparationSession) =>
    send(`/${active.id}/cancel`, { expected_revision: active.revision });

  async function cancelCalculations() {
    // A creation request can already have queued work before the browser receives its ID.
    const active = session ?? (await creating.current);
    if (!active) return null;
    return waiting(active) ? cancelSession(active) : active;
  }

  return {
    session,
    busy,
    error,
    restoring: !!id && !session,
    resuming: !!id && id !== submittedId,
    reconnect: () => setRefresh((n) => n + 1),
    start,
    recover: (context: string) =>
      session &&
      send(
        `/${session.id}/recover`,
        { expected_revision: session.revision, context },
        true,
      ),
    assess: () =>
      session &&
      send(
        `/${session.id}/assessment`,
        { expected_revision: session.revision },
        true,
      ),
    answer: (questionId: string, text: string, unknown = false) =>
      session &&
      send(
        `/${session.id}/answers`,
        {
          preparation_id: session.id,
          expected_revision: session.revision,
          question_id: questionId,
          text,
          unknown,
        },
        true,
      ),
    execute: (partial = false) =>
      session &&
      send(`/${session.id}/execute`, {
        expected_revision: session.revision,
        allow_partial: partial,
      }),
    cancel: () => session && cancelSession(session),
    cancelCalculations,
    retry: () =>
      session &&
      send(
        `/${session.id}/retry`,
        { expected_revision: session.revision },
        true,
      ),
    reset: () => {
      controller.current?.abort();
      polling.current?.abort();
      controller.current = null;
      creating.current = null;
      retryKey.current = null;
      setSubmittedId(null);
      setId(null);
      setSession(null);
      setBusy(false);
      setError('');
    },
  };
}
