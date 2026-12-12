import { ArrowDownUp, Minus, X } from 'lucide-react';
import type { RelationshipAssessment } from '@/api/generated/analysis_response';
import { SameDirection } from './EREModelSummary';

/** Shared reading of a relationship's factual gate and historical model. */
export const gates = {
  passed: 'Factual checks passed',
  failed: 'Factual checks failed',
  unresolved: 'Factual checks unresolved',
  unsupported: 'Factual gate unsupported',
};

export type RelationshipTone = 'found' | 'not-found' | 'not-evaluated';

export function relationshipStatus(assessment?: RelationshipAssessment): {
  label: string;
  tone: RelationshipTone;
  summary?: string;
} {
  if (!assessment)
    return { label: 'Factual gate unavailable', tone: 'not-evaluated' };
  if (assessment.gate !== 'passed')
    return { label: gates[assessment.gate], tone: 'not-evaluated' };

  if (assessment.ere_status === 'completed') {
    const fitted = assessment.ere_model?.response.result;
    if (fitted) {
      const total = fitted.explanatory.length;
      const retained = fitted.explanatory.filter(
        (input) => input.relevant,
      ).length;
      if (total > 1)
        return {
          label: retained
            ? 'Claim inputs kept in model'
            : 'Claim inputs left out of model',
          tone: retained > 0 ? 'found' : 'not-found',
          summary: `${retained} of ${total} inputs retained.`,
        };
    }
    const retained =
      fitted?.explanatory[0]?.relevant ??
      assessment.ere_live?.response.result?.claim_predictor_retained ??
      assessment.ere_response?.result?.predictor_retained;
    if (typeof retained === 'boolean')
      return {
        label: retained
          ? 'Claim input kept in model'
          : 'Claim input left out of model',
        tone: retained ? 'found' : 'not-found',
      };
  }

  const availability = {
    completed: 'Model unavailable',
    unavailable: 'Model unavailable',
    blocked: 'Model not run',
    unsupported: 'Model not supported',
    error: 'Model could not complete',
  };
  return { label: availability[assessment.ere_status], tone: 'not-evaluated' };
}

/**
 * The model's reading in the words of Statistical context below: whether the
 * claim input helped explain the outcome and, for one input, which way.
 */
export function relationshipFinding(
  tone: RelationshipTone,
  assessment?: RelationshipAssessment,
) {
  if (tone === 'not-evaluated') return null;
  const inputs = assessment?.ere_model?.response.result?.explanatory ?? [];
  if (tone === 'not-found')
    return {
      said: 'Did not help explain',
      how:
        inputs.length > 1
          ? `none of ${inputs.length} inputs kept`
          : 'left out of the model',
      Icon: X,
    };
  if (inputs.length > 1)
    return {
      said: 'Helped explain',
      how: `${inputs.filter((input) => input.relevant).length} of ${inputs.length} inputs kept`,
    };
  const [input] = inputs;
  if (input?.direction)
    return {
      said: 'Helped explain',
      how:
        input.direction === 'negative'
          ? 'opposite direction'
          : 'same direction',
      Icon: input.direction === 'negative' ? ArrowDownUp : SameDirection,
    };
  if (input?.direction_reason === 'zero_effect')
    return {
      said: 'Helped explain',
      how: 'zero long-run estimate',
      Icon: Minus,
    };
  return { said: 'Helped explain' };
}
