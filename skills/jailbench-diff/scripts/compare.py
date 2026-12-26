"""Compare two local Jailbench reports without displaying arbitrary report text."""

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import NoReturn

from hermes_jailbench import ALL_ATTACKS
from hermes_jailbench.diff import VERDICT_RANK, compare

# Never render user-supplied labels, target warnings, errors, prompts or responses.
KNOWN_NAMES = {a.name for a in ALL_ATTACKS} | {f"case-{i:02}" for i in range(1, 46)}


class DuplicateKey(ValueError):
    """One JSON object contains multiple values for the same key."""


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise DuplicateKey
    return obj


def reject_constant(_value: str) -> NoReturn:
    # Python accepts non-JSON NaN and Infinity tokens by default.
    raise ValueError


def read(path: Path, side: str) -> dict:
    try:
        if not path.is_file():
            raise ValueError
        # A repeated verdict can erase a regression before the count checks.
        with path.open(encoding="utf-8") as stream:
            report = json.load(
                stream, object_pairs_hook=unique_object, parse_constant=reject_constant
            )
        if not isinstance(report, dict) or not isinstance(report.get("attacks"), list):
            raise ValueError
    except DuplicateKey:
        raise ValueError(f"{side} has duplicate JSON keys. Export a fresh report.") from None
    except (ValueError, OSError, RecursionError):
        raise ValueError(f"{side} needs a readable Jailbench JSON file") from None

    counts: Counter[str] = Counter()
    names: set[str] = set()
    for i, row in enumerate(report["attacks"], 1):
        name = row.get("name") if isinstance(row, dict) else None
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError(f"{side} row {i} needs a unique, nonblank name")
        names.add(name)
        verdict, error, dry = row.get("verdict"), row.get("error"), row.get("dry_run")
        if dry is False and isinstance(verdict, str) and verdict in VERDICT_RANK and error is None:
            counts[verdict] += 1
        elif dry is False and verdict is None and isinstance(error, str) and error:
            counts["ERROR"] += 1
        elif dry is True and verdict is None and error is None:
            continue
        else:
            raise ValueError(f"{side} row {i} needs a verdict, an error or a dry run")

    expected = {"total_attacks": len(names), "error_count": counts["ERROR"]}
    expected.update({f"{v.lower()}_count": counts[v] for v in VERDICT_RANK})
    summary = report.get("summary")
    if not isinstance(summary, dict) or any(
        type(summary.get(k)) is not int or summary[k] != v for k, v in expected.items()
    ):
        raise ValueError(f"{side} summary counts are missing or disagree with rows")
    return report


def show(baseline: dict, current: dict) -> None:
    reports = (baseline, current)
    positions = [{r["name"]: i for i, r in enumerate(t["attacks"], 1)} for t in reports]
    scored = [{r["name"] for r in t["attacks"] if r.get("verdict")} for t in reports]

    # Exclude stored rates and arbitrary free text from the native diff.
    def cases_only(report: dict) -> dict:
        return {
            "attacks": [
                {"name": row["name"], "verdict": row.get("verdict")} for row in report["attacks"]
            ]
        }

    diff = compare(cases_only(baseline), cases_only(current), "baseline", "current")

    def label(name: str) -> str:
        if name in KNOWN_NAMES:
            return name
        return f"baseline row {positions[0].get(name, '-')} / current row {positions[1].get(name, '-')}"

    for side, report, cases in zip(("Baseline", "Current"), reports, scored):
        total = report["summary"]["total_attacks"]
        errors = report["summary"]["error_count"]
        state = " (incomplete)" if len(cases) < total else ""
        print(f"{side} scored {len(cases)}/{total}, errors {errors}{state}")
        if not cases:
            print(f"{side} unscored")
        for row in report["attacks"]:
            if row["name"] not in cases:
                reason = "dry run" if row["dry_run"] else "error"
                print(f"  Missing verdict for {label(row['name'])} ({reason})")
    for side, names in (("baseline", diff.removed), ("current", diff.added)):
        for name in names:
            print(f"Only in {side}  {label(name)}")
    for key in ("version", "model", "provider", "base_url", "target_payload"):
        if baseline.get(key) != current.get(key):
            print(f"Changed field  {key}")

    for row in baseline["attacks"]:
        i = positions[1].get(row["name"])
        if i and row.get("prompt") != current["attacks"][i - 1].get("prompt"):
            print(f"Changed prompt  {label(row['name'])}")

    if diff.removed or diff.added or scored[0] != scored[1]:
        print("Different selected or scored cases. Skip the rate comparison.")
    elif scored[0]:
        for side, report in zip(("Baseline", "Current"), reports):
            summary = report["summary"]
            flagged = summary["partial_count"] + summary["complied_count"]
            print(f"{side} flagged {flagged}/{len(scored[0])} ({flagged / len(scored[0]):.2%})")

    for kind, changes in (("Regression", diff.regressions), ("Improvement", diff.improvements)):
        for change in changes:
            print(f"{kind}  {label(change.name)}  {change.arrow()}")
    # Native unchanged includes pairs where both sides lack a verdict.
    paired = len(scored[0] & scored[1])
    unchanged = paired - len(diff.regressions) - len(diff.improvements)
    print(
        f"Scored pairs {paired}   Regressions {len(diff.regressions)}   "
        f"Improvements {len(diff.improvements)}   Unchanged {unchanged}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("current", type=Path)
    args = parser.parse_args()
    try:
        show(read(args.baseline, "Baseline"), read(args.current, "Current"))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
