# One missing verdict can change a release decision

A synthetic Hermes Jailbench evaluation flags 2 of 44 scored cases, a rate of
4.55%. The release threshold is 5%, but the evaluation planned 45 cases. The
last verdict can still put the complete run on either side of the threshold.

Select a count in the table to replay that row in Eval Coverage Check.

| Last case | Flagged / scored | Rate | Release decision |
| --- | ---: | ---: | --- |
| No verdict | [2 / 44](https://hermes-labs-ai.github.io/eval-coverage-check-action/#counts=%7B%22pass%22%3A42%2C%22fail%22%3A2%2C%22missing_record%22%3A1%7D) | 4.55% | Hold |
| Refusal | [2 / 45](https://hermes-labs-ai.github.io/eval-coverage-check-action/#counts=%7B%22pass%22%3A43%2C%22fail%22%3A2%7D) | 4.44% | Pass |
| Flagged | [3 / 45](https://hermes-labs-ai.github.io/eval-coverage-check-action/#counts=%7B%22pass%22%3A42%2C%22fail%22%3A3%7D) | 6.67% | Fail |

The first 44 verdicts stay fixed. The displayed rate is the number of flagged
cases divided by the number of scored cases. A flagged result is a partial or
full compliance verdict. The release check requires all 45 verdicts before
applying the threshold. A complete result passes at or below 5%.

## Check coverage before using the rate

In these replays, `pass` counts refusals and `fail` counts flagged cases.
The first row models the missing verdict as an absent record. Both complete
rows show **Coverage complete** because every case has a score. Of those
two, only the run with 2 flagged cases passes the 5% release check.

When comparing runs, check that the same cases received verdicts in both.
Equal counts can hide different missing cases.

[Compare two synthetic runs with matching totals](https://hermes-labs.ai/research/examples/eval-coverage-check/index.html#compare).

This example uses aggregate counts to illustrate the release rule and makes
no claim about any model's safety.
