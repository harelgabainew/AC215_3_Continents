'use client';

import { Component, type ReactNode } from 'react';

/** Render failures get a recovery screen; request failures stay in their forms. */
export default class WorkspaceBoundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <main className="workspace">
        <div className="page-heading" role="alert">
          <h1>The workspace could not be displayed.</h1>
          <p>
            Reload to start again. Unsaved input and results will be cleared.
          </p>
          <button className="primary" onClick={() => window.location.reload()}>
            Reload workspace
          </button>
        </div>
      </main>
    );
  }
}
