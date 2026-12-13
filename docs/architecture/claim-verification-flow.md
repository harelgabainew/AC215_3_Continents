# Claim and argument verification

A Claim is one person's submission. It may contain several factual statements, an argument connecting them, or an opinion without a measurable assertion.

1. The client reads [capabilities](claim-preparation-flow.md). With recovery enabled it creates a durable session. The direct analysis route serves the simpler request path.
2. Jev identifies statements and relationships. Each eligible historical assertion gets a separate interpretation and calculation. The browser can show completed facts alongside unresolved text.
3. The [argument verifier](argument-verification-flow.md) checks whether the required facts support evaluating a relationship. Refuting a premise does not overwrite a separately verified conclusion.
4. For eligible relationships the [ERE service](../../services/ere/README.md) can fit historical observations. A fit does not establish causation or predict a new observation.
5. The user can clarify eligible gaps once. The optional cited assessment uses the saved evidence and reports what remains uncertain.

## Reading a result

A number may match the retrieved observations while the conclusion remains unsupported. Check the indicator, time window, transformation and units first. Then inspect the factual prerequisites and statistical limitations. A match against current revised observations may differ from the figure available when a headline was published.

See the [walkthrough](../PROJECT_GUIDE.md) for an example. The [MS2 rules](ms2-claim-verification-flow.md) and [original ERE integration](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md) are historical references.
