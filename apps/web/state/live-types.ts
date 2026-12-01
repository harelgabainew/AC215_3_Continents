import type { LiveAnalysis } from '@/api/contracts';
import type { ReviewContext } from '@/features/review/model';
import type { ReactNode, Ref } from 'react';
export interface LiveWorkspaceProps {
  response: LiveAnalysis;
  context: ReviewContext;
  headingRef?: Ref<HTMLHeadingElement>;
  onReplace: (response: LiveAnalysis) => void;
  onNavigate: (step: 0 | 1) => void;
  onNew: () => void;
  onLockChange: (locked: boolean) => void;
  /** Step navigation, rendered under the page heading. */
  stepper?: ReactNode;
}
