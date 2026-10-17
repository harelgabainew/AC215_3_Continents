'use client';

import { MAX_CLAIM_LENGTH } from '@/api/client';
import { Checkbox } from '@/components/ui/checkbox';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { matchesReviewFilter } from '@/features/review/model';
import {
  ArrowLeft,
  ArrowRight,
  ChevronRight,
  FileText,
  GitBranch,
  Link2,
  Pencil,
} from 'lucide-react';

import LiveEvidenceMap from '@/features/evidence/LiveEvidenceMap';
import type { LiveWorkspaceState } from '@/state/use-live-workspace';
import LiveVerdict from './LiveVerdict';
export default function LiveClaimsScreen({
  state,
}: {
  state: LiveWorkspaceState;
}) {
  const {
    view,
    setView,
    filter,
    setFilter,
    editing,
    draft,
    setDraft,
    saving,
    error,
    setEvidenceOpen,
    originalOpen,
    setOriginalOpen,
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
    response,
    context,
    included,
    onInclude,
    onNavigate,
  } = state;
  const badge = <LiveVerdict result={result} />;
  return (
    <>
      <Tabs value={view} onValueChange={(value) => setView(String(value))}>
        <div className="review-toolbar">
          <TabsList className="view-tabs">
            <TabsTrigger value="ledger" disabled={editing}>
              <FileText /> Claim review
            </TabsTrigger>
            <TabsTrigger value="graph" disabled={editing}>
              <GitBranch /> Evidence map
            </TabsTrigger>
          </TabsList>
          <span className="small-label">
            1 claim · {included ? 1 : 0} included in perspectives
          </span>
        </div>
        <TabsContent value="ledger">
          <fieldset
            className="claim-filters"
            aria-label="Filter claims"
            disabled={editing}
          >
            {(['All', 'With evidence', 'Unresolved'] as const).map((label) => (
              <button
                key={label}
                type="button"
                aria-pressed={filter === label}
                onClick={() => setFilter(label)}
              >
                {label}
              </button>
            ))}
          </fieldset>
          <div className="combined-claims">
            {matchesReviewFilter(response, filter) ? (
              <article
                ref={claimRef}
                id="live-claim-C1"
                tabIndex={-1}
                aria-labelledby="live-review-title"
                className={`claim-review selected ${included ? '' : 'excluded'}`}
              >
                <div className="claim-review-meta">
                  <span className="small-label">
                    C1 / {claimType}
                    {included ? '' : ' · Excluded from perspectives'}
                  </span>
                  <div className="row">
                    <button
                      type="button"
                      className="text-button"
                      disabled={editing}
                      onClick={edit}
                      aria-label="Edit C1"
                    >
                      <Pencil size={13} /> Edit
                    </button>
                    <label className="include-control" htmlFor="live-include">
                      <Checkbox
                        id="live-include"
                        checked={included}
                        disabled={editing}
                        onCheckedChange={(checked) =>
                          onInclude(checked === true)
                        }
                        aria-label="Include C1 in perspectives"
                      />{' '}
                      Include
                    </label>
                  </div>
                </div>
                <h2 id="live-review-title">{response.submitted_text}</h2>
                {editing ? (
                  <div className="edit-area">
                    <label className="sr-only" htmlFor="live-edit-claim">
                      Edit C1
                    </label>
                    <textarea
                      ref={editRef}
                      id="live-edit-claim"
                      value={draft}
                      maxLength={MAX_CLAIM_LENGTH}
                      disabled={saving}
                      onChange={(event) => setDraft(event.target.value)}
                    />
                    <p className="small-label">
                      Save to verify the new wording and replace its verdict and
                      evidence. The previous result remains attached to the
                      previous wording until this succeeds.
                    </p>
                    {error && (
                      <p role="alert" className="notice">
                        {error} The edited claim has not been verified.
                      </p>
                    )}
                    <div className="row">
                      <button
                        type="button"
                        className="primary"
                        disabled={saving || !draft.trim()}
                        onClick={() => void saveEdit()}
                      >
                        {saving ? 'Verifying…' : 'Save claim'}
                      </button>
                      <button
                        type="button"
                        className="secondary"
                        onClick={cancelEdit}
                      >
                        {saving ? 'Cancel request' : 'Cancel'}
                      </button>
                    </div>
                  </div>
                ) : (
                  <>
                    <div className="claim-conclusion">
                      {badge}
                      <p>{result.explanation}</p>
                    </div>
                    {result.reasons
                      .filter((reason) => reason.message !== result.explanation)
                      .map((reason) => (
                        <p className="demo-note" key={reason.code}>
                          {reason.message}
                        </p>
                      ))}
                    {hasEvidence ? (
                      <div
                        className="inline-evidence"
                        aria-label="Evidence for C1"
                      >
                        <button
                          type="button"
                          className="evidence-summary"
                          onClick={() => setEvidenceOpen(true)}
                          aria-label={`Inspect ${summary.title}: calculation and provenance`}
                        >
                          <span className="evidence-summary-name">
                            <span className="small-label">
                              {summary.provider} · Live
                            </span>
                            <strong>{summary.title}</strong>
                          </span>
                          <span className="evidence-summary-values">
                            <span>{summary.values}</span>
                            <small>
                              {summary.change
                                ? `Change: ${summary.change}`
                                : 'No calculation returned'}
                            </small>
                          </span>
                          <ArrowRight size={16} aria-hidden="true" />
                        </button>
                      </div>
                    ) : (
                      <p className="section-note">
                        No observations were returned.{' '}
                        <button
                          type="button"
                          className="text-button"
                          onClick={() => setEvidenceOpen(true)}
                        >
                          Inspect interpretation and reasons{' '}
                          <ArrowRight size={14} />
                        </button>
                      </p>
                    )}
                  </>
                )}
                <details
                  className="claim-source"
                  open={originalOpen}
                  onToggle={(event) =>
                    setOriginalOpen(event.currentTarget.open)
                  }
                >
                  <summary>
                    Original comment <ChevronRight size={14} />
                  </summary>
                  <div className="source-segment">
                    <div className="row">
                      <strong>Your input</strong>
                      <span className="small-label">S1</span>
                    </div>
                    <p>{context.originalText}</p>
                  </div>
                  {context.originalText !== response.submitted_text && (
                    <p className="small-label">
                      C1 was revised from this original input.
                    </p>
                  )}
                  {source && (
                    <a
                      className="text-button"
                      href={source}
                      target="_blank"
                      rel="noreferrer"
                    >
                      <Link2 size={14} /> Original source ↗
                    </a>
                  )}
                  {context.sourceUrl && (
                    <p className="small-label">
                      Source reference supplied by you; its page has not been
                      fetched or verified.
                    </p>
                  )}
                </details>
              </article>
            ) : (
              <p className="section-note">No claims in this group.</p>
            )}
          </div>
        </TabsContent>
        <TabsContent value="graph">
          <LiveEvidenceMap
            response={response}
            context={context}
            included={included}
            onClaim={showClaim}
            onEvidence={() => setEvidenceOpen(true)}
          />
        </TabsContent>
      </Tabs>
      <div className="bottom-nav">
        <button
          type="button"
          className="secondary"
          disabled={editing}
          onClick={() => onNavigate(0)}
        >
          <ArrowLeft size={16} /> Edit input
        </button>
        <button
          type="button"
          className="primary"
          disabled={editing}
          onClick={() => onNavigate(2)}
        >
          Compare the cases <ArrowRight size={16} />
        </button>
      </div>
    </>
  );
}
