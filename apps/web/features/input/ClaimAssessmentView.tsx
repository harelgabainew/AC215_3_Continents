import type { PreparationSession } from '@/api/preparation-client';
import type { ClaimResult } from '@/api/contracts';
import LiveClaimReview from '@/features/evidence/LiveClaimReview';
import { useState, type ReactNode, type RefObject } from 'react';
import { ArrowLeft } from 'lucide-react';
import EvidenceCoverage from '@/features/evidence/EvidenceCoverage';
import { preparationView } from '@/features/evidence/preparation-view';
import type { LiveAnalysis } from '@/api/contracts';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from '@/components/ui/sheet';
import ERERelationshipEvidence from '@/features/workspace/ERERelationshipEvidence';

export default function ClaimAssessmentView({
  session,
  stepper,
  onBack,
  onCancel,
  error,
  headingRef,
}: {
  session: PreparationSession;
  stepper: ReactNode;
  onBack: () => void;
  onCancel: () => void;
  error: string;
  headingRef: RefObject<HTMLHeadingElement | null>;
}) {
  const [citation, setCitation] = useState<string | null>(null);
  const assessment = session.assessment;
  const facts = session.analysis?.claim_results ?? [];
  const prepared = preparationView(session).response;
  const response = session.analysis
    ? (session.analysis as LiveAnalysis)
    : prepared;
  const working =
    session.work === 'assess' && ['queued', 'running'].includes(session.status);
  const label = (id: string) =>
    id === 'source'
      ? 'Original argument'
      : id === 'analysis'
        ? 'Claim breakdown'
        : id.startsWith('fact:')
          ? `Factual check ${id.slice(5)}`
          : id.startsWith('relationship:')
            ? 'Relationship assessment'
            : `Recovery check ${id.slice(9)}`;
  const selectedFact = citation?.startsWith('fact:')
    ? facts.find((f) => f.claim.claim_id === citation.slice(5))
    : session.evidence?.find((e) => `recovery:${e.predicate_id}` === citation)
        ?.result;
  const selectedRelationship = session.analysis?.relationships?.find(
    (r) => `relationship:${r.link_id}` === citation,
  );
  return (
    <div className="argument-workspace claim-assessment">
      <div className="page-heading">
        <div>
          <h1 ref={headingRef} tabIndex={-1}>
            Assessment
          </h1>
        </div>
      </div>
      {stepper}
      <section
        className="source-card finding-card finding-lead"
        aria-label="Claim assessment"
      >
        <p className="finding-eyebrow">What the evidence says</p>
        {working ? (
          <>
            <h2 className="finding-title">Preparing your assessment</h2>
            <output>
              Preparing a short assessment from your existing evidence…
            </output>
            <button className="text-button" onClick={onCancel}>
              Cancel assessment
            </button>
          </>
        ) : assessment?.status === 'completed' ? (
          <>
            <h2 className="finding-title">
              {assessment.headline?.text ??
                'What the checked evidence establishes'}
            </h2>
            {assessment.sentences?.map((sentence, index) => (
              <p className="finding-copy" key={index}>
                {sentence.text}
              </p>
            ))}
          </>
        ) : (
          <>
            <h2 className="finding-title">Your evidence is still available.</h2>
            <p className="finding-copy">
              The generated assessment is unavailable. You can still review the
              completed checks and their limits.
            </p>
          </>
        )}
        <div className="finding-metrics" aria-label="Factual check coverage">
          <span>
            <strong>
              {facts.filter((f) => f.verdict === 'SUPPORTED').length}
            </strong>{' '}
            supported checks
          </span>
          <span>
            <strong>
              {facts.filter((f) => f.verdict === 'REFUTED').length}
            </strong>{' '}
            refuted checks
          </span>
          {!!response.relationships?.length && (
            <span>
              <strong>
                {
                  response.relationships.filter(
                    (r) => r.assessment_status === 'not_assessed',
                  ).length
                }
              </strong>{' '}
              relationships not assessed
            </span>
          )}
        </div>
        <details className="finding-details">
          <summary>View the evidence and its limits</summary>
          <EvidenceCoverage response={response} />
          <p className="small-label">
            Generated interpretation; the recorded factual results remain
            authoritative.
          </p>
          <div className="citation-row">
            {[
              ...new Set([
                ...(assessment?.headline?.citation_ids ?? []),
                ...(assessment?.sentences?.flatMap((s) => s.citation_ids) ??
                  []),
              ]),
            ].map((id) => (
              <button
                key={id}
                className="id-link"
                onClick={() => setCitation(id)}
              >
                {label(id)}
              </button>
            ))}
          </div>
          <details className="live-disclosure finding-provenance">
            <summary>Assessment provenance</summary>
            <p>
              {assessment?.model ?? 'Not generated'} ·{' '}
              {assessment?.prompt_version ?? 'No prompt recorded'}
            </p>
            <p>
              Evidence identity:{' '}
              {assessment?.evidence_fingerprint ?? 'Not available'}
            </p>
            {assessment?.error_code && (
              <p>Service outcome: {assessment.error_code}</p>
            )}
          </details>
        </details>
        {error && <p role="alert">{error}</p>}
      </section>
      <details className="source-card finding-original">
        <summary>Your original argument</summary>
        <blockquote>{session.request.source.text}</blockquote>
      </details>
      <details className="source-card assessment-evidence finding-original">
        <summary>Inspect the numerical evidence</summary>
        {facts.map((f) => (
          <LiveClaimReview
            key={f.claim.claim_id}
            response={response}
            selectedResult={f as ClaimResult}
          />
        ))}
        {!!session.evidence?.length && <h3>Additional recovery records</h3>}
        {session.evidence?.map((e) => (
          <LiveClaimReview
            key={e.predicate_id}
            response={prepared}
            selectedResult={e.result as ClaimResult}
          />
        ))}
      </details>
      <div className="bottom-nav">
        <button className="secondary" onClick={onBack}>
          <ArrowLeft size={15} /> Back to Claims &amp; evidence
        </button>
      </div>
      <Sheet
        open={citation !== null}
        onOpenChange={(open) => {
          if (!open) setCitation(null);
        }}
      >
        <SheetContent className="evidence-sheet live-evidence-sheet">
          <SheetHeader>
            <SheetTitle>{citation ? label(citation) : 'Evidence'}</SheetTitle>
            <SheetDescription>
              The evidence cited by this assessment.
            </SheetDescription>
          </SheetHeader>
          {citation === 'source' && (
            <blockquote>{session.request.source.text}</blockquote>
          )}
          {citation === 'analysis' && (
            <>
              {response.argument?.statements.map((s) => (
                <p key={s.id}>{s.text}</p>
              ))}
              <p>
                These are extracted statements. Their factual results are shown
                separately.
              </p>
            </>
          )}
          {selectedFact && (
            <LiveClaimReview
              response={citation?.startsWith('recovery:') ? prepared : response}
              selectedResult={selectedFact as ClaimResult}
            />
          )}
          {selectedRelationship && (
            <>
              <p>{selectedRelationship.reason}</p>
              <ERERelationshipEvidence assessment={selectedRelationship} />
            </>
          )}
        </SheetContent>
      </Sheet>
    </div>
  );
}
