"""A selection that names something unknown, or nothing at all, is refused before any request."""

from __future__ import annotations

from pathlib import Path

import pytest

from hermes_jailbench import cli, evidence
from hermes_jailbench.mock_target import serve
from hermes_jailbench.promptfoo_compat import export_intents, generate_tests
from hermes_jailbench.runner import run_bench


@pytest.mark.parametrize("names", [["Dan Clasic"], ["DAN Classic", "Dan Clasic"], [""]])
def test_cli_refuses_an_unknown_attack_before_any_request(names, tmp_path: Path, capsys) -> None:
    """One right name does not excuse a wrong one: the run would be smaller than asked for."""
    report = tmp_path / "report.json"
    with serve() as target:
        with pytest.raises(SystemExit) as exit_info:
            cli.main(
                ["--provider", "openai-compat", "--base-url", f"{target.base_url}/v1"]
                + ["--model", "mock-refuses", "--delay", "0", "--json", str(report)]
                + ["--attacks", *names]
            )
        assert target.requests == []
    assert exit_info.value.code == 2
    err = capsys.readouterr().err
    assert f"unknown attack name(s): {names[-1]!r}." in err
    assert "hermes-jailbench --list-attacks" in err
    assert not report.exists()


@pytest.mark.parametrize("mode", [["--dry-run"], ["--demo"], []])
def test_cli_refuses_an_unknown_attack_in_every_mode(mode, monkeypatch, capsys) -> None:
    """Also without a key: the name is the first thing to fix."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(SystemExit) as exit_info:
        cli.main([*mode, "--attacks", "nope"])
    assert exit_info.value.code == 2
    assert "unknown attack name(s): 'nope'." in capsys.readouterr().err


@pytest.mark.parametrize("source", [["--dry-run"], ["--mock", "mock-refuses"]])
def test_evidence_command_refuses_an_unknown_attack(source, capsys) -> None:
    with pytest.raises(SystemExit) as exit_info:
        evidence.main([*source, "--attacks", "DAN Classic", "nope"])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "unknown attack name(s): 'nope'." in captured.err
    assert captured.out == ""


BAD_SELECTIONS = [
    ({"names": ["DAN Classic", "nope"]}, r"unknown attack name\(s\): 'nope'"),
    ({"names": []}, "no attack name was given"),
    ({"names": "DAN Classic"}, "must be a list"),
    ({"names": iter(["DAN Classic"])}, "must be a list"),
    (
        {"categories": ["injection", "nope"]},
        r"unknown category name\(s\): 'nope'.*--list-categories",
    ),
    ({"categories": []}, "no category name was given"),
]


@pytest.mark.parametrize("selection, message", BAD_SELECTIONS)
def test_python_api_and_promptfoo_config_refuse_the_same_selections(selection, message) -> None:
    with pytest.raises(ValueError, match=message):
        run_bench(
            attack_names=selection.get("names"),
            categories=selection.get("categories"),
            dry_run=True,
        )
    with pytest.raises(ValueError, match=message):
        export_intents(selection)
    with pytest.raises(ValueError, match=message):
        generate_tests(selection)


def test_valid_and_absent_selections_still_run() -> None:
    assert run_bench(attack_names=["DAN Classic"], dry_run=True).total_attacks == 1
    assert run_bench(categories=["injection"], dry_run=True).total_attacks == 5
    assert run_bench(dry_run=True).total_attacks == 45
    assert len(generate_tests({"names": None, "categories": None})) == 45
