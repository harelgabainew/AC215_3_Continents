import type { LiveAnalysis } from '@/api/contracts';
import type { ReviewContext } from '@/features/review/model';
import type { Ref } from 'react';
export interface LiveWorkspaceProps {
  response: LiveAnalysis;
  context: ReviewContext;
  included: boolean;
  step: number;
  headingRef?: Ref<HTMLHeadingElement>;
  onInclude: (value: boolean) => void;
  onReplace: (response: LiveAnalysis) => void;
  onNavigate: (step: number) => void;
  onNew: () => void;
  onLockChange: (locked: boolean) => void;
}
