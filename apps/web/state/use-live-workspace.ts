'use client';

import {
  isAbortError,
  MAX_CLAIM_LENGTH,
  submitSingleClaim,
} from '@/api/client';
import { sourceUrl } from '@/api/contracts';
import { evidenceSummary, type ReviewFilter } from '@/features/review/model';
import { useEffect, useRef, useState } from 'react';
import { flushSync } from 'react-dom';

import type { LiveWorkspaceProps } from './live-types';
export function useLiveWorkspace(props: LiveWorkspaceProps) {
  const { response, context, onReplace, onLockChange } = props;
  const [view, setView] = useState('ledger');
  const [filter, setFilter] = useState<ReviewFilter>('All');
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [evidenceOpen, setEvidenceOpen] = useState(false);
  const [originalOpen, setOriginalOpen] = useState(false);
  const active = useRef<AbortController | null>(null);
  const editRef = useRef<HTMLTextAreaElement>(null);
  const claimRef = useRef<HTMLElement>(null);
  const result = response.claim_results[0];
  const summary = evidenceSummary(response);
  const hasEvidence = result.observations.length > 0;
  const source = sourceUrl(context.sourceUrl);
  const claimType =
    result.claim.series_id && result.eligibility === 'in_scope'
      ? 'Quantitative'
      : 'Needs review';

  useEffect(
    () => () => {
      active.current?.abort();
      onLockChange(false);
    },
    [onLockChange],
  );
  useEffect(() => {
    if (editing) editRef.current?.focus();
  }, [editing]);

  function showClaim(showOriginal = false) {
    flushSync(() => {
      setView('ledger');
      setFilter('All');
      setOriginalOpen(showOriginal);
    });
    claimRef.current?.focus({ preventScroll: true });
    claimRef.current?.scrollIntoView({
      block: 'center',
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches
        ? 'instant'
        : 'smooth',
    });
  }

  function edit() {
    setDraft(response.submitted_text);
    setEditing(true);
    setError('');
    onLockChange(true);
  }

  function cancelEdit() {
    active.current?.abort();
    setSaving(false);
    setEditing(false);
    setError('');
    onLockChange(false);
  }

  async function saveEdit() {
    if (saving || !draft.trim() || draft.length > MAX_CLAIM_LENGTH) return;
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    setSaving(true);
    setError('');
    try {
      // Keep relative wording anchored while editing an existing analysis.
      const next = await submitSingleClaim(
        draft,
        controller.signal,
        response.time_context
          ? {
              reference_date: response.time_context.reference_date,
              time_zone: response.time_context.time_zone,
            }
          : {},
      );
      if (controller.signal.aborted || active.current !== controller) return;
      onReplace(next);
      setEditing(false);
      setFilter('All');
      setEvidenceOpen(false);
      onLockChange(false);
    } catch (failure) {
      if (controller.signal.aborted || isAbortError(failure)) return;
      setError(
        failure instanceof Error
          ? failure.message
          : 'Reanalysis failed. Please retry.',
      );
    } finally {
      if (active.current === controller && !controller.signal.aborted)
        setSaving(false);
    }
  }

  return {
    ...props,
    view,
    setView,
    filter,
    setFilter,
    editing,
    setEditing,
    draft,
    setDraft,
    saving,
    setSaving,
    error,
    setError,
    evidenceOpen,
    setEvidenceOpen,
    originalOpen,
    setOriginalOpen,
    active,
    editRef,
    claimRef,
    result,
    summary,
    hasEvidence,
    source,
    claimType,
    showClaim,
    edit,
    cancelEdit,
    saveEdit,
  };
}
export type LiveWorkspaceState = ReturnType<typeof useLiveWorkspace>;
