from pathlib import Path

from agentscan.cli import scan_path

FIXTURES = Path(__file__).parent / "fixtures"


def test_vulnerable_fixture_triggers_expected_rules():
    rules = sorted({f.rule_id for f in scan_path(FIXTURES / "vulnerable")})
    assert rules == ["AS100", "AS102", "AS302", "AS303", "AS304", "AS401", "AS402"]


def test_clean_fixture_has_no_findings():
    assert scan_path(FIXTURES / "clean") == []
