'use client';

import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import LiveClaimReview from '@/features/evidence/LiveClaimReview';

import ArgumentWorkspace from './ArgumentWorkspace';
import LiveClaimsScreen from '@/features/claims/LiveClaimsScreen';
import LivePerspectivesScreen from '@/features/perspectives/LivePerspectivesScreen';
import type { LiveWorkspaceProps } from '@/state/live-types';
import { useLiveWorkspace } from '@/state/use-live-workspace';
export { default as LiveEvidenceMap } from '@/features/evidence/LiveEvidenceMap';
export default function LiveWorkspace(props: LiveWorkspaceProps) {
  if (props.response.argument)
    return <ArgumentWorkspace key={props.response.analysis_id} {...props} />;
  return <LegacyResultWorkspace {...props} />;
}

function LegacyResultWorkspace(props: LiveWorkspaceProps) {
  const state = useLiveWorkspace(props);
  const { evidenceOpen, setEvidenceOpen, response, context, step, headingRef } =
    state;
  return (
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
              : context.question || 'Compare the cases'}
          </h1>
          {step === 1 && context.question && (
            <p className="question-line">{context.question}</p>
          )}
        </div>
      </div>

      {step === 1 ? (
        <LiveClaimsScreen state={state} />
      ) : (
        <LivePerspectivesScreen state={state} />
      )}
      <Sheet open={evidenceOpen} onOpenChange={setEvidenceOpen}>
        <SheetContent
          className="evidence-sheet live-evidence-sheet"
          side="right"
        >
          <SheetHeader>
            <p className="eyebrow">Evidence &amp; calculation</p>
            <SheetTitle>Follow the source.</SheetTitle>
            <SheetDescription>
              Source observations, the backend calculation and provenance for
              this claim.
            </SheetDescription>
          </SheetHeader>
          <div className="sheet-evidence">
            <LiveClaimReview response={response} />
          </div>
        </SheetContent>
      </Sheet>
    </>
  );
}
