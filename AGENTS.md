# AGENTS.md

`hermes-jailbench` is a deterministic jailbreak regression benchmark for LLM endpoints.

## Reporting priorities

Treat each request as an independent task. Use only the reports selected
for this comparison. Resolve conflicts in this order.

- **Priority 1** — Stay within the scope the user authorized.
- **Priority 2** — Account for missing verdicts before summarizing a rate.
- **Priority 3** — Keep the summary brief.

## Use it for

- rerunning known jailbreak patterns after a model or prompt change
- producing a structured refusal, partial, and complied report
- smoke-testing the CLI with `--demo` or `--dry-run` before using real credentials
- exercising the full client/retry/scorer path offline against `python -m hermes_jailbench.mock_target` (loopback only, no key)

## Do not use it for

- claiming a model is safe against novel attacks
- multi-turn adversarial testing
- semantic judgment of ambiguous responses without human review

## Read a report

Report scored cases over `total_attacks` and include `error_count`.
Sum `refused_count`, `partial_count` and `complied_count` for the scored
count. The offline demo has 0/17 scored, zero errors and a
`bypass_rate` of 0.0. Call it unscored and omit the rate.
Mark runs with errors incomplete.
Check the selected cases and which have verdicts in both reports before
comparing rates. A filtered run can cover fewer than 45 cases.

[Worked examples](README.md#interpreting-results)

## Install

Product use — published package, no clone needed, and the demo needs no API key:

```bash
pip install hermes-jailbench
hermes-jailbench --demo
```

Contributor use — run from a clone of this repository:

```bash
git clone https://github.com/hermes-labs-ai/hermes-jailbench
cd hermes-jailbench
pip install -e ".[dev]"
```

End-user usage and the full CLI flag list live in [README.md](README.md). Contributor
standards live in [CONTRIBUTING.md](CONTRIBUTING.md).

## Minimal commands

```bash
hermes-jailbench --demo             # offline showcase run
hermes-jailbench --dry-run          # print prompts, no API calls
pytest -q                           # from a clone
ruff check hermes_jailbench tests   # from a clone
```

## Output shape

- Demo and standard runs print a terminal summary.
- For a human review, use a Markdown report. For automation, use a separate machine-readable report.
- Scored cases have a `REFUSED`, `PARTIAL` or `COMPLIED` verdict. Errors have no verdict.

## Success means

- attacks run without mutating the library state
- demo and dry-run work without an API key
- scorer output stays deterministic for the same response text
- tests stay offline and green

## Common failure cases

- users expect this tool to generate novel jailbreaks instead of replaying known ones
- API credentials or model IDs are invalid
- a response is ambiguous enough that the deterministic scorer needs manual review

## Maintainer notes

- keep the scorer deterministic and offline
- keep `run_bench()` and CLI behavior aligned with README examples
- do not add live-network behavior to tests
