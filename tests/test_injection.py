from agentscan.rules import scan_text


def rules_for(text):
    return [f.rule for f in scan_text("CLAUDE.md", text)]
