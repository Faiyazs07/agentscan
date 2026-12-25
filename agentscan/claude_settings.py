"""Checks for Claude Code settings files (.claude/settings.json, .claude/settings.local.json)."""
import json

from .rules import Finding, scan_text

SETTINGS_NAMES = {"settings.json", "settings.local.json"}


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
    return findings
