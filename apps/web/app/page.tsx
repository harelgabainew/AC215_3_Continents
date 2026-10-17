'use client';

import Workspace from '@/features/workspace/Workspace';
import WorkspaceBoundary from '@/features/workspace/WorkspaceBoundary';

export default function Page() {
  return (
    <WorkspaceBoundary>
      <Workspace />
    </WorkspaceBoundary>
  );
}
