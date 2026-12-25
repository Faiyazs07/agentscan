"""The README may only quote study numbers that match the committed data."""
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
README = (ROOT / "README.md").read_text()
SUMMARY = json.loads((ROOT / "study" / "data" / "summary.json").read_text())

ROWS = {  # README table label -> rule ID
    "MCP server runs an unpinned `npx` package": "AS302",
    "HTML comment, hidden when rendered, addressed to an agent": "AS102",
    "`.claude/settings.json` allows any shell command": "AS401",
    "Hidden Unicode characters": "AS101",
    "Download piped into a shell": "AS200",
    "MCP server env var holds a literal secret": "AS300",
    "Classic prompt-injection phrasing": "AS100",
    "Auto-approve every project MCP server": "AS403",
    "`bypassPermissions` committed": "AS402",
}


def _findings(rule_id):
    return next(v for k, v in SUMMARY["by_rule"].items() if k.startswith(rule_id + " "))


def test_headline_numbers_match_summary():
    assert f"{SUMMARY['repos_scanned']:,} public repositories" in README
    assert f"{SUMMARY['files_scanned']:,} files" in README
    assert f"{SUMMARY['findings']} findings in {SUMMARY['repos_with_findings']} repositories" in README


def test_rule_table_matches_summary():
    for label, rid in ROWS.items():
        row = f"| {label} | {_findings(rid)} | {SUMMARY['repos_by_rule'][rid]} |"
        assert row in README, row
