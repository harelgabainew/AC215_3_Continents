'use client';

import {
  isAbortError,
  MAX_CLAIM_LENGTH,
  submitSingleClaim,
} from '@/api/client';
import { sourceUrl, verdictDisplay } from '@/api/contracts';
import {
  evidenceSummary,
  matchesReviewFilter,
  perspectivePackage,
  type ReviewFilter,
} from '@/features/review/model';
import { useEffect, useRef, useState } from 'react';
import { flushSync } from 'react-dom';

import type { LiveWorkspaceProps } from './live-types';
export function useLiveWorkspace(props: LiveWorkspaceProps) {
  const { response, context, included, onReplace, onNavigate, onLockChange } =
    props;
  const [view, setView] = useState('ledger');
  const [filter, setFilter] = useState<ReviewFilter>('All');
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [evidenceOpen, setEvidenceOpen] = useState(false);
  const [originalOpen, setOriginalOpen] = useState(false);
  const [reverse, setReverse] = useState(false);
  const [breakdownOpen, setBreakdownOpen] = useState(false);
  const active = useRef<AbortController | null>(null);
  const editRef = useRef<HTMLTextAreaElement>(null);
  const claimRef = useRef<HTMLElement>(null);
  const caseGridRef = useRef<HTMLDivElement>(null);
  const result = response.claim_results[0];
  const verdict = verdictDisplay(result);
  const summary = evidenceSummary(response);
  const cases = perspectivePackage(response, included);
  const hasEvidence = result.observations.length > 0;
  const unresolved = matchesReviewFilter(response, 'Unresolved');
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
      onNavigate(1);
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

  function swapCases() {
    const nodes = Array.from(
      caseGridRef.current?.children ?? [],
    ) as HTMLElement[];
    const before = new Map(
      nodes.map((node) => [node.dataset.side, node.getBoundingClientRect()]),
    );
    flushSync(() => setReverse((value) => !value));
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    for (const node of nodes) {
      const previous = before.get(node.dataset.side);
      if (!previous) continue;
      const next = node.getBoundingClientRect();
      node.animate(
        [
          {
            transform: `translate(${previous.left - next.left}px, ${previous.top - next.top}px)`,
          },
          { transform: 'translate(0, 0)' },
        ],
        { duration: 240, easing: 'cubic-bezier(.2,0,.38,.9)' },
      );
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
    reverse,
    setReverse,
    breakdownOpen,
    setBreakdownOpen,
    active,
    editRef,
    claimRef,
    caseGridRef,
    result,
    verdict,
    summary,
    cases,
    hasEvidence,
    unresolved,
    source,
    claimType,
    showClaim,
    edit,
    cancelEdit,
    saveEdit,
    swapCases,
  };
}
export type LiveWorkspaceState = ReturnType<typeof useLiveWorkspace>;
