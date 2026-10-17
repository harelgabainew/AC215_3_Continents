'use client';

import type { WorkspaceState } from '@/state/use-workspace';
import DemoClaimsScreen from './DemoClaimsScreen';
import DemoPerspectivesScreen from './DemoPerspectivesScreen';
export default function DemoWorkspace({
  workspace,
}: {
  workspace: WorkspaceState;
}) {
  const { step, analysis, headingRef } = workspace;
  if (!analysis) return null;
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
            {step === 1 ? 'What does the evidence say?' : analysis.question}
          </h1>
          {step === 1 && <p className="question-line">{analysis.question}</p>}
        </div>
      </div>
      {step === 1 && <DemoClaimsScreen workspace={workspace} />}
      {step === 2 && <DemoPerspectivesScreen workspace={workspace} />}
    </>
  );
}
