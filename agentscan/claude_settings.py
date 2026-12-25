"""Checks for Claude Code settings files (.claude/settings.json, .claude/settings.local.json)."""
import json

from .rules import Finding, _finding, _index_of, scan_text

SETTINGS_NAMES = {"settings.json", "settings.local.json"}
UNRESTRICTED_SHELL = {"Bash", "Bash(*)", "Bash(*:*)", "Bash(:*)"}
# A wildcard on any of these programs can run arbitrary code, so it is as broad as Bash(*).
INTERPRETERS = {"bash", "sh", "zsh", "python", "python3", "node", "deno", "ruby", "perl", "php",
                "sudo", "eval", "exec", "xargs", "env", "npx", "uvx"}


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
    findings.extend(check_default_mode(path, text, data))
    if data.get("enableAllProjectMcpServers") is True:
        findings.append(_finding("settings/auto-enable-mcp", "medium", path, text,
                                 _index_of(text, "enableAllProjectMcpServers"),
                                 "Every MCP server in .mcp.json starts without approval, including ones added later",
                                 "enableAllProjectMcpServers: true"))
    return findings


def _allow_list(data):
    perms = data.get("permissions")
    allow = perms.get("allow") if isinstance(perms, dict) else None
    return [a for a in allow if isinstance(a, str)] if isinstance(allow, list) else []


def _is_unrestricted(entry):
    compact = entry.replace(" ", "")
    if compact in UNRESTRICTED_SHELL:
        return True
    if compact.startswith("Bash(") and compact.endswith(":*)"):
        return compact[len("Bash("):-len(":*)")] in INTERPRETERS
    return False


def check_default_mode(path, text, data):
    perms = data.get("permissions")
    if isinstance(perms, dict) and perms.get("defaultMode") == "bypassPermissions":
        return [_finding("settings/bypass-permissions", "high", path, text, _index_of(text, "bypassPermissions"),
                         "Every tool call runs without asking, for anyone who opens this repo", "bypassPermissions")]
    return []


def check_allow_list(path, text, allow):
    out = []
    for entry in allow:
        if _is_unrestricted(entry):
            out.append(_finding("settings/wildcard-shell", "high", path, text, _index_of(text, f'"{entry}"'),
                                "Allows the agent to run any shell command without asking", entry))
    return out
