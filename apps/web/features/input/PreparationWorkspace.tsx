'use client';
import { useState } from 'react';
import type { WorkspaceState } from '@/state/use-workspace';
import { usePreparation } from '@/state/use-preparation';
import SingleClaimInput from './SingleClaimInput';
import InputScreen from './InputScreen';

export default function PreparationWorkspace({
  workspace,
}: {
  workspace: WorkspaceState;
}) {
  const state = usePreparation();
  const { session, busy, error } = state;
  const [answer, setAnswer] = useState('');
  const [view, setView] = useState<'input' | 'evidence'>('input');
  const p = session?.preparation;
  const working = session?.status === 'queued' || session?.status === 'running';
  const evidence = session?.evidence ?? [];
  const question = p?.questions?.[0];
  const partial = session?.status === 'partial_ready';
  const hasEvidence = evidence.length > 0;
  const showEvidence = view === 'evidence' && hasEvidence;
  const stepper = (
    <nav className="workflow" aria-label="Analysis workflow">
      <button
        className={`workflow-step ${!showEvidence ? 'current' : ''}`}
        onClick={() => setView('input')}
      >
        <span>1</span>
        <b>Input & clarification</b>
      </button>
      <button
        className={`workflow-step ${showEvidence ? 'current' : ''}`}
        disabled={!hasEvidence}
        onClick={() => setView('evidence')}
      >
        <span>2</span>
        <b>Claim & evidence</b>
      </button>
    </nav>
  );
  const notices = (
    <>
      {error && (
        <div className="notice error" role="alert">
          {error}{' '}
          <button className="text-button" onClick={state.reconnect}>
            Reconnect
          </button>
        </div>
      )}
      {session?.error && (
        <p role="alert">
          Processing stopped ({session.error.toLowerCase().replaceAll('_', ' ')}
          ). Any completed evidence remains available.
        </p>
      )}
    </>
  );
  const reset = () => {
    state.reset();
    setView('input');
    setAnswer('');
  };
  const content = (
    <div className="live-claim preparation-flow">
      {notices}
      {!session && !state.restoring ? (
        <SingleClaimInput
          preparation
          text={workspace.liveText}
          onChange={workspace.setLiveText}
          referenceDate={workspace.liveReferenceDate}
          onReferenceDate={workspace.setLiveReferenceDate}
          onSubmit={(text) =>
            void state.start(text, workspace.liveReferenceDate)
          }
        />
      ) : null}
      {state.restoring && <output>Restoring your claim…</output>}
      {state.restoring && error && (
        <button className="text-button" onClick={reset}>
          New argument
        </button>
      )}
      {session && (
        <>
          <section className="source-card is-main">
            <span className="eyebrow">Your original argument</span>
            <p>{session.request.source.text}</p>
          </section>
          {(session.request.context ?? []).map((c) => (
            <div className="source-card" key={c.id}>
              <span className="eyebrow">Your clarification</span>
              <p style={{ whiteSpace: 'pre-line' }}>{c.text}</p>
            </div>
          ))}
          {!!p?.predicates?.length && (
            <details className="context-options">
              <summary>
                {session.revision > 0
                  ? 'Updated interpretation'
                  : 'How we interpreted your argument'}
              </summary>
              {p.predicates.map((c) => (
                <p key={c.id}>
                  <b>{c.interpretation.description}</b>
                  <br />
                  {c.interpretation.metric ?? 'Measure unresolved'} ·{' '}
                  {c.interpretation.periods?.join(' to ') || 'Dates unresolved'}{' '}
                  · {c.status === 'ready' ? 'Ready to check' : 'Needs review'}
                </p>
              ))}
            </details>
          )}
          {working ? (
            <div className="processing" aria-live="polite">
              <p>
                {session.work === 'prepare'
                  ? 'Understanding your argument and identifying what can be checked…'
                  : 'Checking the available claims against published data…'}
              </p>
              <button
                className="text-button"
                disabled={busy}
                onClick={() => void state.cancel()}
              >
                Cancel
              </button>
            </div>
          ) : (
            <>
              {question &&
                ['needs_input', 'partial_ready', 'partial_evidence'].includes(
                  session.status,
                ) && (
                  <section
                    className="source-card"
                    aria-label="Clarify your claim"
                  >
                    <h2>One detail before we check</h2>
                    <blockquote>
                      {
                        p?.predicates?.find(
                          (c) => c.id === question.predicate_id,
                        )?.evidence.text
                      }
                    </blockquote>
                    <label className="field-label" htmlFor="claim-answer">
                      {question.text}
                    </label>
                    <textarea
                      id="claim-answer"
                      value={answer}
                      maxLength={2000}
                      onChange={(e) => setAnswer(e.target.value)}
                    />
                    <div className="row">
                      <button
                        className="primary"
                        disabled={busy || !answer.trim()}
                        onClick={() => {
                          void state.answer(question.id, answer);
                          setAnswer('');
                        }}
                      >
                        Continue with this answer
                      </button>
                      <button
                        className="text-button"
                        disabled={busy}
                        onClick={() =>
                          void state.answer(question.id, "I don't know", true)
                        }
                      >
                        I don’t know
                      </button>
                    </div>
                  </section>
                )}
              {p?.predicates
                ?.filter(
                  (c) => c.status === 'blocked' || c.status === 'skipped',
                )
                .map((c) => (
                  <div className="notice" key={c.id}>
                    <b>{c.interpretation.description}</b>
                    <p>
                      {c.status === 'skipped'
                        ? 'Quoted statement; not treated as your assertion.'
                        : c.issues?.map((i) => i.message).join(' ')}
                    </p>
                  </div>
                ))}
              {p?.issues?.map((i) => (
                <p className="notice" key={i.code}>
                  {i.message}
                </p>
              ))}
              {session.status === 'ready' && (
                <div className="source-card">
                  <h2>Ready to check</h2>
                  <p>
                    {p?.predicates?.length} factual checks are ready. Each will
                    keep its own result.
                  </p>
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() => void state.execute()}
                  >
                    Check the evidence
                  </button>
                </div>
              )}
              {partial && (
                <div className="source-card">
                  <p>
                    Some claims are ready. You can review their evidence while
                    the remaining parts stay unresolved.
                  </p>
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() => void state.execute(true)}
                  >
                    Review available evidence
                  </button>
                </div>
              )}
              {hasEvidence && (
                <button className="primary" onClick={() => setView('evidence')}>
                  View available evidence
                </button>
              )}
              {session.status === 'not_verifiable' && (
                <p>
                  No independently testable numerical assertion was identified.
                </p>
              )}
              {session.status === 'failed' && (
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => void state.retry()}
                >
                  Retry preparation
                </button>
              )}
              <button className="text-button" disabled={busy} onClick={reset}>
                New argument
              </button>
            </>
          )}
        </>
      )}
    </div>
  );
  if (!showEvidence)
    return (
      <InputScreen
        workspace={workspace}
        stepper={stepper}
        claimContent={<fieldset disabled={busy}>{content}</fieldset>}
      />
    );
  const decided = evidence.filter((e) =>
    ['SUPPORTED', 'REFUTED'].includes(e.result.verdict ?? ''),
  ).length;
  return (
    <div className="preparation-evidence">
      <div className="page-heading">
        <h1>Claim & evidence</h1>
        <button className="text-button" onClick={() => setView('input')}>
          Back to clarification
        </button>
      </div>
      {stepper}
      {notices}
      <section className="panel evidence-coverage">
        <h2>At a glance</h2>
        <p>
          {decided} checks have enough evidence for a verdict.{' '}
          {(p?.predicates?.length ?? 0) - decided} remain unresolved or lack
          evidence.
        </p>
        <p>
          Each result concerns its own statement. These checks do not establish
          the reasoning or a causal relationship between statements.
        </p>
      </section>
      {p?.predicates?.map((c) => {
        const receipt = evidence.find((e) => e.predicate_id === c.id);
        const r = receipt?.result;
        return (
          <section className="panel" key={c.id}>
            <h2>{c.interpretation.description}</h2>
            <blockquote>{c.evidence.text}</blockquote>
            <p>
              <strong>
                {r
                  ? (r.verdict ?? 'NOT ASSESSED').replaceAll('_', ' ')
                  : c.status === 'ready'
                    ? 'Not yet checked'
                    : 'Needs review'}
              </strong>
              {receipt?.reused ? ' · Earlier evidence retained' : ''}
            </p>
            <p>{r?.explanation ?? c.issues?.map((i) => i.message).join(' ')}</p>
            {r && (
              <details className="context-options">
                <summary>View evidence</summary>
                <h3>What was checked</h3>
                <p>
                  {c.interpretation.metric} ·{' '}
                  {c.interpretation.periods?.join(' to ')} ·{' '}
                  {c.interpretation.transform === 'yoy'
                    ? 'Year-over-year rate'
                    : 'Published levels'}
                </p>
                {r.calculation && (
                  <>
                    <h3>Calculation</h3>
                    <p>{r.calculation.expression}</p>
                    <p>
                      {r.calculation.result} {r.calculation.unit}
                    </p>
                  </>
                )}
                <h3>Published observations</h3>
                <div style={{ overflowX: 'auto' }}>
                  <table>
                    <thead>
                      <tr>
                        <th>Series</th>
                        <th>Date</th>
                        <th>Value</th>
                        <th>Units</th>
                      </tr>
                    </thead>
                    <tbody>
                      {r.observations?.map((o) => (
                        <tr key={o.observation_id}>
                          <td>{o.series_id}</td>
                          <td>{o.date}</td>
                          <td>{o.value ?? 'Missing'}</td>
                          <td>{o.units}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <h3>Sources & retrieval</h3>
                {[...new Set(r.observations?.map((o) => o.series_id))].map(
                  (sid) => (
                    <p key={sid}>
                      <a
                        href={`https://fred.stlouisfed.org/series/${encodeURIComponent(sid)}`}
                        target="_blank"
                        rel="noreferrer"
                      >
                        FRED: {sid}
                      </a>
                    </p>
                  ),
                )}
                <p>
                  Retrieved{' '}
                  {r.observations?.[0]?.acquired_at ??
                    'No observations returned'}
                  . Vintage{' '}
                  {r.observations?.[0]?.realtime_start ?? 'unavailable'}.
                </p>
              </details>
            )}
          </section>
        );
      })}
      {!!session?.relationships?.length && (
        <section className="panel">
          <h2>Relationship assessment</h2>
          {session.relationships.map((a) => (
            <div key={a.link_id}>
              <p>
                <b>{a.required_statement_ids.join(' → ')}</b>
              </p>
              <p>{a.reason}</p>
              <p>
                Statistical context:{' '}
                {a.ere_message ?? 'Not assessed in this preparation flow.'}
              </p>
            </div>
          ))}
        </section>
      )}
      <p className="small-label">
        This product uses the FRED API but is not endorsed or certified by the
        Federal Reserve Bank of St. Louis.
      </p>
    </div>
  );
}
