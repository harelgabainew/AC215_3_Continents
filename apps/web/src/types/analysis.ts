/**
 * Frontend mirror of the shared MS2 contract (SRS §6.2, contract v0.1.0).
 *
 * DRAFT for MS2-004: Harel + Martin must agree on this shape, and the Python models in
 * packages/contracts/src/antagonist_contracts must match it exactly. Fields marked
 * "Proposed" are not in the SRS object list yet and need that review before the API
 * relies on them. Any change here goes in the same PR as the matching contract change.
 */

export const SCHEMA_VERSION = '0.1.0';

export type InputType = 'single_claim' | 'discussion';

export interface AnalyzeRequest {
  text: string;
  /** MS2 sends only "single_claim"; "discussion" is rejected by the API until REQ-IN-005. */
  input_type: InputType;
  reference_date?: string | null;
}

export type ExecutionMode = 'disabled' | 'fixture' | 'snapshot' | 'live';

export type Eligibility = 'in_scope' | 'ambiguous' | 'out_of_scope' | 'not_verifiable';

export type Verdict = 'SUPPORTED' | 'REFUTED' | 'INSUFFICIENT_EVIDENCE';

/** Suggested reason codes (SRS §6.5); the final enum still needs approval. */
export type ReasonCode =
  | 'UNRESOLVED_METRIC'
  | 'UNRESOLVED_PERIOD'
  | 'UNRESOLVED_AGGREGATION'
  | 'MISSING_OBSERVATIONS'
  | 'INCOMPLETE_PERIOD'
  | 'UNIT_MISMATCH'
  | 'UNSUPPORTED_TRANSFORM'
  | 'ZERO_BASELINE'
  | 'NEGATIVE_BASELINE_UNSUPPORTED'
  | 'CAUSAL_METHOD_REQUIRED'
  | 'OUTSIDE_CATALOG';

export interface Reason {
  /** Known codes are typed; unknown codes are still displayed rather than dropped. */
  code: ReasonCode | (string & {});
  message: string;
}

export interface ClaimSpec {
  claim_id: string;
  claim_text: string;
  metric: string | null;
  series_id: string | null;
  geography: string | null;
  /** ISO date of the first compared period (e.g. "2023-12-01"). */
  period_a: string | null;
  period_b: string | null;
  /** Comparison policy, e.g. "December-to-December point comparison". Decided by the API (D02), never the UI. */
  aggregation: string | null;
  operator: string | null;
  /** Decimal as a string, to keep exact precision. */
  claimed_quantity: string | null;
  unit: string | null;
  unresolved_fields: string[];
  parser_version: string;
}

export interface Observation {
  observation_id: string;
  series_id: string;
  date: string;
  /** Decimal as a string; null means missing (never zero). */
  value: string | null;
  units: string;
  snapshot_id: string;
  source: string;
  provider: string;
  /** Timezone-aware ISO timestamp. */
  acquired_at: string;
  vintage_date?: string | null;
}

export interface Calculation {
  operation: string;
  expression: string;
  /** Decimal as a string. */
  result: string;
  unit: string;
  evidence_ids: string[];
  interpretation: string;
}

export interface SeriesCandidate {
  series_id: string;
  title: string;
  units: string;
  frequency: string;
  seasonal_adjustment: string;
  provider: string;
  snapshot_id: string;
  chunk_id: string;
  /** Ranking score from retrieval. Not a probability that the claim is true. */
  score: number;
  score_type: string;
  embedding_revision: string;
  /** Proposed: link to the provider's series page. */
  source_url?: string | null;
}

/** Proposed: which grounding implementation produced the ClaimSpec (REQ-GRD-003). */
export interface GroundingInfo {
  implementation: 'rule_baseline' | 'trained_model' | 'fixture';
  version: string;
}

export interface ClaimResult {
  claim: ClaimSpec;
  eligibility: Eligibility;
  verdict: Verdict | null;
  reasons: Reason[];
  observations: Observation[];
  calculation: Calculation | null;
  explanation: string;
  /** Proposed: metadata of the series the grounding step accepted (from retrieval). */
  selected_series?: SeriesCandidate | null;
  /** Proposed: grounding implementation disclosure. */
  grounding?: GroundingInfo | null;
}

export interface AnalysisResponse {
  schema_version: string;
  analysis_id: string;
  execution_mode: ExecutionMode;
  submitted_text: string;
  snapshot_id: string | null;
  model_version: string | null;
  claim_results: ClaimResult[];
  warnings: string[];
}

/** Proposed body of GET /api/v1/ready (200 when ready, 503 when not). */
export interface ReadinessBody {
  ready: boolean;
  mode?: ExecutionMode | null;
  snapshot_id?: string | null;
  reason?: string | null;
}

/** Proposed error body for 4xx/5xx responses. FastAPI's default 422 `detail` shape is also accepted by the client. */
export interface ErrorBody {
  error: { code: string; message: string };
}
