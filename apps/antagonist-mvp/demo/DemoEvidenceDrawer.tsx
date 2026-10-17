'use client';
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';

import type { WorkspaceState } from '@/state/use-workspace';
import { EvidenceCard } from './components';
export default function DemoEvidenceDrawer({
  workspace,
}: {
  workspace: WorkspaceState;
}) {
  const { analysis, evidenceIds, setEvidenceIds } = workspace;

  return (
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
  );
}
