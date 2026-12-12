import type { ReactNode } from 'react';
import {
  ChartNoAxesCombined,
  Check,
  ChevronRight,
  CircleHelp,
  X,
} from 'lucide-react';
import type { PreparationSession } from '@/api/preparation-client';
import type { ClaimResult } from '@/api/contracts';
import LiveClaimReview from '@/features/evidence/LiveClaimReview';
import { useState } from 'react';
import EvidenceCoverage from '@/features/evidence/EvidenceCoverage';
import {
  preparationView,
  type EvidenceView,
} from '@/features/evidence/preparation-view';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from '@/components/ui/sheet';
import ERERelationshipEvidence from '@/features/workspace/ERERelationshipEvidence';
import {
  relationshipFinding,
  relationshipStatus,
} from '@/features/workspace/relationship-reading';

type Tone = 'positive' | 'negative' | 'warning' | 'open';

const VERDICT_MARKS = {
  SUPPORTED: { icon: Check, tone: 'positive' },
  REFUTED: { icon: X, tone: 'negative' },
} as const;

function verdictMark(verdict: ClaimResult['verdict']) {
  return verdict === 'SUPPORTED' || verdict === 'REFUTED'
    ? VERDICT_MARKS[verdict]
    : { icon: CircleHelp, tone: 'warning' as const };
}

/** One layer of the argument: a label, a coloured mark and a short reading. */
function Layer({
  label,
  tone,
  mark,
  title,
  children,
}: {
  label: string;
  tone: Tone;
  mark: ReactNode;
  title: string;
  children?: ReactNode;
}) {
  return (
    <li className="assessment-layer" data-tone={tone}>
      <span className="assessment-layer-label">{label}</span>
      <span className="assessment-layer-title">
        <span className="assessment-layer-mark" aria-hidden="true">
          {mark}
        </span>
        {title}
      </span>
      {children}
    </li>
  );
}

type Link = NonNullable<EvidenceView['argument']>['links'][number];

function citationLabel(id: string) {
  return id === 'source'
    ? 'Original argument'
    : id === 'analysis'
      ? 'Claim breakdown'
      : id.startsWith('fact:')
        ? `Factual check ${id.slice(5)}`
        : id.startsWith('relationship:')
          ? 'Relationship assessment'
          : `Recovery check ${id.slice(9)}`;
}

/** Short chip text; the full label stays the accessible name. */
function chipText(id: string, links: Link[]) {
  if (id.startsWith('fact:')) return `Check ${id.slice(5)}`;
  if (id.startsWith('relationship:')) {
    const link = links.find((l) => `relationship:${l.id}` === id);
    if (link)
      return `${link.premise_ids.join(' + ')} → ${link.conclusion_id} relationship`;
  }
  return citationLabel(id);
}

/** The evidence a sentence cites, opened in the evidence sheet. */
function Citations({
  ids,
  facts,
  links,
  onOpen,
}: {
  ids: string[];
  facts: ClaimResult[];
  links: Link[];
  onOpen: (id: string) => void;
}) {
  return (
    <ul className="assessment-chips" aria-label="Assessment citations">
      {ids.map((id) => {
        const fact = id.startsWith('fact:')
          ? facts.find((f) => f.claim.claim_id === id.slice(5))
          : undefined;
        const mark = fact && verdictMark(fact.verdict);
        const Icon = mark?.icon;
        const text = chipText(id, links);
        const name = citationLabel(id);
        return (
          <li key={id}>
            <button
              type="button"
              className="assessment-chip"
              data-tone={mark?.tone}
              aria-haspopup="dialog"
              aria-label={text === name ? undefined : name}
              onClick={() => onOpen(id)}
            >
              {Icon && (
                <i aria-hidden="true">
                  <Icon size={11} strokeWidth={3.2} />
                </i>
              )}
              {text}
            </button>
          </li>
        );
      })}
    </ul>
  );
}

export default function ClaimAssessmentView({
  session,
  response,
  loading,
  waitingForChecks,
  busy,
  onCancel,
  onRetry,
  onGenerate,
  error,
}: {
  session: PreparationSession;
  response: EvidenceView;
  loading: boolean;
  waitingForChecks: boolean;
  busy: boolean;
  onCancel?: () => void;
  onRetry: () => void;
  onGenerate?: () => void;
  error: string;
}) {
  const [citation, setCitation] = useState<string | null>(null);
  const assessment = session.assessment;
  const facts = response.claim_results;
  const completed = assessment?.status === 'completed';
  const links = response.argument?.links ?? [];
  const relationships = response.relationships ?? [];

  // The facts: green when every check held, red when any failed.
  const supported = facts.filter((f) => f.verdict === 'SUPPORTED').length;
  const refuted = facts.filter((f) => f.verdict === 'REFUTED').length;
  const factsTone: Tone = refuted
    ? 'negative'
    : supported === facts.length
      ? 'positive'
      : 'warning';
  const FactsIcon = refuted
    ? X
    : supported === facts.length
      ? Check
      : CircleHelp;
  const factsTitle = refuted
    ? `${refuted} of ${facts.length} refuted`
    : `${supported} of ${facts.length} supported`;

  // Historical data: the same reading as the relationship node above.
  const readings = relationships.map((relationship) => ({
    status: relationshipStatus(relationship),
    finding: relationshipFinding(
      relationshipStatus(relationship).tone,
      relationship,
    ),
  }));
  const found = readings.filter((r) => r.status.tone === 'found').length;
  const dropped = readings.filter((r) => r.status.tone === 'not-found').length;
  const history = !readings.length
    ? null
    : readings.length === 1
      ? {
          tone: (found ? 'positive' : dropped ? 'negative' : 'open') as Tone,
          title: readings[0].finding?.said ?? readings[0].status.label,
          note: readings[0].finding
            ? [readings[0].finding.how, 'association, not causation']
                .filter(Boolean)
                .join(' · ')
            : 'No completed model fit for this link.',
          icon: readings[0].finding?.Icon ?? ChartNoAxesCombined,
        }
      : {
          tone: (found ? 'positive' : dropped ? 'negative' : 'open') as Tone,
          title: `Helped explain ${found} of ${readings.length} links`,
          note: 'association, not causation',
          icon: ChartNoAxesCombined,
        };
  const HistoryIcon = history?.icon ?? ChartNoAxesCombined;

  // Citations shown with each sentence; the headline's own extras follow.
  const cited = new Set(
    assessment?.sentences?.flatMap((sentence) => sentence.citation_ids) ?? [],
  );
  const headlineOnly = (assessment?.headline?.citation_ids ?? []).filter(
    (id) => !cited.has(id),
  );
  const label = citationLabel;
  const selectedFact = citation?.startsWith('fact:')
    ? facts.find((f) => f.claim.claim_id === citation.slice(5))
    : session.evidence?.find((e) => `recovery:${e.predicate_id}` === citation)
        ?.result;
  const selectedRelationship = session.analysis?.relationships?.find(
    (r) => `relationship:${r.link_id}` === citation,
  );
  return (
    <section className="claim-assessment" aria-label="Claim assessment">
      <div className="source-card finding-card assessment-card">
        <div className="assessment-head">
          <h2 className="assessment-kicker">Assessment</h2>
          {completed && (
            <span className="assessment-made">
              AI-written from the checks above
            </span>
          )}
        </div>
        <div aria-live="polite">
          {completed ? (
            <h3 className="assessment-headline">
              {assessment.headline?.text ??
                'What the checked evidence establishes'}
            </h3>
          ) : error ? (
            <p className="finding-copy" role="alert">
              {error}
            </p>
          ) : loading ? (
            <div className="assessment-progress">
              <p className="finding-copy">
                Preparing an assessment from the checks above…
              </p>
              <div className="assessment-progress-bar">
                <progress aria-label="Assessment progress" />
              </div>
            </div>
          ) : (
            <p className="finding-copy">
              {waitingForChecks
                ? 'The assessment follows the review of the unresolved checks.'
                : assessment?.error_code === 'ASSESSMENT_CANCELLED'
                  ? 'Assessment cancelled.'
                  : onGenerate
                    ? 'No assessment has been generated for these saved results.'
                    : 'The generated assessment is unavailable.'}
            </p>
          )}
          {completed && headlineOnly.length > 0 && (
            <Citations
              ids={headlineOnly}
              facts={facts}
              links={links}
              onOpen={setCitation}
            />
          )}
          {facts.length > 0 && (
            <ol className="assessment-layers" aria-label="Argument at a glance">
              <Layer
                label="The facts"
                tone={factsTone}
                mark={<FactsIcon size={16} strokeWidth={3} />}
                title={factsTitle}
              >
                <span className="assessment-chips">
                  {facts.map((fact) => {
                    const { icon: Icon, tone } = verdictMark(fact.verdict);
                    return (
                      <span
                        key={fact.claim.claim_id}
                        className="assessment-chip"
                        data-tone={tone}
                      >
                        <i aria-hidden="true">
                          <Icon size={11} strokeWidth={3.2} />
                        </i>
                        {fact.claim.claim_id}
                      </span>
                    );
                  })}
                </span>
              </Layer>
              {history && (
                <Layer
                  label="Historical data"
                  tone={history.tone}
                  mark={<HistoryIcon size={16} />}
                  title={history.title}
                >
                  <span className="assessment-layer-note">{history.note}</span>
                </Layer>
              )}
            </ol>
          )}
          {completed && (
            <ol className="assessment-reading">
              {assessment.sentences?.map((sentence, index) => (
                <li key={index}>
                  <span className="assessment-number" aria-hidden="true">
                    {index + 1}
                  </span>
                  <p className="finding-copy">{sentence.text}</p>
                  <Citations
                    ids={sentence.citation_ids}
                    facts={facts}
                    links={links}
                    onOpen={setCitation}
                  />
                </li>
              ))}
            </ol>
          )}
        </div>
        {error ? (
          <button
            type="button"
            className="text-button"
            disabled={busy}
            onClick={onRetry}
          >
            {onCancel ? 'Reconnect to assessment' : 'Retry assessment'}
          </button>
        ) : onGenerate ? (
          <button
            type="button"
            className="text-button"
            disabled={busy}
            onClick={onGenerate}
          >
            Generate assessment
          </button>
        ) : (
          loading &&
          onCancel && (
            <button
              type="button"
              className="text-button"
              disabled={busy}
              onClick={onCancel}
            >
              Cancel assessment
            </button>
          )
        )}
        <details className="finding-details">
          <summary>
            View the evidence and its limits
            <ChevronRight size={14} aria-hidden="true" />
          </summary>
          <EvidenceCoverage response={response} />
          <p className="small-label">
            The assessment summarizes the recorded factual results and their
            limits.
          </p>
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
              response={
                citation?.startsWith('recovery:')
                  ? preparationView(session).response
                  : response
              }
              selectedResult={selectedFact as ClaimResult}
            />
          )}
          {selectedRelationship && (
            <>
              <p>{selectedRelationship.reason}</p>
              <ERERelationshipEvidence
                assessment={selectedRelationship}
                claimResults={facts}
              />
            </>
          )}
        </SheetContent>
      </Sheet>
    </section>
  );
}
