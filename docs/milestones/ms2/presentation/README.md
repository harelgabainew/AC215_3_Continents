# Milestone 2 presentation

> **Historical team-review deck — assembled October 19, 2026.** This page and its remaining-work instructions describe that assembly date; they do not identify a verified final submitted deck or a current action list. Preserve the deck and notes as recorded. Use the [current architecture](../../../architecture/current-technical-architecture.md) for today's topology and the [MS3 draft](../../ms3/PLAN_ms3_v2.md) for proposed work.

Assembled October 19, 2026 for the October 22 TF meeting. This is a team review
version: update the remaining-work slide after Martin's backup/chunking work
lands and rehearse the explanation before evaluation.

- [Editable PowerPoint](antagonist-ms2.pptx): 13 slides, with source references and
  speaking prompts in the PowerPoint notes. Slides 1-11 form the main talk;
  slides 12-13 are repository/demo appendices.
- [Source outline and speaker notes](speaker-notes.md): readable content, evidence
  references, timing and explanations for repository navigation.
- [Live demonstration evidence](../evidence/harel-2026-10-19/README.md): current
  screenshots, claim, retrieved series, observations, calculation and raw output.

## Run of show

| Slides | Topic | Approximate time |
|---|---|---|
| 1-2 | Purpose, working interface and demo boundaries | 1 min 45 sec |
| 3-4 | Compose, ingestion and persistent data | 2 min 30 sec |
| 5-7 | Cross-encoder, worked calculation and ranking evidence | 3 min 45 sec |
| 8-10 | Environments, credentials, evaluation and runtime evidence | 3 min 15 sec |
| 11 | Remaining acceptance and submission | 1 min |

Total: about 12 minutes 15 seconds, including a short demonstration during slide 6.
Divide speaking time by agreement, but every teammate needs to explain the whole
pipeline. Appendix slides are for questions rather than extra planned talk time.

## Before presenting

1. Check the real stack, API readiness and active reranker availability. Use the
   exact unemployment example in the evidence guide.
2. Review the provider acquisition/realtime dates; captured values are not a
   promise of original-release values or unchanged future FRED responses.
3. Refresh slide 11 only when the remaining work has evidence. Do not describe the
   DVC pointer as a completed shared restore workflow or integration tests as a
   completed chunking quality experiment.
4. Agree on speaking roles and practice a complete timed run without AI tools.
   Each teammate should navigate Compose, a Dockerfile, uv dependencies,
   ingestion, ranking, grounding, calculation, contracts and frontend code.
5. Keep `.env`, raw container environments and expanded Compose configuration off
   screen. Show `.env.example` and the credentials guide instead.
6. If a provider fails during the demo, identify the saved request/response as
   **recorded evidence**. The running application does not use those files as a fallback.

The deck keeps native editable text and embeds actual runtime/frontend screenshots.
No speaker should claim a fresh-machine build from the October 19 capture: it
used the existing local stack. The full 174-claim result is the separately dated
October 18 run. Slides and Markdown notes should be kept in agreement when edited.
