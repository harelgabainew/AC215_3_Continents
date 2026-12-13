# Reading the analysis workspace

**Claim** examines an argument by one person. **Discussion** compares contributions from multiple speakers. Both preserve the original text so the reader can check the interpretation before relying on the report.

## Claim

1. Inspect how the text was split into statements. A sentence can include a measured fact and an opinion about it.
2. Check the proposed series, time period, units and direction of change. Clarify an ambiguous reading before treating it as a factual result.
3. Use the calculation and source observations to understand a supported or contradicted fact. A missing input or an unavailable provider can leave the check unresolved.
4. Read the assessment separately. A correct number alone cannot establish the writer’s conclusion.

The [verification walkthrough](../architecture/claim-verification-flow.md) follows the calculation. The [confidence policy](../engineering/ms4-review-safeguards.md) explains when the system stops.

## Discussion

Check the topic and speaker attribution first. A contribution can support an argument while containing a factual error. Follow each check back to the source, then compare the supporting and opposing cases and the Arbiter's synthesis. A missing or incomplete side limits the report. See [how the roles use evidence](../architecture/discussion-verification-flow.md).

## What the evidence means

| Visible information | Interpretation |
| --- | --- |
| Selected indicator | A candidate series matched the requested meaning. Its retrieval score does not measure the truth of the claim. |
| Factual result | The stated operation could be checked against observations, or the result explains why the check stopped. |
| Statistical context | A compatible ERE analysis adds historical model context. It cannot prove causation. Missing context leaves completed facts intact. |
| Generated text | The report explains the admitted evidence. Review the linked sources and outstanding gaps. |

## Saved results and access

[History](../../apps/web/README.md#request-history) lists recent accepted jobs for this browser, API and account. Following a link opens the existing job subject to server authorization and retention. The index can be empty on a new device. Keep analysis text and identity tokens out of shared URLs.

The [offline demonstration](../../demo/offline/README.md) replays bundled examples. Use [live mode](../../infra/runbooks/startup.md) to analyze new text. The [earlier design record](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/docs/product/ui-decisions.md) preserves the original decisions and their implementation dates.
