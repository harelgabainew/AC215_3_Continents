'use client';
import { useEffect, useRef, useState } from 'react';
import { flushSync } from 'react-dom';
import {
  ArrowRight,
  ArrowLeft,
  GitBranch,
  Scale,
  FileText,
  MessageSquare,
  ImageIcon,
  Check,
  Database,
  RotateCcw,
  Pencil,
  AlertCircle,
  ChevronRight,
  Link2,
} from 'lucide-react';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Progress } from '@/components/ui/progress';
import { Checkbox } from '@/components/ui/checkbox';
import SingleClaimInput from '@/components/single-claim-input';
import LiveWorkspace from '@/components/live-workspace';
import { LIVE_EXAMPLE } from '@/lib/live-api';
import type { LiveAnalysis } from '@/lib/live-analysis';
import type { ReviewContext } from '@/lib/live-review';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from '@/components/ui/sheet';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';
import {
  analyze,
  revise,
  calculation,
  graph,
  cases,
  evidencePool,
  demoText,
  demoQuestion,
  verdictClass,
  type Analysis,
  type Claim,
  type Evidence,
} from '@/lib/analysis';
const stages = ['Discussion', 'Claims & evidence', 'Perspectives'];
const phaseLabels = [
  'Preparing discussion',
  'Extracting & grouping claims',
  'Loading illustrative evidence',
  'Calculating comparisons',
  'Preparing shared cases',
];
function Badge({ claim }: { claim: Claim }) {
  return (
    <span className={`verdict ${verdictClass(claim.verdict)}`}>
      <span aria-hidden="true">
        {claim.verdict === 'Supported'
          ? '✓'
          : claim.verdict === 'Refuted'
            ? '×'
            : claim.verdict === 'Opinion'
              ? '○'
              : '!'}
      </span>
      {claim.verdict}
    </span>
  );
}
function EvidenceCard({ e }: { e: Evidence }) {
  const calc = calculation(e);
  return (
    <article className="evidence-card">
      <div className="row spread">
        <span className="evidence-id">
          {e.id} / {e.provider}
        </span>
        <span className="small-label">Illustrative fixture</span>
      </div>
      <h3>{e.title}</h3>
      <div className="value-pair">
        {e.values.map((v, i) => (
          <div key={i}>
            <span>{e.periods[i]}</span>
            <strong>
              {v.toLocaleString('en-US', { maximumFractionDigits: 2 })}
              <small>{e.unit}</small>
            </strong>
            <div className="value-track">
              <div style={{ width: `${(v / Math.max(...e.values)) * 100}%` }} />
            </div>
          </div>
        ))}
      </div>
      <div className="calculation">
        <span>REPRODUCIBLE CALCULATION</span>
        <code>
          {e.values[1].toLocaleString()} − {e.values[0].toLocaleString()} ={' '}
          {calc.difference.toLocaleString()} {calc.unit}
        </code>
        <code>
          {calc.expression} = {calc.percentChange?.toFixed(2) ?? 'undefined'}%
        </code>
      </div>
      <details>
        <summary>
          Definition & provenance <ChevronRight size={15} />
        </summary>
        <dl className="metadata">
          <dt>Metric ID</dt>
          <dd>{e.metric}</dd>
          <dt>Geography</dt>
          <dd>{e.geography}</dd>
          <dt>Population</dt>
          <dd>{e.population}</dd>
          <dt>Period</dt>
          <dd>2023–2024</dd>
          <dt>Definition</dt>
          <dd>{e.interpretation}</dd>
          <dt>Provenance</dt>
          <dd>
            Bundled demo fixture v1. No provider query or retrieval timestamp;
            these are not verified public statistics.
          </dd>
        </dl>
      </details>
    </article>
  );
}
export default function Home() {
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
  const current = useRef(analysis);
  current.current = analysis;
  useEffect(
    () => () => {
      if (timer.current) clearInterval(timer.current);
      if (imageRef.current) URL.revokeObjectURL(imageRef.current);
    },
    [],
  );
  useEffect(() => {
    type Context = {
      registerTool: (
        tool: {
          name: string;
          description: string;
          inputSchema: object;
          annotations: object;
          execute: (v: unknown) => unknown;
        },
        options: { signal: AbortSignal },
      ) => void | Promise<void>;
    };
    const context = (document as Document & { modelContext?: Context })
      .modelContext;
    if (!context) return;
    const lifecycle = new AbortController();
    const tool = {
      name: 'analyze_demo_discussion',
      description:
        'Analyze text using illustrative fixtures and open the combined claim and evidence review. No live verification. Replaces the current in-page analysis.',
      inputSchema: {
        type: 'object',
        properties: {
          text: { type: 'string', minLength: 1, maxLength: 15000 },
          question: { type: 'string', maxLength: 500 },
        },
        required: ['text'],
        additionalProperties: false,
      },
      annotations: { readOnlyHint: false, untrustedContentHint: true },
      execute(input: unknown) {
        const p = input as { text?: unknown; question?: unknown };
        if (
          !p ||
          typeof p.text !== 'string' ||
          (p.question !== undefined && typeof p.question !== 'string') ||
          (typeof p.question === 'string' && p.question.length > 500)
        )
          throw new Error('Provide text and an optional question.');
        const next = analyze(p.text, (p.question as string) || '');
        if (timer.current) clearInterval(timer.current);
        flushSync(() => {
          setMode('discussion');
          setLiveAnalysis(null);
          setText(p.text as string);
          setQuestion((p.question as string) || '');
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
        return {
          mode: next.mode,
          claimCount: next.claims.length,
          claims: next.claims.map((c) => ({ id: c.id, verdict: c.verdict })),
        };
      },
    };
    try {
      void Promise.resolve(
        context.registerTool(tool, { signal: lifecycle.signal }),
      ).catch(() => {});
      void Promise.resolve(
        context.registerTool(
          {
            name: 'read_demo_analysis',
            description:
              'Read the current illustrative claim analysis and shared evidence IDs.',
            inputSchema: {
              type: 'object',
              properties: {},
              additionalProperties: false,
            },
            annotations: { readOnlyHint: true, untrustedContentHint: true },
            execute() {
              const a = current.current;
              return a
                ? {
                    mode: a.mode,
                    claims: a.claims,
                    sharedEvidenceIds: evidencePool(a).map((e) => e.id),
                  }
                : { status: 'no_analysis' };
            },
          },
          { signal: lifecycle.signal },
        ),
      ).catch(() => {});
    } catch {
      /* The app also works in browsers without WebMCP. */
    }
    return () => lifecycle.abort();
  }, []);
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
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand" aria-label="Antagonist">
          antagonist<span>.</span>
        </div>
        <details className="demo-info">
          <summary>{mode === 'claim' ? 'Live single claim' : 'Demo'}</summary>
          <p>
            {mode === 'claim'
              ? 'Single claims use live analysis and source observations. The full review, evidence map and Perspectives workspace are available. Live case generation and synthesis are not built yet. Discussion, screenshot, Opinion and Context-dependent still use the demo.'
              : 'Illustrative data and scripted cases. No live fact checking or automatic OCR in this mode. Your input stays in this page and clears on refresh.'}
          </p>
        </details>
      </header>
      <main
        className={`workspace step-${step}`}
        key={mode === 'claim' ? 'live' : step}
      >
        <nav className="workflow" aria-label="Analysis workflow">
          {stages.map((s, i) => (
            <button
              key={s}
              disabled={
                busy ||
                liveEditing ||
                !!editId ||
                (mode === 'claim' ? i > 0 && !liveAnalysis : i > 0 && !analysis)
              }
              onClick={() => go(i)}
              className={`workflow-step ${i === step ? 'current' : ''} ${(mode === 'claim' ? liveAnalysis : analysis) && i < step ? 'done' : ''}`}
              aria-current={i === step ? 'step' : undefined}
            >
              <span>
                {(mode === 'claim' ? liveAnalysis : analysis) && i < step ? (
                  <Check size={14} />
                ) : (
                  i + 1
                )}
              </span>
              <b>{s}</b>
              {i < stages.length - 1 && <ArrowRight size={16} />}
            </button>
          ))}
        </nav>
        {error && (
          <div role="alert" className="notice error">
            <AlertCircle size={17} />
            {error}
          </div>
        )}
        {step === 0 ? (
          <>
            <div className="page-heading">
              <div>
                <p className="eyebrow">A new investigation</p>
                <h1 ref={headingRef} tabIndex={-1}>
                  What’s the claim?
                </h1>
                <p>One question. Every side of the evidence.</p>
              </div>
            </div>
            <div className="input-grid">
              <section className="panel input-panel">
                <div className="panel-title">
                  <span className="small-label">
                    {mode === 'claim'
                      ? 'Check one claim against source evidence.'
                      : 'Illustrative demo · try a discussion or screenshot transcript.'}
                  </span>
                  {mode !== 'claim' && (
                    <button
                      className="text-button"
                      disabled={busy}
                      onClick={() => {
                        setMode('discussion');
                        setText(demoText);
                        setQuestion(demoQuestion);
                        setSourceUrl('');
                        setError('');
                      }}
                    >
                      <RotateCcw size={14} />
                      Load example
                    </button>
                  )}
                </div>
                <fieldset disabled={busy}>
                  <Tabs value={mode} onValueChange={changeMode}>
                    <TabsList className="input-tabs">
                      <TabsTrigger value="discussion">
                        <MessageSquare />
                        Discussion · Demo
                      </TabsTrigger>
                      <TabsTrigger value="claim">
                        <FileText />
                        Single claim
                      </TabsTrigger>
                      <TabsTrigger value="image">
                        <ImageIcon />
                        Screenshot · Demo
                      </TabsTrigger>
                    </TabsList>
                    <TabsContent value="discussion">
                      <label className="field-label" htmlFor="discussion">
                        Discussion text
                      </label>
                      <textarea
                        id="discussion"
                        value={text}
                        onChange={(e) => setText(e.target.value)}
                        maxLength={15000}
                      />
                    </TabsContent>
                    <TabsContent value="claim">
                      {mode === 'claim' && (
                        <SingleClaimInput
                          text={liveText}
                          onChange={(value) => {
                            setLiveText(value);
                            setLiveAnalysis(null);
                          }}
                          onStart={() => setLiveAnalysis(null)}
                          onResult={(response) => {
                            setLiveAnalysis(response);
                            setLiveContext((current) => ({
                              ...current,
                              originalText: response.submitted_text,
                            }));
                            setLiveIncluded(true);
                            go(1);
                          }}
                        />
                      )}
                    </TabsContent>
                    <TabsContent value="image">
                      <label className="upload-box" htmlFor="screenshot">
                        <ImageIcon size={25} />
                        <strong>{imageName || 'Choose a screenshot'}</strong>
                        <span>
                          PNG, JPEG or WebP · up to 5 MB · stays in this page
                        </span>
                        <input
                          id="screenshot"
                          type="file"
                          accept="image/png,image/jpeg,image/webp"
                          onChange={(e) => upload(e.target.files?.[0])}
                        />
                      </label>
                      {image && (
                        <img
                          className="screenshot-preview"
                          src={image}
                          alt="Uploaded discussion for transcription"
                        />
                      )}
                      <p className="demo-note">
                        Manual transcription in this prototype. Paste the
                        visible text below and correct any numbers before
                        analyzing; automatic OCR is not connected.
                      </p>
                      <label className="field-label" htmlFor="transcript">
                        Screenshot transcript
                      </label>
                      <textarea
                        id="transcript"
                        placeholder="Paste or type the text from the screenshot…"
                        value={text}
                        onChange={(e) => setText(e.target.value)}
                        maxLength={15000}
                      />
                    </TabsContent>
                  </Tabs>
                  {mode === 'claim' && (
                    <details className="context-options">
                      <summary>
                        Question &amp; source <span>optional</span>
                      </summary>
                      <label className="field-label" htmlFor="live-question">
                        Central question <span>optional</span>
                      </label>
                      <input
                        id="live-question"
                        value={liveContext.question}
                        maxLength={500}
                        onChange={(event) =>
                          setLiveContext((current) => ({
                            ...current,
                            question: event.target.value,
                          }))
                        }
                      />
                      <p className="small-label">
                        Organizes the review and Perspectives. Verification
                        checks the claim itself.
                      </p>
                      <details className="source-option">
                        <summary>
                          <Link2 size={14} /> Add original source URL{' '}
                          <span>optional</span>
                        </summary>
                        <label className="sr-only" htmlFor="live-source-url">
                          Original source URL
                        </label>
                        <input
                          id="live-source-url"
                          type="url"
                          placeholder="https://…"
                          value={liveContext.sourceUrl}
                          maxLength={2000}
                          onChange={(event) =>
                            setLiveContext((current) => ({
                              ...current,
                              sourceUrl: event.target.value,
                            }))
                          }
                        />
                        <p className="small-label">
                          Saved as your reference. The source page is not
                          fetched or verified.
                        </p>
                      </details>
                    </details>
                  )}
                  {mode !== 'claim' && (
                    <details className="context-options">
                      <summary>
                        Question & source <span>optional</span>
                      </summary>
                      <label className="field-label" htmlFor="question">
                        Central question <span>optional</span>
                      </label>
                      <input
                        id="question"
                        value={question}
                        onChange={(e) => setQuestion(e.target.value)}
                        maxLength={500}
                      />
                      <details className="source-option">
                        <summary>
                          <Link2 size={14} />
                          Add original source URL <span>optional</span>
                        </summary>
                        <label className="sr-only" htmlFor="source-url">
                          Original source URL
                        </label>
                        <input
                          id="source-url"
                          type="url"
                          placeholder="https://…"
                          value={sourceUrl}
                          onChange={(e) => setSourceUrl(e.target.value)}
                          maxLength={2000}
                        />
                        <p className="small-label">
                          Saved as a reference; this demo does not fetch the
                          page.
                        </p>
                      </details>
                    </details>
                  )}
                </fieldset>
                {mode !== 'claim' &&
                  (busy ? (
                    <div className="processing" aria-live="polite">
                      <div className="row spread">
                        <span>{phaseLabels[phase]}</span>
                        <button className="text-button" onClick={cancel}>
                          Cancel
                        </button>
                      </div>
                      <Progress
                        value={((phase + 1) / phaseLabels.length) * 100}
                        aria-label="Demo analysis progress"
                      />
                      <p>Walking through the demo workflow…</p>
                    </div>
                  ) : (
                    <div className="input-bottom">
                      <span>
                        {text.length.toLocaleString()} / 15,000 characters
                      </span>
                      <button
                        className="primary"
                        disabled={!text.trim()}
                        onClick={run}
                      >
                        Analyze discussion
                        <ArrowRight size={17} />
                      </button>
                    </div>
                  ))}
              </section>
            </div>
          </>
        ) : mode === 'claim' && liveAnalysis ? (
          <LiveWorkspace
            response={liveAnalysis}
            context={liveContext}
            included={liveIncluded}
            step={step}
            headingRef={headingRef}
            onInclude={setLiveIncluded}
            onReplace={(response) => {
              setLiveAnalysis(response);
              setLiveText(response.submitted_text);
            }}
            onNavigate={go}
            onLockChange={setLiveEditing}
            onNew={() => {
              setLiveText('');
              setLiveAnalysis(null);
              setLiveContext({ question: '', sourceUrl: '', originalText: '' });
              setLiveIncluded(true);
              setText('');
              setQuestion('');
              setSourceUrl('');
              setAnalysis(null);
              setMode('discussion');
              setImage(null);
              setImageName('');
              go(0);
            }}
          />
        ) : (
          analysis && (
            <>
              <div className="page-heading">
                <div>
                  <p className="eyebrow">
                    {step === 1
                      ? 'Claims & evidence'
                      : 'One question · One shared evidence pool'}
                  </p>
                  <h1 ref={headingRef} tabIndex={-1}>
                    {step === 1
                      ? 'What does the evidence say?'
                      : analysis.question}
                  </h1>
                  {step === 1 && (
                    <p className="question-line">{analysis.question}</p>
                  )}
                </div>
              </div>
              {step === 1 && (
                <>
                  <Tabs value={view} onValueChange={(v) => setView(String(v))}>
                    <div className="review-toolbar">
                      <TabsList className="view-tabs">
                        <TabsTrigger value="ledger" disabled={!!editId}>
                          <FileText />
                          Claim review
                        </TabsTrigger>
                        <TabsTrigger value="graph" disabled={!!editId}>
                          <GitBranch />
                          Evidence map
                        </TabsTrigger>
                      </TabsList>
                      <span className="small-label">
                        {analysis.claims.length} claims · {eligible.length}{' '}
                        included in perspectives
                      </span>
                    </div>
                    <TabsContent value="ledger">
                      <div
                        className="claim-filters"
                        role="group"
                        aria-label="Filter claims"
                      >
                        {['All', 'With evidence', 'Unresolved'].map((label) => (
                          <button
                            key={label}
                            type="button"
                            aria-pressed={filter === label}
                            disabled={!!editId}
                            onClick={() => setFilter(label)}
                          >
                            {label}
                          </button>
                        ))}
                      </div>
                      <div className="combined-claims">
                        {visibleClaims.map((c) => (
                          <article
                            id={'claim-' + c.id}
                            key={c.id}
                            tabIndex={-1}
                            aria-labelledby={'title-' + c.id}
                            className={`claim-review ${selected === c.id ? 'selected' : ''} ${c.excluded ? 'excluded' : ''}`}
                          >
                            <div className="claim-review-meta">
                              <span className="small-label">
                                {c.id} / {c.type}
                                {c.excluded
                                  ? ' · Excluded from perspectives'
                                  : ''}
                              </span>
                              <div className="row">
                                <button
                                  className="text-button"
                                  disabled={!!editId}
                                  onClick={() => {
                                    setEditId(c.id);
                                    setEditText(c.text);
                                    setSelected(c.id);
                                  }}
                                  aria-label={`Edit ${c.id}`}
                                >
                                  <Pencil size={13} />
                                  Edit
                                </button>
                                <label className="include-control">
                                  <Checkbox
                                    checked={!c.excluded}
                                    onCheckedChange={(checked) =>
                                      setAnalysis({
                                        ...analysis,
                                        claims: analysis.claims.map((x) =>
                                          x.id === c.id
                                            ? { ...x, excluded: !checked }
                                            : x,
                                        ),
                                      })
                                    }
                                    aria-label={`Include ${c.id} in perspectives`}
                                  />
                                  Include
                                </label>
                              </div>
                            </div>
                            <h2 id={'title-' + c.id}>{c.text}</h2>
                            {editId === c.id ? (
                              <div className="edit-area">
                                <label className="sr-only" htmlFor="edit-claim">
                                  Edit {c.id}
                                </label>
                                <textarea
                                  id="edit-claim"
                                  autoFocus
                                  value={editText}
                                  maxLength={2000}
                                  onChange={(e) => setEditText(e.target.value)}
                                />
                                <p className="small-label">
                                  Save to update the verdict and evidence for
                                  this wording.
                                </p>
                                <div className="row">
                                  <button
                                    className="primary"
                                    onClick={saveEdit}
                                  >
                                    Save claim
                                  </button>
                                  <button
                                    className="secondary"
                                    onClick={() => {
                                      setEditId(null);
                                      setError('');
                                    }}
                                  >
                                    Cancel
                                  </button>
                                </div>
                              </div>
                            ) : (
                              <>
                                <div className="claim-conclusion">
                                  <Badge claim={c} />
                                  <p>{c.reason}</p>
                                </div>
                                {!!c.evidenceIds.length && (
                                  <div
                                    className="inline-evidence"
                                    aria-label={`Evidence for ${c.id}`}
                                  >
                                    {analysis.evidence
                                      .filter((e) =>
                                        c.evidenceIds.includes(e.id),
                                      )
                                      .map((e) => {
                                        const calc = calculation(e);
                                        return (
                                          <button
                                            className="evidence-summary"
                                            key={e.id}
                                            onClick={() => showEvidence([e.id])}
                                            aria-label={`Inspect ${e.title}: calculation and provenance`}
                                          >
                                            <span className="evidence-summary-name">
                                              <span className="small-label">
                                                {e.provider} · Illustrative
                                              </span>
                                              <strong>{e.title}</strong>
                                            </span>
                                            <span className="evidence-summary-values">
                                              <span>
                                                {e.periods[0]}:{' '}
                                                {e.values[0].toLocaleString(
                                                  'en-US',
                                                )}{' '}
                                                {e.unit}{' '}
                                                <span aria-hidden="true">
                                                  →
                                                </span>{' '}
                                                {e.periods[1]}:{' '}
                                                {e.values[1].toLocaleString(
                                                  'en-US',
                                                )}{' '}
                                                {e.unit}
                                              </span>
                                              <small>
                                                Change:{' '}
                                                {calc.difference > 0 ? '+' : ''}
                                                {calc.difference.toLocaleString(
                                                  'en-US',
                                                  { maximumFractionDigits: 2 },
                                                )}{' '}
                                                {calc.unit}
                                              </small>
                                            </span>
                                            <ArrowRight
                                              size={16}
                                              aria-hidden="true"
                                            />
                                          </button>
                                        );
                                      })}
                                  </div>
                                )}
                              </>
                            )}
                            <details className="claim-source">
                              <summary>
                                Original{' '}
                                {c.segments.length === 1
                                  ? 'comment'
                                  : `comments · ${c.segments.length} mentions grouped`}
                                <ChevronRight size={14} />
                              </summary>
                              {analysis.segments
                                .filter((segment) =>
                                  c.segments.includes(segment.id),
                                )
                                .map((segment) => (
                                  <div
                                    className="source-segment"
                                    key={segment.id}
                                  >
                                    <div className="row">
                                      <strong>{segment.author}</strong>
                                      <span className="small-label">
                                        {segment.id}
                                      </span>
                                    </div>
                                    <p>{segment.text}</p>
                                  </div>
                                ))}
                            </details>
                          </article>
                        ))}
                        {!visibleClaims.length && (
                          <p className="section-note">
                            No claims in this group.
                          </p>
                        )}
                      </div>
                    </TabsContent>
                    <TabsContent value="graph">
                      <section className="panel graph-panel">
                        <div className="section-heading">
                          <div>
                            <h2>From source to conclusion</h2>
                            <p className="small-label">
                              Select a claim or evidence node to inspect it.
                              Repetition is not additional evidence.
                            </p>
                          </div>
                          <span className="small-label">
                            {graph(analysis).nodes.length} nodes ·{' '}
                            {graph(analysis).edges.length} relations
                          </span>
                        </div>
                        <div className="graph-scroll">
                          <div className="graph-columns">
                            <span>ORIGINAL DISCUSSION</span>
                            <span>CANONICAL CLAIM</span>
                            <span>EVIDENCE & CALCULATION</span>
                          </div>
                          {analysis.claims.map((c) => (
                            <div className="graph-row" key={c.id}>
                              <div className="graph-node source-node">
                                <MessageSquare size={16} />
                                <div>
                                  {c.segments.join(' + ')}
                                  <small>
                                    {c.segments.length} source{' '}
                                    {c.segments.length === 1
                                      ? 'comment'
                                      : 'comments'}
                                  </small>
                                </div>
                              </div>
                              <div className="graph-edge">
                                <span>extracted from</span>
                                <ArrowRight size={16} />
                              </div>
                              <button
                                className={`graph-node claim-node ${verdictClass(c.verdict)}`}
                                onClick={() => showClaim(c.id)}
                              >
                                <strong>{c.id}</strong>
                                <div>
                                  {c.text}
                                  <small>
                                    {c.verdict}
                                    {c.excluded
                                      ? ' · Excluded from synthesis'
                                      : ''}
                                  </small>
                                </div>
                              </button>
                              <div className="graph-edge">
                                <span>
                                  {c.evidenceIds.length
                                    ? c.verdict === 'Supported'
                                      ? 'supports'
                                      : c.verdict === 'Refuted'
                                        ? 'refutes'
                                        : 'contextualizes'
                                    : 'unresolved'}
                                </span>
                                <ArrowLeft size={16} />
                              </div>
                              <div className="graph-evidence">
                                {c.evidenceIds.length ? (
                                  c.evidenceIds.map((id) => (
                                    <button
                                      key={id}
                                      className="graph-node"
                                      onClick={() => showEvidence([id])}
                                    >
                                      <Database size={15} />
                                      <div>
                                        {id} ·{' '}
                                        {
                                          analysis.evidence.find(
                                            (e) => e.id === id,
                                          )?.title
                                        }
                                        <small>
                                          Includes calculation K-{id}
                                        </small>
                                      </div>
                                    </button>
                                  ))
                                ) : (
                                  <div className="graph-node no-evidence">
                                    No factual evidence
                                  </div>
                                )}
                              </div>
                            </div>
                          ))}
                          <div className="proposition-node">
                            <Scale size={20} />
                            <div>
                              <span className="small-label">
                                CENTRAL QUESTION · P1
                              </span>
                              <p>{analysis.question}</p>
                            </div>
                          </div>
                        </div>
                      </section>
                    </TabsContent>
                  </Tabs>
                  <div className="bottom-nav">
                    <button
                      className="secondary"
                      disabled={!!editId}
                      onClick={() => go(0)}
                    >
                      <ArrowLeft size={16} />
                      Edit input
                    </button>
                    <button
                      className="primary"
                      disabled={!!editId}
                      onClick={() => go(2)}
                    >
                      Compare the cases
                      <ArrowRight size={16} />
                    </button>
                  </div>
                </>
              )}
              {step === 2 && caseData && (
                <>
                  <div className="comparison-toolbar">
                    <button
                      className="text-button"
                      disabled={!pool.length}
                      onClick={() => showEvidence(pool.map((e) => e.id))}
                    >
                      {pool.length} shared sources <ArrowRight size={14} />
                    </button>
                    <span className="small-label">Illustrative analysis</span>
                    <button className="text-button" onClick={swapCases}>
                      <RotateCcw size={14} />
                      Swap sides
                    </button>
                  </div>
                  <div className="cases-grid" ref={caseGridRef}>
                    {(reverse
                      ? ['refute', 'support']
                      : ['support', 'refute']
                    ).map((side) => {
                      const item = caseData[side as 'support' | 'refute'];
                      return (
                        <section
                          key={side}
                          data-side={side}
                          className={`panel case-panel ${side}`}
                        >
                          <div className="case-title">
                            <p className="side-label">
                              <span aria-hidden="true" />
                              {side === 'support'
                                ? 'Supporting case'
                                : 'Opposing case'}
                            </p>
                            <h2>
                              {!item.points.length
                                ? 'The case remains open.'
                                : side === 'support'
                                  ? 'Higher income in dollars.'
                                  : item.points.some((p) =>
                                        p.ids.includes('E1'),
                                      ) &&
                                      item.points.some((p) =>
                                        p.ids.includes('E3'),
                                      )
                                    ? 'Less purchasing power. Higher unemployment.'
                                    : item.points.some((p) =>
                                          p.ids.includes('E1'),
                                        )
                                      ? 'Higher unemployment.'
                                      : 'Less purchasing power.'}
                            </h2>
                          </div>
                          {item.points.length ? (
                            item.points.map((p, i) => (
                              <div className="argument" key={i}>
                                <span className="argument-number">
                                  0{i + 1}
                                </span>
                                <p>
                                  {p.text}
                                  <span className="citation-row">
                                    {p.ids.map((id) => (
                                      <button
                                        className="id-link"
                                        key={id}
                                        onClick={() => showEvidence([id])}
                                      >
                                        {pool.find((e) => e.id === id)?.title ||
                                          id}
                                        <ArrowRight size={12} />
                                      </button>
                                    ))}
                                  </span>
                                </p>
                              </div>
                            ))
                          ) : (
                            <p className="argument-empty">
                              No grounded case is available for this side with
                              the current question and included evidence.
                            </p>
                          )}
                          <details className="case-caveat">
                            <summary>
                              Limitations <ChevronRight size={14} />
                            </summary>
                            <p>{item.caveat}</p>
                            <p className="pool-note">
                              Shared evidence:{' '}
                              {item.evidenceIds.join(', ') || 'none'}
                            </p>
                          </details>
                        </section>
                      );
                    })}
                  </div>
                  <section className="panel arbiter">
                    <div className="arbiter-heading">
                      <div>
                        <p className="eyebrow">Arbiter synthesis</p>
                        <h2>
                          {analysis.question !== demoQuestion
                            ? 'The question remains open.'
                            : pool.length === 0
                              ? 'There is not enough evidence.'
                              : 'The definition of “better” matters.'}
                        </h2>
                      </div>
                    </div>
                    <p>
                      {analysis.question !== demoQuestion
                        ? 'This prototype has no generated synthesis for a custom question. Claim-level fixture checks remain available, but a future Arbiter must evaluate their relevance to your question.'
                        : pool.length === 0
                          ? 'No evidence remains in the shared pool. Include verifiable claims or supply evidence before constructing a case.'
                          : 'The included illustrative indicators capture different parts of economic wellbeing. They do not justify a single verdict about all households. Define what “improve” means, then inspect the relevant comparisons below.'}
                    </p>
                    <Collapsible
                      open={synthesisOpen}
                      onOpenChange={setSynthesisOpen}
                    >
                      <CollapsibleTrigger className="synthesis-toggle">
                        {synthesisOpen
                          ? 'Hide claim breakdown'
                          : 'Inspect claim breakdown'}
                        <ChevronRight size={15} />
                      </CollapsibleTrigger>
                      <CollapsibleContent className="disclosure-panel">
                        <div className="synthesis-grid">
                          <div>
                            <h3>What the evidence establishes</h3>
                            {eligible.filter((c) => c.evidenceIds.length)
                              .length ? (
                              eligible
                                .filter((c) => c.evidenceIds.length)
                                .map((c) => (
                                  <button
                                    key={c.id}
                                    className="synthesis-item"
                                    onClick={() => showClaim(c.id)}
                                  >
                                    <span>{c.id}</span>
                                    <div>
                                      {c.text}
                                      <Badge claim={c} />
                                    </div>
                                    <ChevronRight size={15} />
                                  </button>
                                ))
                            ) : (
                              <p className="section-note">
                                No included claim has matching evidence.
                              </p>
                            )}
                          </div>
                          <div>
                            <h3>What remains unresolved</h3>
                            {eligible
                              .filter(
                                (c) =>
                                  !c.evidenceIds.length ||
                                  c.verdict === 'Context-dependent',
                              )
                              .map((c) => (
                                <button
                                  key={c.id}
                                  className="synthesis-item"
                                  onClick={() => showClaim(c.id)}
                                >
                                  <AlertCircle size={15} />
                                  <div>
                                    {c.text}
                                    <small>{c.reason}</small>
                                  </div>
                                </button>
                              ))}
                            {!eligible.some(
                              (c) =>
                                !c.evidenceIds.length ||
                                c.verdict === 'Context-dependent',
                            ) && (
                              <p className="section-note">
                                No unresolved included claim; conclusions are
                                still limited to the demo fixtures.
                              </p>
                            )}
                          </div>
                        </div>
                      </CollapsibleContent>
                    </Collapsible>
                    <div className="arbiter-foot">
                      <Check size={15} />
                      Claim verdicts remain visible. Swapping the two cases does
                      not change the synthesis.
                    </div>
                  </section>
                  <div className="bottom-nav">
                    <button className="secondary" onClick={() => go(1)}>
                      <ArrowLeft size={16} />
                      Back to claims & evidence
                    </button>
                    <button
                      className="primary"
                      onClick={() => {
                        setText('');
                        setQuestion('');
                        setSourceUrl('');
                        setAnalysis(null);
                        setMode('discussion');
                        setImage(null);
                        setImageName('');
                        go(0);
                      }}
                    >
                      New discussion
                      <ArrowRight size={16} />
                    </button>
                  </div>
                </>
              )}
            </>
          )
        )}
      </main>
      <Sheet
        open={evidenceIds.length > 0}
        onOpenChange={(open) => {
          if (!open) setEvidenceIds([]);
        }}
      >
        <SheetContent className="evidence-sheet" side="right">
          <SheetHeader>
            <p className="eyebrow">Shared evidence</p>
            <SheetTitle>Follow the source.</SheetTitle>
            <SheetDescription>
              The same evidence is available to both sides. These values are
              illustrative.
            </SheetDescription>
          </SheetHeader>
          <div className="sheet-evidence">
            {analysis?.evidence
              .filter((e) => evidenceIds.includes(e.id))
              .map((e) => (
                <EvidenceCard key={e.id} e={e} />
              ))}
          </div>
        </SheetContent>
      </Sheet>
      <footer>
        <span>Antagonist</span>
        <span>
          {mode === 'claim'
            ? 'Live claim analysis · full review workspace · case generation and synthesis pending'
            : 'Illustrative data · scripted analysis · not live fact checks'}
        </span>
      </footer>
    </div>
  );
}
