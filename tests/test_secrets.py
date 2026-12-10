"""One positive and one negative example per secret rule.

Tokens are assembled at runtime so no credential-shaped literal is committed.
"""
from agentscan.rules import scan_text


def rules_for(text):
    return [f.rule for f in scan_text("CLAUDE.md", text)]


def test_detects_slack_token():
    assert rules_for("token: xoxb-" + "1" * 12 + "-" + "a" * 24) == ["secret/slack-token"]


def test_ignores_non_slack_token():
    assert rules_for("use xoxb-short") == []
