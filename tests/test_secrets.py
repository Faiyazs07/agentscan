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


def test_detects_stripe_live_key():
    assert rules_for("STRIPE=sk_live_" + "a1" * 12) == ["secret/stripe-live-key"]


def test_ignores_non_stripe_live_key():
    assert rules_for("STRIPE=sk_test_" + "a1" * 12) == []


def test_detects_google_api_key():
    assert rules_for("key=AIza" + "B" * 35) == ["secret/google-api-key"]


def test_ignores_non_google_api_key():
    assert rules_for("key=AIza" + "B" * 10) == []


def test_detects_huggingface_token():
    assert rules_for("HF_TOKEN=hf_" + "c" * 34) == ["secret/huggingface-token"]


def test_ignores_non_huggingface_token():
    assert rules_for("see hf_hub_download docs") == []


def test_detects_npm_token():
    assert rules_for("//registry.npmjs.org/:_authToken=npm_" + "d" * 36) == ["secret/npm-token"]


def test_ignores_non_npm_token():
    assert rules_for("run npm_config_cache") == []


def test_detects_fine_grained_github_pat():
    assert rules_for("GH=github_pat_" + "A" * 22 + "_" + "b" * 59) == ["secret/github-token"]


def test_ignores_documented_placeholders():
    examples = [
        "AKIAIOSFODNN7EXAMPLE",  # AWS documentation example key
        "OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxx",
        "OPENAI_API_KEY=sk-your_key_goes_here_123456",
        "token: ghp_" + "X" * 36,
    ]
    for text in examples:
        assert rules_for(text) == [], text
