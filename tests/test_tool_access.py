import json

from agentscan.rules import scan_mcp_config


def mcp_rules(servers, key="mcpServers"):
    return [f.rule for f in scan_mcp_config(".mcp.json", json.dumps({key: servers}, indent=2))]


def test_flags_unpinned_npx_package():
    assert mcp_rules({"fs": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem"]}}) \
        == ["mcp/unpinned-package"]


def test_flags_unpinned_unscoped_npx_package():
    assert mcp_rules({"x": {"command": "npx", "args": ["--yes", "some-mcp-server", "--port", "3"]}}) \
        == ["mcp/unpinned-package"]


def test_pinned_npx_package_is_fine():
    pinned = "@modelcontextprotocol/server-filesystem@2025.1.14"
    assert mcp_rules({"fs": {"command": "npx", "args": ["-y", pinned]}}) == []
    assert mcp_rules({"x": {"command": "npx", "args": ["-y", "some-mcp-server@1.2.3"]}}) == []


def test_non_npx_commands_are_not_checked_for_pinning():
    assert mcp_rules({"x": {"command": "node", "args": ["server.js"]}}) == []


def test_latest_and_next_tags_count_as_unpinned():
    for spec in ["some-mcp-server@latest", "@scope/server@next", "server@*"]:
        assert mcp_rules({"x": {"command": "npx", "args": ["-y", spec]}}) == ["mcp/unpinned-package"], spec
