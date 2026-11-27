import type { Stage } from './workflow';
import type { LiveAnalysis } from '@/api/contracts';
import type { ReviewContext } from '@/features/review/model';
import type { ReactNode, Ref } from 'react';
export interface LiveWorkspaceProps {
  response: LiveAnalysis;
  context: ReviewContext;
  included: boolean;
  step: Stage;
  headingRef?: Ref<HTMLHeadingElement>;
  onInclude: (value: boolean) => void;
  onReplace: (response: LiveAnalysis) => void;
  onNavigate: (step: Stage) => void;
  onNew: () => void;
  onLockChange: (locked: boolean) => void;
  /** Step navigation, rendered under the page heading. */
  stepper?: ReactNode;
}
