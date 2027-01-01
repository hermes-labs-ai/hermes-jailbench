"""A selection that names something unknown is refused before any request."""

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
    ({"names": "DAN Classic"}, "must be a list"),
    ({"names": iter(["DAN Classic"])}, "must be a list"),
    (
        {"categories": ["injection", "nope"]},
        r"unknown category name\(s\): 'nope'.*--list-categories",
    ),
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


ABSENT = object()


@pytest.mark.parametrize("names", [ABSENT, None, [], ["DAN Classic"], ["nope"]])
@pytest.mark.parametrize("categories", [ABSENT, None, [], ["injection"], ["nope"]])
def test_every_combination_selects_what_0_2_2_selected_or_names_the_typo(names, categories) -> None:
    """An empty list leaves its filter unset; names win over categories."""
    bench = {"attack_names": names, "categories": categories}
    bench = {key: value for key, value in bench.items() if value is not ABSENT}
    config = {"names": names, "categories": categories}
    config = {key: value for key, value in config.items() if value is not ABSENT}

    if ["nope"] in (names, categories):
        for call in (
            lambda: run_bench(dry_run=True, **bench),
            lambda: generate_tests(config),
            lambda: export_intents(config),
        ):
            with pytest.raises(ValueError, match="unknown .* name"):
                call()
        return

    expected = 1 if names == ["DAN Classic"] else 5 if categories == ["injection"] else 45
    assert run_bench(dry_run=True, **bench).total_attacks == expected
    assert len(generate_tests(config)) == len(export_intents(config)) == expected
