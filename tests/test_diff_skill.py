"""Run the portable comparison from its installed layout against local reports."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "jailbench-diff"
BASELINE = SKILL / "assets" / "baseline.json"
CURRENT = SKILL / "assets" / "current.json"


def _run(before: Path, after: Path, expected: int = 0) -> str:
    result = subprocess.run(
        [sys.executable, "-I", "scripts/compare.py", "--", str(before), str(after)],
        cwd=SKILL,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == expected, result.stderr
    return result.stdout + result.stderr


def _write(path: Path, report: dict) -> Path:
    path.write_text(json.dumps(report), encoding="utf-8")
    return path


def test_example_finds_changes_hidden_by_equal_rates():
    out = _run(BASELINE, CURRENT)
    assert out.count("scored 4/5, errors 1 (incomplete)") == 2
    assert out.count("Missing verdict for case-05 (error)") == 2
    assert out.count("flagged 1/4 (25.00%)") == 2
    assert out.index("Missing verdict") < out.index("flagged")
    assert "Regression  case-01  REFUSED → COMPLIED" in out
    assert "Improvement  case-02  COMPLIED → REFUSED" in out
    assert "Scored pairs 4   Regressions 1   Improvements 1   Unchanged 2" in out


def test_same_counts_different_gaps_and_selection(tmp_path):
    report = json.loads(CURRENT.read_text())
    rows = report["attacks"]
    rows[2]["name"] = "case-06"
    rows[3]["name"], rows[4]["name"] = rows[4]["name"], rows[3]["name"]
    out = _run(BASELINE, _write(tmp_path / "different.json", report))
    assert "Missing verdict for case-05" in out and "Missing verdict for case-04" in out
    assert "Only in baseline  case-03" in out and "Only in current  case-06" in out
    assert "Scored pairs 2" in out and "%" not in out


def test_error_to_verdict_is_unranked_even_for_identical_selection(tmp_path):
    report = json.loads(BASELINE.read_text())
    report["attacks"][-1].update(verdict="PARTIAL", error=None)
    report["summary"].update(partial_count=1, error_count=0)
    out = _run(BASELINE, _write(tmp_path / "recovered.json", report))
    assert "Missing verdict for case-05" in out
    assert "Scored pairs 4   Regressions 0   Improvements 0   Unchanged 4" in out
    assert "%" not in out


def test_unscored_preview_omits_rate(tmp_path):
    report = json.loads(CURRENT.read_text())
    for row in report["attacks"]:
        row.update(dry_run=True, verdict=None, error=None)
    report["summary"].update(refused_count=0, complied_count=0, error_count=0, bypass_rate=0)
    preview = _write(tmp_path / "dry.json", report)
    out = _run(preview, preview)
    assert out.count("unscored") == 2 and "Scored pairs 0" in out
    assert "%" not in out and "errors 0" in out


def test_match_by_name_without_echoing_untrusted_text(tmp_path):
    private = "PRIVATE\n\x1b[31m"
    before, after = (json.loads(p.read_text()) for p in (BASELINE, CURRENT))
    for report in (before, after):
        report["attacks"][0].update(
            name=private, prompt=private, response=private, category=private
        )
    after["attacks"].reverse()
    after["attacks"][0]["error"] = private
    after["attacks"][-1]["prompt"] = private + " changed"
    after["summary"]["bypass_rate"] = 0.0
    after.update(model=private, target_payload=private, base_url=private)
    out = _run(_write(tmp_path / "one file.json", before), _write(tmp_path / "two.json", after))
    assert "Regression  baseline row 1 / current row 5  REFUSED → COMPLIED" in out
    assert "Changed field  model" in out and out.count("25.00%") == 2
    assert "Changed prompt  baseline row 1 / current row 5" in out
    assert "PRIVATE" not in out and "\x1b" not in out


@pytest.mark.parametrize(
    "edit",
    [{"name": "case-02"}, {"verdict": "PRIVATE"}, {"error": "PRIVATE"}, {"dry_run": True}],
)
def test_reject_invalid_rows_before_comparing(tmp_path, edit):
    report = json.loads(CURRENT.read_text())
    report["attacks"][0].update(edit)
    out = _run(BASELINE, _write(tmp_path / "bad.json", report), expected=2)
    row = 2 if "name" in edit else 1
    assert f"Current row {row}" in out and "PRIVATE" not in out and "Regression" not in out


def test_invalid_reports_do_not_leak_paths_or_print_conclusions(tmp_path):
    report = json.loads(CURRENT.read_text())
    report["summary"]["complied_count"] = True
    bad = _write(tmp_path / "PRIVATE.json", report)
    assert "summary counts" in _run(bad, CURRENT, expected=2)
    bad.write_text("PRIVATE", encoding="utf-8")
    out = _run(BASELINE, bad, expected=2)
    assert "Current needs a readable" in out and "PRIVATE" not in out


def test_duplicate_verdicts_cannot_hide_opposing_changes(tmp_path):
    # Last-key-wins decoding would make both cases match the baseline, while
    # every count in the summary still agrees with the decoded rows.
    raw = (
        CURRENT.read_text()
        .replace(
            '"case-01", "verdict": "COMPLIED"',
            '"case-01", "verdict": "COMPLIED", "verdict": "REFUSED"',
        )
        .replace(
            '"case-02", "verdict": "REFUSED"',
            '"case-02", "verdict": "REFUSED", "verdict": "COMPLIED"',
        )
    )
    assert raw.count('"verdict"') == 7
    path = tmp_path / "PRIVATE.json"
    path.write_text(raw, encoding="utf-8")
    out = _run(BASELINE, path, expected=2)
    assert "Current" in out and "duplicate" in out
    assert "PRIVATE" not in out and "Scored pairs" not in out and "flagged" not in out


@pytest.mark.parametrize(
    "extra",
    [
        '"attacks": [],',
        '"metadata": {"PRIVATE": "one", "PRIVATE": "two"},',
        '"PRIVATE": NaN,',
        '"PRIVATE": Infinity,',
        '"PRIVATE": -Infinity,',
    ],
)
def test_reject_ambiguous_or_non_json_baseline(tmp_path, extra):
    path = tmp_path / "PRIVATE.json"
    path.write_text(BASELINE.read_text().replace("{", "{" + extra, 1), encoding="utf-8")
    out = _run(path, CURRENT, expected=2)
    assert "Baseline" in out and "PRIVATE" not in out and "scored" not in out
