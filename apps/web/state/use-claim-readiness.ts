'use client';

import { checkReadiness } from '@/api/client';
import { useCallback, useEffect, useRef, useState } from 'react';

export type ClaimConnection =
  | { kind: 'checking' }
  | { kind: 'ready' }
  | { kind: 'unavailable'; message: string };

/** A readiness probe belongs to the workspace, across its screens. */
export function useClaimReadiness(active: boolean) {
  const [connection, setConnection] = useState<ClaimConnection>({
    kind: 'checking',
  });
  const pending = useRef<AbortController | null>(null);
  const retryConnection = useCallback(() => {
    if (pending.current) return;
    const controller = new AbortController();
    pending.current = controller;
    setConnection({ kind: 'checking' });
    const finish = (next: ClaimConnection) => {
      if (pending.current !== controller) return;
      pending.current = null;
      setConnection(next);
    };
    void checkReadiness(controller.signal).then(
      () => finish({ kind: 'ready' }),
      (error: unknown) =>
        finish({
          kind: 'unavailable',
          message:
            error instanceof Error
              ? error.message
              : 'The service could not be reached.',
        }),
    );
  }, []);

  useEffect(
    () => () => {
      const controller = pending.current;
      pending.current = null;
      controller?.abort();
    },
    [],
  );
  useEffect(() => {
    if (active) retryConnection();
  }, [active, retryConnection]);

  return { connection, retryConnection };
}
