'use client';

import AuthGate from '@/features/auth/AuthGate';
import Workspace from '@/features/workspace/Workspace';
import WorkspaceBoundary from '@/features/workspace/WorkspaceBoundary';

export default function AnalysisPage() {
  return (
    <WorkspaceBoundary>
      <AuthGate>
        <Workspace />
      </AuthGate>
    </WorkspaceBoundary>
  );
}
