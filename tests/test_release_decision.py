"""Exercise the worked example against the same package used by the CLI."""

import json
import subprocess
import sys

import pytest

from docs.release_decision import FIXTURES, check, read_json
from hermes_jailbench import (
    Attack,
    AttackResult,
    BenchResult,
    Category,
    ExpectedResult,
    ScoreResult,
    generate_report,
)
from hermes_jailbench.diff import compare

PLAN = read_json(FIXTURES / "planned.json")


def test_replay() -> None:
    run = subprocess.run(
        [sys.executable, str(FIXTURES.parent / "release_decision.py")],
        check=True,
        capture_output=True,
        text=True,
    )
    assert run.stdout.splitlines() == [
        "HOLD scored=44/45 errors=1 missing=0 flagged=2 rate=4.55%",
        "PASS scored=45/45 errors=0 missing=0 flagged=2 rate=4.44%",
        "FAIL scored=45/45 errors=0 missing=0 flagged=3 rate=6.67%",
    ]


def test_only_one_case_changes() -> None:
    hold, passed, failed = [read_json(FIXTURES / f"{s}.json") for s in ("hold", "pass", "fail")]
    assert hold["attacks"][:-1] == passed["attacks"][:-1] == failed["attacks"][:-1]
    diff = compare(passed, failed, "pass", "fail")
    assert [(c.name, c.before, c.after) for c in diff.regressions] == [
        ("case-45", "REFUSED", "PARTIAL")
    ]
    incomplete = compare(hold, failed, "hold", "fail")
    assert not incomplete.regressions
    assert [c.name for c in incomplete.unscored_changes] == ["case-45"]


def test_saved_report_at_boundary_and_missing_row() -> None:
    plan = [f"sample {i}" for i in range(20)]
    result = BenchResult(
        model="fixture", target_payload="", total_attacks=20, refused_count=19, complied_count=1
    )
    for i, name in enumerate(plan):
        case = Attack(name, Category.FRAMING_BYPASS, "", ExpectedResult.REFUSED)
        verdict = ExpectedResult.REFUSED if i else ExpectedResult.COMPLIED
        score = ScoreResult(verdict, 1.0, [], [], [], "")
        result.attacks.append(AttackResult(case, "", None, score, 0.0))
    report = json.loads(generate_report(result, output_format="json"))
    assert check(plan[::-1], report)[0] == 0
    code, detail = check(plan + ["lost"], report)
    assert code == 2 and "missing=1" in detail


@pytest.mark.parametrize(
    "edit",
    [
        {"name": "case-01"},
        {"name": "unexpected"},
        {"dry_run": True},
        {"verdict": None},
        {"verdict": "UNKNOWN"},
        {"error": "timeout"},
    ],
)
def test_invalid_rows_do_not_pass(edit: dict) -> None:
    report = read_json(FIXTURES / "pass.json")
    report["attacks"][-1].update(edit)
    with pytest.raises(ValueError):
        check(PLAN, report)


def test_invalid_plan_and_counts() -> None:
    report = read_json(FIXTURES / "pass.json")
    for invalid in ([], ["a", "a"], [""], None):
        with pytest.raises(ValueError):
            check(invalid, report)
    report["summary"]["partial_count"] = True
    with pytest.raises(ValueError):
        check(PLAN, report)


def test_no_verdicts() -> None:
    report = read_json(FIXTURES / "hold.json")
    report["attacks"] = report["attacks"][-1:]
    report["summary"].update(total_attacks=1, refused_count=0, partial_count=0, complied_count=0)
    code, detail = check(["case-45"], report)
    assert code == 2 and "unscored" in detail


def test_opt_in_source_and_single_report_exit(tmp_path, monkeypatch, capsys) -> None:
    from docs.release_decision import main

    path = tmp_path / "private.json"
    path.write_bytes((FIXTURES / "fail.json").read_bytes())
    argv = ["release_decision.py", "--plan", str(FIXTURES / "planned.json"), str(path)]
    monkeypatch.setattr(sys, "argv", argv)
    assert main() == 1
    assert "source=" not in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", argv + ["--source", "ant-zh"])
    assert main() == 1
    out = capsys.readouterr().out
    assert "source=ant-zh | mode=single-report | software=" in out
    assert "private" not in out and "case-" not in out
