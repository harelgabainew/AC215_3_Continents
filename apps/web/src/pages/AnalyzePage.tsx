// TODO — Milestone 2
// Purpose: Main MS2 page: user enters one economic claim, frontend calls the API, result is shown.
// Owner: Harel
//
// Tasks:
// - Compose ClaimInput, AnalysisStatus, and ClaimResultCard (MS2-021, MS2-022).
// - Submit a single_claim AnalyzeRequest through api/client.ts; never construct results locally.
// - Display: interpreted claim, FRED source/series, observations, calculation, and verdict
//   (Supported / Refuted / Insufficient evidence), or the abstention reason (REQ-UI-002).
// - Handle empty, loading, validation-error, not-ready (503), unsupported (501), and abstention states (REQ-UI-003, REQ-API-003).
// - Make the execution mode (fixture / snapshot) unmistakable; fixture output must look synthetic.
