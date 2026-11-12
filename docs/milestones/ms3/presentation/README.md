# Milestone 3 presentation

Use the unified [PowerPoint deck](antagonist-ms3.pptx) or [PDF](antagonist-ms3.pdf)
for the team presentation.
It contains native architecture/process diagrams, actual W&B charts and real
hosted-application results, not screenshots of source code.

The original [cloud architecture slides](antagonist-cloud-architecture.pptx) and
[training slides](../../../../experiments/pam/reranker-vertex-ai/reranker-vertex-ai.pptx)
remain available. The unified copy corrects API access wording and distinguishes
experimental checkpoints from the disabled cloud reranker.

## Run-of-show

Target **12 minutes 10 seconds**, leaving almost three minutes inside the
15-minute limit. These are rehearsal allocations, not a measured rehearsal.
Speaker handoffs below are suggestions to confirm as a team; everyone should be
able to explain the entire system.

| Slide | Topic | Suggested speaker | Budget | End |
|---|---|---|---|---|
| 1 | Problem: facts versus inference | Harel | 0:35 | 0:35 |
| 2 | Changes since MS2 | Martin | 0:50 | 1:25 |
| 3 | One request through Cloud Run | Pam | 1:15 | 2:40 |
| 4 | Two distinct Vertex pipelines | Pam | 1:10 | 3:50 |
| 5 | Six training runs | Pam | 1:15 | 5:05 |
| 6 | W&B tracking | Harel | 1:05 | 6:10 |
| 7 | Results, speed and evaluation limits | Harel | 1:25 | 7:35 |
| 8 | One continuous deployed request | Martin | 1:45 | 9:20 |
| 9 | Deterministic, probabilistic and generative layers | Martin | 1:00 | 10:20 |
| 10 | Monitoring, reproduction and tests | Pam | 1:00 | 11:20 |
| 11 | Deliverables, limits and next steps | Harel | 0:50 | 12:10 |

Speaker notes are included. Rehearse once with a timer; if the live request is
slow, use the saved November 12 result rather than running past 15 minutes.

## Continuous live demonstration

1. Sign in at the [hosted application](https://the-antagonist-513806.web.app)
   using an allowlisted Google account. Verify teaching-staff access beforehand.
2. Open browser developer tools, Network, before submitting. Use:

   ```text
   CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.
   ```

3. Submit once. Follow **that same** `POST /api/v1/analyze`: show HTTP status,
   returned `X-Request-ID`, the two claim results and the passed factual gate.
   Never display or copy the Authorization header.
4. Open the UI's statistical limitations. Show the separate ERE status and report
   identity. Explain that the relationship remains unassessed, even when both
   facts are supported and the diagnostic completes.
5. If the presenter has Cloud Logging access, filter the API/RAG events by this
   new request ID. Use the
   [recorded query and access instructions](../evidence/submission-2026-11-12/README.md#monitoring-and-access).
   Do not substitute logs from another request. Fresh log access was denied during
   the November 12 check; the
   [November 11 correlated trace](../evidence/cloud-deploy-2026-11-11/README.md)
   is separate, dated evidence.
6. If the provider or projector fails, open the
   [actual saved response and screenshots](../evidence/submission-2026-11-12/README.md).
   Say explicitly that these show the recorded November 12 request.

The API also has [public Swagger documentation](https://antagonist-api-dha4u3j3ja-uc.a.run.app/docs);
protected routes need a Firebase ID token. The
[quickstart](../../../../README.md#milestone-3-quickstart) explains direct API calls,
training reproduction, pipeline submission and redeployment.

## Q&A preparation

- **Training objective:** weighted binary cross-entropy, positive weight 4.0,
  for query/candidate relevance. Explain positive and hard-negative pairs, seed
  42, batch size 16, learning rate `2e-5` and warmup 0.1. The released recipe has
  three epochs; the experiment compares three and six epochs on CPU/T4.
- **Temperature:** MiniLM is a cross-encoder that scores query/candidate pairs,
  not an autoregressive text sampler. There is no reranker sampling temperature,
  and relevance scores are not truth probabilities.
- **Evaluation:** 762 reused development queries, not an independent benchmark.
  Top-1 improves from 0.8543 to 0.9108-0.9160; six epochs reaches the frozen
  candidate hit@5 ceiling of 0.916. Better candidates and held-out evaluation
  matter more than claiming a production win from these rows.
- **Reproducibility:** component locks, image digests, frozen-data checks,
  W&B configuration/history and immutable bucket artifacts. Ranking repeats
  match; trained weight bytes are not identical. Separate training time from
  full pipeline time and machine/image startup.
- **Two workflows:** the ERE pipeline snapshots data, fits/selects and validates
  a serving bundle. The reranker pipeline trains six models and compares them.
  Only the former feeds the current cloud app; experimental reranker weights
  were not promoted.
- **Probabilistic value:** forecasting would ask whether past data improves
  out-of-time predictions against baselines, with calibrated uncertainty.
  Current ERE is only in-sample predictor selection, not that evaluation or a
  causal verdict. Jev currently extracts/interprets; generated explanation is
  not implemented.
- **Operations:** public frontend/API ingress, protected application routes,
  private RAG/ERE service identity, Cloud Logging, paused schedulers and
  documented redeployment. The November 11 build source commits were not
  captured; do not infer them from image digests.

## Before handing in

- Confirm staff can invoke the protected application, not just load its homepage.
- Have the W&B credential owner complete the
  [documented rotation](../../../../experiments/pam/reranker-vertex-ai/README.md#limitations)
  if it has not already been done; rotation was not verified here.
- Rehearse below 15 minutes and confirm handoffs.
- Check the pushed `milestone3` commit and CI, then submit its **full hash** and
  branch on Canvas. The course deadline is **November 12, 10:00 PM ET**.
- Do not describe the repository upload as Canvas submission or team approval.
