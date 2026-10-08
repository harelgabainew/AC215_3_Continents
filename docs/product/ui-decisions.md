# UI decisions — MS2 frontend

Owner: Harel · REQ-UI-001–004, REQ-NFR-008 · Recorded 2026-10-04

| Topic | Decision |
|---|---|
| Framework | React + TypeScript + Vite ([D11](../decisions/D11-frontend-framework.md)) |
| Look and feel | Follows the earlier Antagonist MVP (`mvps/antagonist-mvp`): Geist type, quiet monochrome palette, thin borders, `antagonist.` wordmark, eyebrow + large question heading, 650px centred column, MVP evidence card (value pair + thin bars, mono "reproducible calculation" box, "Definition & provenance"). Scripted behaviour and fixture "facts" were not carried over. |
| Styling | Plain CSS (`apps/web/src/styles/global.css`), ported tokens only. No Tailwind, no component library, no icon library; text symbols (✓ × ! ○ → ›) instead. |
| Layout | One page. The result appears below the input, and the input stays editable so a reworded claim can be re-checked. No stepper, tabs, sidebar, graph, or export. |
| Future features | Nothing shown for discussion, screenshot, evidence graph, or Perspectives/agents in MS2. Not even disabled controls. |
| Interpretation | "Interpreted as" shows only fields returned by the API (series, frequency, periods, comparison operator, claimed quantity, unresolved fields). The UI never decides how a claim is interpreted (e.g. December-to-December vs annual average; that's D02). |
| Verdict states | ✓ Supported · × Refuted · ! Insufficient evidence · ○ Not checkable by this method (out_of_scope, null verdict) · ○ Not a checkable factual claim (not_verifiable) · ? Needs clarification (ambiguous). Symbol + text + muted colour, never colour alone. |
| Scores | Retrieval score is labelled as a ranking score, not a probability. No "confidence %" (REQ-ML-009). |
| Failures vs results | Abstentions are results (HTTP 200). 422 validation, 501 unsupported, 503 not ready, network/proxy failures, and malformed responses each get their own notice, worded as "not a verdict on your claim". |
| Mode indicator | Header shows readiness (Ready / Not ready / API unreachable) with text + dot, and the mode label. Each result carries its own mode tag from `execution_mode`. |
| Fixture mode | Only with `VITE_ENABLE_FIXTURES=true`: dashed warm FIXTURE MODE banner, scenario picker, synthetic payloads from `packages/contracts/examples`. Never a fallback; excluded from the default build. |
| Loading | A plain "Analyzing…" with an indeterminate bar and Cancel. No fake stage-by-stage progress. |
| Accessibility | Keyboard-usable (Ctrl/⌘+Enter submits), visible focus rings, result heading receives focus, `aria-live` for status, reduced-motion respected. |
| Attribution | FRED notice shown on any result whose provider/source is FRED (Guide §6.6). |
