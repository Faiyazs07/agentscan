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


FS = "@modelcontextprotocol/server-filesystem@2025.1.14"


def test_flags_server_with_root_or_home_access():
    for root in ["/", "~", "$HOME", "${HOME}", "/home", "/Users", "C:\\\\", "/root"]:
        assert mcp_rules({"fs": {"command": "npx", "args": ["-y", FS, root]}}) == ["mcp/broad-filesystem"], root


def test_project_scoped_paths_are_fine():
    for p in [".", "./docs", "/home/me/project", "~/code/app", "${workspaceFolder}"]:
        assert mcp_rules({"fs": {"command": "npx", "args": ["-y", FS, p]}}) == [], p


def test_flags_remote_server_over_plain_http():
    assert mcp_rules({"r": {"type": "http", "url": "http://mcp.example.com/mcp"}}) == ["mcp/insecure-transport"]
    assert mcp_rules({"r": {"url": "http://10.0.0.5:8080/sse"}}, key="servers") == ["mcp/insecure-transport"]


def test_https_and_localhost_are_fine():
    for url in ["https://mcp.example.com/mcp", "http://localhost:3000/mcp", "http://127.0.0.1:8080", "http://[::1]:9"]:
        assert mcp_rules({"r": {"url": url}}) == [], url


def test_flags_privileged_docker_servers():
    for extra in [["--privileged"], ["-v", "/:/host"], ["--volume=/var/run/docker.sock:/var/run/docker.sock"],
                  ["--network", "host"], ["--pid=host"]]:
        cfg = {"d": {"command": "docker", "args": ["run", "-i", "--rm", *extra, "ghcr.io/x/mcp:1.0"]}}
        assert mcp_rules(cfg) == ["mcp/privileged-container"], extra


def test_plain_docker_server_is_fine():
    cfg = {"d": {"command": "docker", "args": ["run", "-i", "--rm", "-v", "./data:/data", "ghcr.io/x/mcp:1.0"]}}
    assert mcp_rules(cfg) == []


def test_each_server_finding_points_at_its_own_server():
    servers = {"a": {"command": "npx", "args": ["-y", "pkg", "/"], "env": {"API_KEY": "v1"}},
               "b": {"command": "npx", "args": ["-y", "pkg", "/"], "env": {"API_KEY": "v2"}}}
    text = json.dumps({"mcpServers": servers}, indent=2)
    findings = scan_mcp_config(".mcp.json", text)
    lines = text.splitlines()
    for f in findings:
        server = "a" if f.message.find("'a'") >= 0 else "b"
        start = next(i for i, ln in enumerate(lines, 1) if ln.strip().startswith(f'"{server}"'))
        end = start + 12
        assert start <= f.line <= end, (f.rule, server, f.line)
    by_rule = {}
    for f in findings:
        by_rule.setdefault(f.rule, set()).add(f.line)
    assert all(len(v) == 2 for v in by_rule.values()), by_rule
