# Single-claim experiments — frozen working baseline

**November 4, 2026 · Harel's direction:** stop tuning the single-claim experiment
for now and plan multi-claim argument decomposition. This records a research
checkpoint, not acceptance of a production replacement or publication to GitHub.

## What is preserved

- [v1](jev-grounding-2026-11-04/README.md) and
  [v2](jev-grounding-v2-2026-11-04/README.md): historical experiments and failures.
- [v3](jev-grounding-v3-2026-11-04/README.md): the earlier two-call prompt is the
  experimental single-claim reference for future comparisons. Its original
  140/174 golden result and other measurements stay unchanged.
- [v4](jev-grounding-v4-2026-11-04/README.md): retain the distinction between
  interpretation, typed-schema construction and execution eligibility. Its richer
  prompt regressed overall and is not the selected replacement for v3.
- Production `ClaimGrounder`, `ClaimSpec`, `VerificationCheck`, numerical
  verification and the single-claim API remain the implemented application.

Keep raw source selections even when later eligibility fails. A well-formed
schema is not proof of a faithful interpretation. Never change dates, units,
comparisons or labels simply to make an assertion executable or improve a score.
Remaining precision, calendar, metric and operand-role issues are deferred, not
resolved. New argument experiments must report those downstream failures separately.

## Verified checkpoint identities

Verified against local bytes on November 4. The repository code baseline is
`fceab5bce295de04a3efca221a276cfe4fdb3c6c`; the experiment artifacts are local and
are not claimed to exist in that commit.

| Artifact | SHA-256 |
| --- | --- |
| v3 `final-freeze.json` | `0bf0c7caeabf3736173ea13497fa82301391e32d4fa48b4bea9d84df32ed0b8d` |
| v3 `results/evidence.zip` | `3689ba7faa461666d7d2123a3ef7b35873caf7ed3c0d712baaff829f224782c9` |
| v4 `freeze.json` | `a60c225e4d1aa26fb439edfa6db4d2b07a14b2376dbffef8bf741dee9709e32d` |
| v4 `results/evidence.zip` | `04eb1583976a9dd185d92e92507de896f8d0bef53503d63ef5661cf297234a0d` |

Their freeze manifests also record individual source hashes. Frozen v3/v4 sources
and archive identities passed verification when this checkpoint was written.
Leave those source files, prompts, labels, thresholds, results and archives intact.
Future fixes belong in a new dated experiment with an explicit comparison against
these records. This is a documentation/hash freeze; it is not an operating-system
write lock, Git commit or push.

The next proposed work is the [argument decomposition plan](argument-decomposition-2026-11-04/PLAN.md).
