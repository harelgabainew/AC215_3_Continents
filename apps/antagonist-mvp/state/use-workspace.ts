'use client';
import { LIVE_EXAMPLE } from '@/api/client';
import type { LiveAnalysis } from '@/api/contracts';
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
import { useEffect, useRef, useState } from 'react';
import { flushSync } from 'react-dom';

import { useDemoTools } from '@/demo/use-demo-tools';
const stages = ['Discussion', 'Claims & evidence', 'Perspectives'];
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
  const [mode, setMode] = useState('claim'),
    [step, setStep] = useState(0),
    [analysis, setAnalysis] = useState<Analysis | null>(null),
    [selected, setSelected] = useState('C1');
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
  const [liveText, setLiveText] = useState(LIVE_EXAMPLE);
  const [liveAnalysis, setLiveAnalysis] = useState<LiveAnalysis | null>(null);
  const [liveContext, setLiveContext] = useState<ReviewContext>({
    question: '',
    sourceUrl: '',
    originalText: '',
  });
  const [liveIncluded, setLiveIncluded] = useState(true);
  const [liveEditing, setLiveEditing] = useState(false);
  const [synthesisOpen, setSynthesisOpen] = useState(false);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const mounted = useRef(false);
  const caseGridRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (mounted.current) headingRef.current?.focus({ preventScroll: true });
    mounted.current = true;
  }, [step]);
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
      setMode('discussion');
      setLiveAnalysis(null);
      setText(text);
      setQuestion(question);
      setAnalysis(next);
      setEvidenceIds([]);
      setSynthesisOpen(false);
      setStep(1);
      setFilter('All');
      setEditId(null);
      setSelected('C1');
      setView('ledger');
      setBusy(false);
      setError('');
    });
  });
  function go(n: number) {
    setStep(n);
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
    if (mode === 'claim') return; // Live submission has its own component and state.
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
          setAnalysis(next);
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
    const m = String(value);
    setMode(m);
    setError('');
    setAnalysis(null);
    setLiveAnalysis(null);
    setEvidenceIds([]);
    setSynthesisOpen(false);
    if (m === 'image') setText('');
    else if (m !== 'claim') {
      setText(demoText);
      setQuestion(demoQuestion);
    }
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
      setStep(1);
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
    text,
    setText,
    question,
    setQuestion,
    sourceUrl,
    setSourceUrl,
    mode,
    setMode,
    step,
    setStep,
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
    setLiveText,
    liveAnalysis,
    setLiveAnalysis,
    liveContext,
    setLiveContext,
    liveIncluded,
    setLiveIncluded,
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
    stages,
  };
}
export type WorkspaceState = ReturnType<typeof useWorkspace>;
