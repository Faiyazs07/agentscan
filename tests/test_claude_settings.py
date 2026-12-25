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
