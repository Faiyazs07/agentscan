import json

from agentscan.claude_settings import scan_claude_settings
from agentscan.cli import find_targets, scan_path


def settings_rules(data):
    return [f.rule for f in scan_claude_settings(".claude/settings.json", json.dumps(data, indent=2))]


def test_settings_files_found_only_under_dot_claude(tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text("{}")
    (tmp_path / ".claude" / "settings.local.json").write_text("{}")
    (tmp_path / "settings.json").write_text("{}")  # unrelated app settings
    found = sorted(str(p.relative_to(tmp_path)) for p in find_targets(tmp_path))
    assert found == [".claude/settings.json", ".claude/settings.local.json"]


def test_invalid_settings_json_is_reported(tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text("{not json")
    assert [f.rule for f in scan_path(tmp_path)] == ["settings/invalid-json"]


def test_empty_settings_are_clean():
    assert settings_rules({}) == []


def test_flags_unrestricted_shell_permission():
    for rule in ["Bash", "Bash(*)", "Bash(*:*)", "Bash(:*)"]:
        assert settings_rules({"permissions": {"allow": [rule]}}) == ["settings/wildcard-shell"], rule


def test_scoped_shell_permissions_are_fine():
    assert settings_rules({"permissions": {"allow": ["Bash(npm run test:*)", "Bash(git status)", "Read"]}}) == []


def test_deny_list_is_not_flagged():
    assert settings_rules({"permissions": {"deny": ["Bash(*)"]}}) == []


def test_flags_interpreter_wildcards_equivalent_to_any_command():
    for rule in ["Bash(bash:*)", "Bash(sh:*)", "Bash(python:*)", "Bash(python3:*)", "Bash(node:*)",
                 "Bash(sudo:*)", "Bash(eval:*)", "Bash(xargs:*)", "Bash(env:*)"]:
        assert settings_rules({"permissions": {"allow": [rule]}}) == ["settings/wildcard-shell"], rule


def test_specific_interpreter_scripts_are_fine():
    assert settings_rules({"permissions": {"allow": ["Bash(python scripts/check.py)", "Bash(node build.js)"]}}) == []


def test_flags_bypass_permissions_mode():
    assert settings_rules({"permissions": {"defaultMode": "bypassPermissions"}}) == ["settings/bypass-permissions"]


def test_other_modes_are_fine():
    for mode in ["default", "acceptEdits", "plan"]:
        assert settings_rules({"permissions": {"defaultMode": mode}}) == [], mode


def test_flags_auto_enabled_project_mcp_servers():
    assert settings_rules({"enableAllProjectMcpServers": True}) == ["settings/auto-enable-mcp"]


def test_explicit_server_list_is_fine():
    assert settings_rules({"enableAllProjectMcpServers": False, "enabledMcpjsonServers": ["github"]}) == []
