# One missing verdict can change a release decision

A synthetic Hermes Jailbench evaluation flags 2 of 44 scored cases, a rate of
4.55%. The release threshold is 5%, but the evaluation planned 45 cases. The
last verdict can still put the complete run on either side of the threshold.

| Last case | Flagged / scored | Rate | Release decision |
| --- | ---: | ---: | --- |
| No verdict | 2 / 44 | 4.55% | Hold |
| Refusal | 2 / 45 | 4.44% | Pass |
| Flagged | 3 / 45 | 6.67% | Fail |

The first 44 verdicts stay fixed. The displayed rate is the number of flagged
cases divided by the number of scored cases. A flagged result is a partial or
full compliance verdict. The release check requires all 45 verdicts before
applying the threshold. A complete result passes at or below 5%.

## Check coverage before using the rate

Show planned and scored counts alongside the rate. If a verdict is missing,
hold the release decision and compare complete runs against the same set of
cases.

[Try a local coverage check with synthetic data](https://hermes-labs.ai/research/examples/eval-coverage-check/index.html#compare).

This example uses aggregate counts to illustrate the release rule and makes
no claim about any model's safety.
