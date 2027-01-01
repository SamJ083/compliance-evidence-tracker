"""Tests for the command-line entry point.

Each test writes its outputs to a temporary folder. main() overwrites
config.AS_OF_DATE, so an autouse fixture restores it after every test.
"""

from datetime import date

import pandas as pd
import pytest

from src import config
from src.main import main


@pytest.fixture(autouse=True)
def restore_as_of(monkeypatch):
    monkeypatch.setattr(config, "AS_OF_DATE", date(2026, 12, 20))


def _run(tmp_path, *args):
    return main([*args, "--output-dir", str(tmp_path)])


def test_default_run_succeeds_and_prints_counts(tmp_path, capsys):
    assert _run(tmp_path) == 0
    out = capsys.readouterr().out
    assert "Findings: 17 (High 8, Medium 9)" in out
    assert "Readiness: Ready 5, At Risk 2, Not Ready 5" in out


def test_default_run_writes_three_files(tmp_path):
    _run(tmp_path)
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names == ["control_readiness.csv", "findings.csv", "summary.md"]


def test_findings_csv_has_expected_columns_and_rows(tmp_path):
    _run(tmp_path)
    df = pd.read_csv(tmp_path / "findings.csv")
    assert list(df.columns) == [
        "finding_id", "control_id", "request_id", "check", "severity", "detail"]
    assert len(df) == 17


def test_readiness_csv_excludes_internal_columns(tmp_path):
    _run(tmp_path)
    df = pd.read_csv(tmp_path / "control_readiness.csv")
    assert "latest_csv_line" not in df.columns
    assert len(df) == 12
    row = df[df["control_id"] == "CTL-002"].iloc[0]
    assert row["linked_risk_ids"] == "RISK-004;RISK-010"


def test_summary_names_the_as_of_date_and_organisation(tmp_path):
    _run(tmp_path, "--as-of", "2027-01-20")
    text = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "As-of date: 2027-01-20" in text
    assert config.ORGANISATION in text


def test_as_of_override_changes_results(tmp_path, capsys):
    assert _run(tmp_path, "--as-of", "2027-01-20") == 0
    out = capsys.readouterr().out
    assert "As-of date: 2027-01-20" in out
    assert "Findings: 21 (High 12, Medium 9)" in out
    assert "Readiness: Ready 3, At Risk 1, Not Ready 8" in out


def test_all_evidence_expired_does_not_crash(tmp_path, capsys):
    assert _run(tmp_path, "--as-of", "2030-01-01") == 0
    assert "Readiness: Ready 0, At Risk 0, Not Ready 12" in capsys.readouterr().out


def test_missing_requests_file_returns_2(tmp_path, capsys):
    code = _run(tmp_path, "--requests", str(tmp_path / "nope.csv"))
    assert code == 2
    assert "Evidence request log not found" in capsys.readouterr().err


def test_missing_controls_file_returns_2(tmp_path, capsys):
    code = _run(tmp_path, "--controls", str(tmp_path / "nope.csv"))
    assert code == 2
    assert "Control master not found" in capsys.readouterr().err


def test_invalid_as_of_date_exits_with_argparse_error(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc:
        _run(tmp_path, "--as-of", "20-12-2026")
    assert exc.value.code == 2
    assert "expected YYYY-MM-DD" in capsys.readouterr().err


def test_clean_register_gives_zero_findings(tmp_path, capsys):
    controls = tmp_path / "controls.csv"
    requests = tmp_path / "requests.csv"
    controls.write_text(
        ",".join(config.CONTROL_REQUIRED_COLUMNS) + "\n"
        "CTL-001,Access review,Access Control,Tom Brennan,Quarterly,RISK-017\n",
        encoding="utf-8")
    requests.write_text(
        ",".join(config.REQUEST_REQUIRED_COLUMNS) + "\n"
        "REQ-001,CTL-001,Q3 2026,2026-10-15,2026-10-12,Approved,Kavita Rao,"
        "2026-10-18,2027-06-30,EVD-0001\n"
        "REQ-002,CTL-001,Q1 2027,2027-03-31,,,,,,\n",
        encoding="utf-8")
    out_dir = tmp_path / "out"

    code = main(["--controls", str(controls), "--requests", str(requests),
                 "--output-dir", str(out_dir)])

    assert code == 0
    assert "Findings: 0 (High 0, Medium 0)" in capsys.readouterr().out
    assert "No exceptions." in (out_dir / "summary.md").read_text(encoding="utf-8")