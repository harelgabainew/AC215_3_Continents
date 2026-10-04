// TODO — Milestone 2
// Purpose: Typed HTTP client for the API (GET /api/v1/health, GET /api/v1/ready, POST /api/v1/analyze).
// Owner: Harel
//
// Tasks:
// - Send AnalyzeRequest and parse AnalysisResponse using types/analysis.ts (REQ-API-004).
// - Map 422 / 501 / 503 to distinct UI states; treat 200 abstentions as results, not errors (SRS §6.4).
// - No fixture fallback when the API fails (REQ-NFR-005).
// - No secrets in this file or in frontend environment variables (REQ-NFR-002).
