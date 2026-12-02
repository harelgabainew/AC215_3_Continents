'use client';
import type { LiveAnalysis } from '@/api/contracts';
import { isAbortError, submitSingleClaim } from '@/api/client';
import { readSavedDiscussion } from '@/api/discussion-client';
import { handOffToResults } from '@/features/workspace/checkpoint/handoff';
import {
  analyze,
  cases,
  demoQuestion,
  demoText,
  evidencePool,
  revise,
  type Analysis,
} from '@/demo/analysis';
import type { ReviewContext } from '@/features/review/model';
import { useEffect, useReducer, useRef, useState } from 'react';
import {
  initialWorkflow,
  workflowReducer,
  isDemoMode,
  type Stage,
  type InputMode,
} from './workflow';
import { flushSync } from 'react-dom';

import { useDemoTools } from '@/demo/use-demo-tools';

/** A Single claim request in flight, or the failure it ended with. */
export type LiveRequest =
  | { kind: 'idle' }
  | { kind: 'loading'; text: string }
  | { kind: 'failed'; text: string; message: string };

const claimStages = ['Your input', 'Claims & evidence'];
const demoStages = [...claimStages, 'Perspectives'];
const phaseLabels = [
  'Preparing discussion',
  'Extracting & grouping claims',
  'Loading illustrative evidence',
  'Calculating comparisons',
  'Preparing shared cases',
];

export function useWorkspace() {
  const [text, setText] = useState(demoText),
    [question, setQuestion] = useState(demoQuestion),
    [sourceUrl, setSourceUrl] = useState('');
  const [workflow, dispatch] = useReducer(workflowReducer, initialWorkflow);
  const [storageReady, setStorageReady] = useState(false);
  useEffect(() => {
    let mounted = true;
    // Resolve browser persistence before mounting a costly Single claim readiness probe.
    void Promise.resolve().then(() => {
      if (!mounted) return;
      if (readSavedDiscussion())
        dispatch({ type: 'mode', mode: 'discussion_live' });
      setStorageReady(true);
    });
    return () => {
      mounted = false;
    };
  }, []);
  const { mode, step, analysis, liveAnalysis, liveText, liveContext } =
    workflow;
  const [selected, setSelected] = useState('C1');
  const [liveReferenceDate, setLiveReferenceDate] = useState('');
  const setAnalysis = (analysis: Analysis) =>
    dispatch({ type: 'demo-edit', analysis });
  const setLiveText = (text: string) => dispatch({ type: 'live-text', text });
  const clearLiveAnalysis = () => dispatch({ type: 'live-clear' });
  const acceptLiveResult = (response: LiveAnalysis) => {
    dispatch({ type: 'live-result', response });
    go(1);
  };
  // The claim request lives here, not in the input form, so it survives the
  // move to Claims & evidence while the result is pending.
  const [liveRequest, setLiveRequest] = useState<LiveRequest>({
    kind: 'idle',
  });
  const liveAbort = useRef<AbortController | null>(null);
  // Set when a pending claim resolves, so the results heading takes focus and
  // assistive technology hears that the analysis finished.
  const resultArrived = useRef(false);
  useEffect(() => () => liveAbort.current?.abort(), []);
  async function submitLiveClaim(claim: string) {
    liveAbort.current?.abort();
    const controller = new AbortController();
    liveAbort.current = controller;
    setLiveRequest({ kind: 'loading', text: claim });
    dispatch({ type: 'live-pending' });
    go(1);
    try {
      const response = await submitSingleClaim(claim, controller.signal, {
        reference_date: liveReferenceDate,
      });
      if (controller.signal.aborted || liveAbort.current !== controller) return;
      resultArrived.current = true;
      handOffToResults(() => {
        setLiveRequest({ kind: 'idle' });
        acceptLiveResult(response);
      });
    } catch (e) {
      if (
        controller.signal.aborted ||
        isAbortError(e) ||
        liveAbort.current !== controller
      )
        return;
      setLiveRequest({
        kind: 'failed',
        text: claim,
        message:
          e instanceof Error
            ? e.message
            : 'The claim could not be submitted. Please retry.',
      });
    }
  }
  function dropLiveRequest() {
    liveAbort.current?.abort();
    liveAbort.current = null;
    setLiveRequest({ kind: 'idle' });
  }
  function cancelLiveClaim() {
    dropLiveRequest();
    go(0);
  }
  const replaceLiveResult = (response: LiveAnalysis) =>
    dispatch({ type: 'live-result', response, replace: true });
  const setLiveContext = (context: Partial<ReviewContext>) =>
    dispatch({ type: 'context', context });
  const [busy, setBusy] = useState(false),
    [phase, setPhase] = useState(0),
    [error, setError] = useState(''),
    [editId, setEditId] = useState<string | null>(null),
    [editText, setEditText] = useState('');
  const [filter, setFilter] = useState('All'),
    [view, setView] = useState('ledger'),
    [image, setImage] = useState<string | null>(null),
    [imageName, setImageName] = useState(''),
    [reverse, setReverse] = useState(false);
  const [evidenceIds, setEvidenceIds] = useState<string[]>([]);
  const [liveEditing, setLiveEditing] = useState(false);
  const [synthesisOpen, setSynthesisOpen] = useState(false);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const mounted = useRef(false);
  const caseGridRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (mounted.current) headingRef.current?.focus({ preventScroll: true });
    mounted.current = true;
  }, [step]);
  useEffect(() => {
    if (!resultArrived.current || !liveAnalysis) return;
    resultArrived.current = false;
    headingRef.current?.focus({ preventScroll: true });
  }, [liveAnalysis]);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const imageRef = useRef<string | null>(null);
  useEffect(
    () => () => {
      if (timer.current) clearInterval(timer.current);
      if (imageRef.current) URL.revokeObjectURL(imageRef.current);
    },
    [],
  );
  useDemoTools(analysis, (next, text, question) => {
    if (timer.current) clearInterval(timer.current);
    flushSync(() => {
      dispatch({ type: 'demo-result', analysis: next, mode: 'discussion' });
      setText(text);
      setQuestion(question);
      setEvidenceIds([]);
      setSynthesisOpen(false);
      dispatch({ type: 'navigate', step: 1 });
      setFilter('All');
      setEditId(null);
      setSelected('C1');
      setView('ledger');
      setBusy(false);
      setError('');
    });
  });
  function go(n: Stage) {
    dispatch({ type: 'navigate', step: n });
    setEditId(null);
    setError('');
    window.scrollTo({
      top: 0,
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches
        ? 'instant'
        : 'smooth',
    });
  }
  function run() {
    if (!isDemoMode(mode)) return; // Live submissions have their own components and state.
    setError('');
    if (mode === 'image' && !image) {
      setError('Choose a screenshot and enter its transcript.');
      return;
    }
    try {
      const next = analyze(text, question, sourceUrl);
      setBusy(true);
      setPhase(0);
      let p = 0;
      timer.current = setInterval(() => {
        p++;
        if (p >= phaseLabels.length) {
          if (timer.current) clearInterval(timer.current);
          dispatch({
            type: 'demo-result',
            analysis: next,
            mode: mode as 'discussion' | 'image',
          });
          setEvidenceIds([]);
          setSynthesisOpen(false);
          setSelected('C1');
          setView('ledger');
          setFilter('All');
          setBusy(false);
          go(1);
        } else setPhase(p);
      }, 400);
    } catch (e) {
      setError((e as Error).message);
    }
  }
  function cancel() {
    if (timer.current) clearInterval(timer.current);
    setBusy(false);
    setPhase(0);
  }
  function changeMode(value: unknown) {
    if (
      value !== 'claim' &&
      value !== 'discussion' &&
      value !== 'image' &&
      value !== 'discussion_live'
    )
      return;
    const m = value;
    cancel();
    dropLiveRequest();
    dispatch({ type: 'mode', mode: m });
    setError('');
    setEvidenceIds([]);
    setSynthesisOpen(false);
    if (m === 'image') setText('');
    else if (isDemoMode(m)) {
      setText(demoText);
      setQuestion(demoQuestion);
    }
  }
  function newInvestigation(mode: InputMode) {
    setLiveReferenceDate('');
    cancel();
    dropLiveRequest();
    dispatch({ type: 'reset', mode });
    setText('');
    setQuestion('');
    setSourceUrl('');
    if (imageRef.current) URL.revokeObjectURL(imageRef.current);
    imageRef.current = null;
    setImage(null);
    setImageName('');
    setEvidenceIds([]);
    setSynthesisOpen(false);
    setReverse(false);
    go(0);
  }
  function upload(file?: File) {
    if (!file) return;
    if (
      !['image/png', 'image/jpeg', 'image/webp'].includes(file.type) ||
      file.size > 5 * 1024 * 1024
    ) {
      setError('Choose a PNG, JPEG or WebP image under 5 MB.');
      return;
    }
    if (imageRef.current) URL.revokeObjectURL(imageRef.current);
    const url = URL.createObjectURL(file);
    imageRef.current = url;
    setImage(url);
    setImageName(file.name);
    setError('');
  }
  function saveEdit() {
    if (!analysis || !editId) return;
    try {
      setAnalysis(revise(analysis, editId, editText));
      setEditId(null);
      setError('');
    } catch (e) {
      setError((e as Error).message);
    }
  }
  const eligible = analysis?.claims.filter((c) => !c.excluded) || [];
  const caseData = analysis ? cases(analysis) : null;
  const pool = analysis ? evidencePool(analysis) : [];
  const visibleClaims =
    analysis?.claims.filter(
      (c) =>
        filter === 'All' ||
        (filter === 'With evidence'
          ? c.evidenceIds.length > 0
          : c.verdict === 'Insufficient evidence' ||
            c.verdict === 'Context-dependent'),
    ) || [];
  const showClaim = (id: string) => {
    flushSync(() => {
      setSelected(id);
      setView('ledger');
      setFilter('All');
      dispatch({ type: 'navigate', step: 1 });
      setEditId(null);
      setError('');
    });
    const target = document.getElementById('claim-' + id);
    target?.focus({ preventScroll: true });
    target?.scrollIntoView({
      block: 'center',
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches
        ? 'instant'
        : 'smooth',
    });
  };
  const showEvidence = (ids: string[]) => setEvidenceIds(ids);
  function swapCases() {
    const nodes = Array.from(
      caseGridRef.current?.children || [],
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
    storageReady,
    text,
    setText,
    question,
    setQuestion,
    sourceUrl,
    setSourceUrl,
    mode,
    step,
    analysis,
    setAnalysis,
    selected,
    setSelected,
    busy,
    setBusy,
    phase,
    setPhase,
    error,
    setError,
    editId,
    setEditId,
    editText,
    setEditText,
    filter,
    setFilter,
    view,
    setView,
    image,
    setImage,
    imageName,
    setImageName,
    reverse,
    setReverse,
    evidenceIds,
    setEvidenceIds,
    liveText,
    liveReferenceDate,
    setLiveReferenceDate,
    setLiveText,
    liveAnalysis,
    clearLiveAnalysis,
    acceptLiveResult,
    liveRequest,
    submitLiveClaim,
    cancelLiveClaim,
    replaceLiveResult,
    newInvestigation,
    liveContext,
    setLiveContext,
    liveEditing,
    setLiveEditing,
    synthesisOpen,
    setSynthesisOpen,
    headingRef,
    mounted,
    caseGridRef,
    timer,
    imageRef,
    go,
    run,
    cancel,
    changeMode,
    upload,
    saveEdit,
    eligible,
    caseData,
    pool,
    visibleClaims,
    showClaim,
    showEvidence,
    swapCases,
    phaseLabels,
    stages: mode === 'claim' ? claimStages : demoStages,
  };
}
export type WorkspaceState = ReturnType<typeof useWorkspace>;
