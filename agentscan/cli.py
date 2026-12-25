"""Command-line entry point: agentscan [PATH]"""
import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .claude_settings import is_settings_file, scan_claude_settings
from .registry import RULES
from .rules import scan_mcp_config, scan_text
from .sarif import to_sarif

INSTRUCTION_FILES = {
    "CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "GEMINI.md", "copilot-instructions.md",
    ".cursorrules", ".windsurfrules", ".clinerules",
}
MCP_FILES = {".mcp.json", "mcp.json", "claude_desktop_config.json"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__"}


def find_targets(root):
    root = Path(root)
    if root.is_file():
        yield root
        return
    for dirpath, dirnames, filenames in os.walk(root):
        # Prune in place so os.walk never descends into skipped directories.
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            p = Path(dirpath) / name
            if name in INSTRUCTION_FILES or name in MCP_FILES or is_settings_file(p):
                yield p


def scan_path(root):
    findings = []
    for p in find_targets(root):
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"agentscan: skipping {p}: {exc.strerror or exc}", file=sys.stderr)
            continue
        findings.extend(scan_file(p, text))
    return findings


def scan_file(path, text):
    """Scan one file's text, choosing checks from its name. The file need not exist on disk."""
    p = Path(path)
    if is_settings_file(p):
        fn = scan_claude_settings
    elif p.name in MCP_FILES:
        fn = scan_mcp_config
    else:
        fn = scan_text
    return fn(str(p), text)


SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3}


def exit_code(findings, fail_on):
    if fail_on == "never":
        return 0
    threshold = SEVERITY_RANK[fail_on]
    return 1 if any(SEVERITY_RANK[f.severity] >= threshold for f in findings) else 0


def render(findings, fmt, root):
    if fmt == "json":
        return json.dumps([f.__dict__ for f in findings], indent=2) + "\n"
    if fmt == "sarif":
        return json.dumps(to_sarif(findings, root), indent=2) + "\n"
    lines = []
    for f in findings:
        line = f"{f.path}:{f.line}:{f.column}: [{f.severity}] {f.rule_id} {f.rule}: {f.message}"
        lines.append(line + (f": {f.snippet}" if f.snippet else ""))
    lines.append(f"{len(findings)} finding(s)")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agentscan", description=__doc__)
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--version", action="version", version=f"agentscan {__version__}")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text", help="output format (default: text)")
    ap.add_argument("--json", action="store_const", const="json", dest="format", help="same as --format json")
    ap.add_argument("-o", "--output", help="write the report to this file instead of stdout")
    ap.add_argument("--fail-on", choices=["high", "medium", "low", "never"], default="high",
                    help="exit 1 when a finding at or above this severity exists (default: high)")
    ap.add_argument("--list-rules", action="store_true", help="print every rule and exit")
    args = ap.parse_args(argv)
    if args.list_rules:
        for r in RULES:
            print(f"{r.id}  {r.severity:<6}  {r.name:<24}  {r.description}")
        return 0
    findings = scan_path(args.path)
    report = render(findings, args.format, args.path)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"agentscan: {len(findings)} finding(s) written to {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(report)
    return exit_code(findings, args.fail_on)


if __name__ == "__main__":
    sys.exit(main())
