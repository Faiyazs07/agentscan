"""Command-line entry point: agentscan [PATH]"""
import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .rules import scan_mcp_config, scan_text

INSTRUCTION_FILES = {"CLAUDE.md", "AGENTS.md", ".cursorrules", "GEMINI.md", "copilot-instructions.md"}
MCP_FILES = {".mcp.json", "mcp.json"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__"}


def find_targets(root):
    root = Path(root)
    if root.is_file():
        yield root
        return
    for p in root.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_file() and (p.name in INSTRUCTION_FILES or p.name in MCP_FILES):
            yield p


def scan_path(root):
    findings = []
    for p in find_targets(root):
        text = p.read_text(encoding="utf-8", errors="replace")
        fn = scan_mcp_config if p.name in MCP_FILES else scan_text
        findings.extend(fn(str(p), text))
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agentscan", description=__doc__)
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--version", action="version", version=f"agentscan {__version__}")
    ap.add_argument("--json", action="store_true", help="print findings as JSON")
    args = ap.parse_args(argv)
    findings = scan_path(args.path)
    if args.json:
        print(json.dumps([f.__dict__ for f in findings], indent=2))
    else:
        for f in findings:
            print(f"{f.path}:{f.line}: [{f.severity}] {f.rule}: {f.message}")
        print(f"{len(findings)} finding(s)")
    return 1 if any(f.severity == "high" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
