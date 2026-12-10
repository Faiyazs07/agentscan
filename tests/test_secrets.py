"""One positive and one negative example per secret rule.

Tokens are assembled at runtime so no credential-shaped literal is committed.
"""
from agentscan.rules import scan_text


def rules_for(text):
    return [f.rule for f in scan_text("CLAUDE.md", text)]
