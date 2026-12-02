'use client';
import { useEffect, useRef, useState } from 'react';
import {
  acceptPreparation,
  preparationRequest,
  type PreparationSession,
} from '@/api/preparation-client';
import { handOffToResults } from '@/features/workspace/checkpoint/handoff';

const SAVED = 'antagonist.claim-preparation.v1';
const waiting = (s: PreparationSession) =>
  s.status === 'queued' || s.status === 'running';
function saved(): string | null {
  try {
    const linked = new URLSearchParams(window.location.search).get(
      'preparation',
    );
    if (linked && /^[a-f0-9]{32}$/.test(linked)) return linked;
    return sessionStorage.getItem(SAVED);
  } catch {
    return null;
  }
}

export function usePreparation() {
  const [id, setId] = useState<string | null>(saved);
  const [session, setSession] = useState<PreparationSession | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [refresh, setRefresh] = useState(0);
  const controller = useRef<AbortController | null>(null);
  const retryKey = useRef<{ signature: string; key: string } | null>(null);
  const latest = useRef<PreparationSession | null>(null);
  useEffect(() => {
    latest.current = session;
  }, [session]);
  useEffect(() => () => controller.current?.abort(), []);
  useEffect(() => {
    try {
      if (id) sessionStorage.setItem(SAVED, id);
      else sessionStorage.removeItem(SAVED);
      const url = new URL(window.location.href);
      if (id) url.searchParams.set('preparation', id);
      else url.searchParams.delete('preparation');
      window.history.replaceState(null, '', url);
    } catch {
      /* Server ownership still protects refresh. */
    }
  }, [id]);
  useEffect(() => {
    if (!id) return;
    const abort = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function poll() {
      try {
        const next = await preparationRequest(`/${id}`, abort.signal);
        if (abort.signal.aborted) return;
        const apply = () => {
          setSession((old) => acceptPreparation(old, next));
          setError('');
        };
        // The first analysis replaces the claim-screening scene.
        if (next.analysis && !latest.current?.analysis) handOffToResults(apply);
        else apply();
        if (waiting(next)) timer = setTimeout(() => void poll(), 1500);
      } catch (e) {
        if (!abort.signal.aborted)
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
    };
  }, [id, refresh]);

  async function send(path: string, body: unknown, idempotent = false) {
    if (controller.current) return;
    const abort = new AbortController();
    controller.current = abort;
    setBusy(true);
    setError('');
    const signature = JSON.stringify([path, body]);
    if (!retryKey.current || retryKey.current.signature !== signature)
      retryKey.current = { signature, key: crypto.randomUUID() };
    try {
      const next = await preparationRequest(
        path,
        abort.signal,
        body,
        idempotent ? retryKey.current.key : undefined,
      );
      if (abort.signal.aborted) return;
      setSession((old) => acceptPreparation(old, next));
      setId(next.id);
      setRefresh((n) => n + 1);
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
  return {
    session,
    busy,
    error,
    restoring: !!id && !session,
    reconnect: () => setRefresh((n) => n + 1),
    start: (text: string, referenceDate: string, evidenceFirst = false) =>
      send(
        '',
        {
          source: { id: 'claim', text },
          reference_date:
            referenceDate || new Date().toLocaleDateString('en-CA'),
          time_zone: Intl.DateTimeFormat().resolvedOptions().timeZone,
          ...(evidenceFirst ? { evidence_first: true } : {}),
        },
        true,
      ),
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
    cancel: () =>
      session &&
      send(`/${session.id}/cancel`, { expected_revision: session.revision }),
    retry: () =>
      session &&
      send(
        `/${session.id}/retry`,
        { expected_revision: session.revision },
        true,
      ),
    reset: () => {
      controller.current?.abort();
      controller.current = null;
      retryKey.current = null;
      setId(null);
      setSession(null);
      setBusy(false);
      setError('');
    },
  };
}
