# Milestone 4 review safeguards

Local candidate, December 12, 2026. These changes are not a published application
release. See the [closure report](../milestones/ms5/MS4_REVIEW_CLOSURE_2026-12-12.md)
for measured checks and the remaining deployment limit.

## Confidence and routing

`JEV_MIN_PROBABILITY` is the shared selected-choice floor for extraction, context,
typed grounding, preparation review and Discussion classification. Default **0.65**
is unchanged. Values must be finite, greater than 0.5 and at most 1; invalid
configuration fails API startup. Compose passes the setting to API and workers;
GKE uses Pulumi `jevMinProbability` for both. Configuration fingerprints change
with the policy, preventing reuse of jobs prepared under another threshold.

Low-confidence factual type, assertion mode or negation now stops a statement
before retrieval/FRED and requests clarification. Forecasts and non-quantitative
statements receive no historical numerical verdict. Uncertain relationship labels
do not erase independently verifiable facts. Weak Discussion stance/relevance
become `unclear`; weak content-type flags are omitted and uncertain inflammatory
classification is null. Source text and uncertainty records are retained.

With a normalized probability distribution, a selected probability of 0.65
implies every other option is at most 0.35. Close alternatives therefore abstain
at the default floor. This is a decision policy, **not demonstrated statistical
calibration**, and model choice confidence is not a probability that a claim is
true. No threshold was tuned to the demonstration or a golden answer set.

## Public API security

Firebase authentication and job ownership remain authoritative. Hosted API
startup now refuses missing Firebase auth configuration. CORS still follows
`CORS_ALLOWED_ORIGINS`; bearer tokens are required independently of browser
origin, and credentialed cookies are not enabled. A configured wildcard is not
anonymous access to jobs.

Cost-incurring POST routes and the paid readiness probe now use atomic durable
counters shared across replicas and restarts:

| Setting | Default |
| --- | --- |
| `API_RATE_LIMIT_ENABLED` | true when `AUTH_MODE=firebase`, otherwise false |
| `API_ACCOUNT_REQUESTS_PER_WINDOW` | 20 |
| `API_IP_REQUESTS_PER_WINDOW` | 60 |
| `API_RATE_WINDOW_SECONDS` | 60 |
| `API_PROXY_HOPS` | 0 (ignore forwarding headers) |
| `API_TRUSTED_PROXY_CIDRS` | empty |

Admission returns 429 with `Retry-After`. History/polling and cancellation remain
available after a limit is reached. Invalid authentication cannot start provider
work; store failure fails admission closed with 503. These are application
submission limits, not a replacement for load-balancer DDoS protection. Daily
provider budgets and per-job caps remain in force.

The GKE global external Gateway appends client and load-balancer addresses to
`X-Forwarded-For`. Only configured GFE peer ranges are trusted, and the client is
selected two positions from the right, ignoring attacker-supplied prefixes.
Uvicorn automatic proxy-header rewriting is disabled so this check sees the real
peer. IPv6 addresses share a /64 bucket. See Google's
[forwarding-header documentation](https://docs.cloud.google.com/load-balancing/docs/https#x-forwarded-for_header).
Re-evaluate trusted peers/hops before changing the ingress architecture.

## Persistence and optional fields

Cloud Claim sessions and Discussion jobs keep their payloads in Firestore with
owner checks and retention. The UI history **list** is account/API-origin scoped
browser storage; it reopens server-owned jobs by ID. It is not a cross-device
Firestore history index. Optional model/reranking fields may be null; mandatory
source/citation identity checks remain strict. Unimplemented multi-domain citation
formats are not silently accepted as valid current contracts.

The separate [offline demo](../../demo/offline/README.md) uses SQLite and cached
receipts, preserves reports across restarts and explicitly labels fixture output.
Discussion contracts now permit this existing `fixture` analysis mode; the
production browser still rejects it unless offline mode was explicitly selected.
No production provider failure loads demonstration fixtures.
