# TODO — Milestone 2
# Purpose: Runtime settings: execution mode, FRED key/timeouts, Chroma connection, artifact locations, limits.
# Owner: Martin (API/verifier lead, D01); Harel reviews semantics/integration; Pam owns variable names, defaults, and documentation
#
# Tasks:
# - Modes: disabled / fixture / live; real analysis is live (observations fetched from FRED, D14). `snapshot` is dropped (Guide §11.3).
# - Starter variables (EF_BACKEND, CHROMA_HOST, CHROMA_PORT, CHROMA_COLLECTION); the env-var prefix (EF_ vs a new one) is still open; D08 settled Python package names only.
# - Bounds from configs/limits.yaml: input length, top-K, timeouts (REQ-NFR-010).
# - Never log secret values (REQ-NFR-002).
