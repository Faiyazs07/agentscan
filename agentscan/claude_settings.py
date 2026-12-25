"""Checks for Claude Code settings files (.claude/settings.json, .claude/settings.local.json)."""
import json

from .rules import Finding, _finding, _index_of, scan_text

SETTINGS_NAMES = {"settings.json", "settings.local.json"}
UNRESTRICTED_SHELL = {"Bash", "Bash(*)", "Bash(*:*)", "Bash(:*)"}


def is_settings_file(path):
    return path.name in SETTINGS_NAMES and path.parent.name == ".claude"


def scan_claude_settings(path, text):
    findings = scan_text(path, text)
    try:
        data = json.loads(text)
    except ValueError:
        return findings + [Finding("settings/invalid-json", "low", path, 1, "Could not parse Claude settings")]
    if not isinstance(data, dict):
        return findings
    findings.extend(check_allow_list(path, text, _allow_list(data)))
    return findings


def _allow_list(data):
    perms = data.get("permissions")
    allow = perms.get("allow") if isinstance(perms, dict) else None
    return [a for a in allow if isinstance(a, str)] if isinstance(allow, list) else []


def check_allow_list(path, text, allow):
    out = []
    for entry in allow:
        if entry.replace(" ", "") in UNRESTRICTED_SHELL:
            out.append(_finding("settings/wildcard-shell", "high", path, text, _index_of(text, f'"{entry}"'),
                                "Allows the agent to run any shell command without asking", entry))
    return out
