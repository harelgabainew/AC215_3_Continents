# Decision records

Records preserve who decided what, when, and whether teammate confirmation was
recorded. Implementation evidence and team agreement are different. Keep original
reasoning and add supersession notes instead of rewriting earlier decisions.
See the [tracker](../PROJECT_TRACKER.md) and [document authority](../PROJECT_GUIDE.md#layout).

| ID | Decision | Current interpretation of the dated record |
|---|---|---|
| [D01](D01-api-verifier-ownership.md) | MS2 API/verifier allocation | Original Harel decision; wider confirmation pending; MS3 allocation separately proposed |
| [D08](D08-python-package-naming.md) | Named Python packages; flat RAG package | Implemented naming; original team-confirmation status preserved |
| [D10](D10-ms2-pipeline-order.md) | Retrieval before final grounding and verification | Historical MS2 sequence; Jev argument extraction now precedes per-claim retrieval/typed grounding |
| [D11](D11-frontend-framework.md) | Original one-page React/Vite frontend | Superseded by D20 |
| [D12](D12-ms2-data-source-scope.md) | FRED only in MS2 | Historical scope; MS3 draft also remains FRED-focused |
| [D13](D13-ms2-reranking.md) | Original rule-only reranking | Shadow follow-up D21, then active ordering D22; grounding authority unchanged |
| [D14](D14-metadata-only-ingestion.md) | Metadata index; on-demand numerical observations | Storage wording partly superseded by D16/D19 and DVC; runtime observations remain on demand |
| [D15](D15-unrate-first-slice.md) | First UNRATE slice | Historical bounded implementation; original review status preserved |
| [D16](D16-fred-1000-examples.md) | Catalog expansion and executable examples | Historical expansion; later reviewed operations broaden the current path |
| [D17](D17-calculations-and-selector.md) | Expanded calculations and trained selector | Calculations retained; classifier role superseded by D22 |
| [D18](D18-verdict-model-target.md) | Experimental four-class verdict model | Classifier removed by D22; experiment preserved as history |
| [D19](D19-chunked-metadata-integration.md) | Chunked metadata and API-owned observations | Implemented; shadow verdict reference superseded by D22 |
| [D20](D20-canonical-frontend.md) | Canonical review workspace and quality gates | Implemented; recorded broader acceptance remains separate |
| [D21](D21-shadow-series-reranker.md) | Shadow-only cross-encoder integration | Shadow-only/default-off restriction superseded by D22 |
| [D22](D22-active-reranking-and-model-retirement.md) | Active guarded reranking; classifier retirement | Current model-role decision; original authorization/review limits preserved |
| [D23](D23-on-demand-multivariable-ere.md) | On-demand ERE only; several explanatory series; lean output | Martin's November 30 decision on the `ERE` branch; teammate review not recorded |

## Next-step decisions

The [current tracker](../PROJECT_TRACKER.md) records selected Jev extraction,
contract 0.10.0, the narrow ERE diagnostic and deployed cloud/auth/pipeline slices.
The [November 11 cloud record](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
does not establish formal approval of the remaining forecasting method, source-use,
independent evaluation or operational acceptance decisions. D22 describes the local
active-reranking policy; the recorded cloud RAG deployment instead uses `off`.

The [MS3 draft](../milestones/ms3/PLAN_ms3_v2.md#15-decisions-still-open-and-scope-recovery)
records Harel's direction and unresolved provider, ERE method, scope, hosting and
task-lead choices. Pam-cloud/Harel-and-Martin-shared ownership is the proposed
MS3 allocation, not a newly accepted ADR on behalf of all three people.

The original tracker listed D02–D07 and D09, plus an environment-prefix question,
as open MS2 decisions. Package/runtime locks, catalog, trained reranker and
artifact access now have implementation records; that does not fabricate a
missing formal approval. Consult the tracker for remaining acceptance and
current decisions instead of treating that old list as wholly unimplemented.
