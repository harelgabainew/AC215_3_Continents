import type { LiveAnalysis } from '../api/contracts.ts';
import { LIVE_EXAMPLE } from '../api/client.ts';
import type { Analysis } from '../demo/analysis.ts';
import type { ReviewContext } from '../features/review/model.ts';

export type InputMode = 'claim' | 'discussion' | 'image' | 'discussion_live';
export const isDemoMode = (mode: InputMode) =>
  mode === 'discussion' || mode === 'image';
export type Stage = 0 | 1 | 2;

export interface Workflow {
  mode: InputMode;
  step: Stage;
  analysis: Analysis | null;
  liveAnalysis: LiveAnalysis | null;
  liveText: string;
  liveContext: ReviewContext;
  liveIncluded: boolean;
}

export const initialWorkflow: Workflow = {
  mode: 'claim',
  step: 0,
  analysis: null,
  liveAnalysis: null,
  liveText: LIVE_EXAMPLE,
  liveContext: { question: '', sourceUrl: '', originalText: '' },
  liveIncluded: true,
};

export type WorkflowAction =
  | { type: 'mode'; mode: InputMode }
  | { type: 'navigate'; step: Stage }
  | { type: 'live-text'; text: string }
  | { type: 'live-clear' }
  | { type: 'live-pending' }
  | { type: 'live-result'; response: LiveAnalysis; replace?: boolean }
  | { type: 'context'; context: Partial<ReviewContext> }
  | { type: 'include'; included: boolean }
  | { type: 'demo-result'; analysis: Analysis; mode: 'discussion' | 'image' }
  | { type: 'demo-edit'; analysis: Analysis }
  | { type: 'reset'; mode: InputMode };

/** Coupled transitions are atomic; local view toggles stay in their own hooks. */
export function workflowReducer(
  state: Workflow,
  action: WorkflowAction,
): Workflow {
  switch (action.type) {
    case 'mode':
      return {
        ...state,
        mode: action.mode,
        step: 0,
        analysis: null,
        liveAnalysis: null,
      };
    case 'navigate':
      if (
        action.step !== 0 &&
        !(state.mode === 'claim' ? state.liveAnalysis : state.analysis)
      )
        return state;
      return { ...state, step: action.step };
    case 'live-text':
      return { ...state, liveText: action.text, liveAnalysis: null, step: 0 };
    case 'live-clear':
      return { ...state, liveAnalysis: null, step: 0 };
    case 'live-pending':
      // A submitted claim moves to Claims & evidence while its result is pending.
      if (state.mode !== 'claim') return state;
      return { ...state, analysis: null, liveAnalysis: null, step: 1 };
    case 'live-result':
      if (state.mode !== 'claim') return state;
      return {
        ...state,
        analysis: null,
        liveAnalysis: action.response,
        liveText: action.response.submitted_text,
        step: action.replace ? state.step : 1,
        liveIncluded: action.replace ? state.liveIncluded : true,
        liveContext: action.replace
          ? state.liveContext
          : {
              ...state.liveContext,
              originalText: action.response.submitted_text,
            },
      };
    case 'context':
      return {
        ...state,
        liveContext: { ...state.liveContext, ...action.context },
      };
    case 'include':
      return { ...state, liveIncluded: action.included };
    case 'demo-result':
      return {
        ...state,
        mode: action.mode,
        step: 1,
        analysis: action.analysis,
        liveAnalysis: null,
      };
    case 'demo-edit':
      return !isDemoMode(state.mode)
        ? state
        : { ...state, analysis: action.analysis };
    case 'reset':
      return { ...initialWorkflow, mode: action.mode, liveText: '' };
  }
}
