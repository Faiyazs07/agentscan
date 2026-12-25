"""Collect public repositories that contain AI agent instruction files or MCP configs.

Uses GitHub code search through the `gh` CLI (run `gh auth login` first).
Writes study/data/corpus.csv: one row per (repo, path) with the blob SHA, so the
exact file version can be fetched again later. Only public metadata is stored.

    python study/collect.py --target-repos 1200

Code search returns at most 1,000 results per query, so queries are split by
file type and size and visited round-robin, one page at a time, until the
target number of distinct repositories is reached.
"""
import argparse
import csv
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agentscan.claude_settings import is_settings_file  # noqa: E402
from agentscan.cli import INSTRUCTION_FILES, MCP_FILES  # noqa: E402

OUT = Path(__file__).parent / "data" / "corpus.csv"
FILES = ["filename:CLAUDE.md", "filename:AGENTS.md", "filename:.mcp.json", "filename:.cursorrules",
         "filename:settings.json path:.claude", "filename:GEMINI.md", "filename:copilot-instructions.md"]
SIZES = ["size:0..400", "size:401..1500", "size:1501..5000", "size:>5000"]
FIELDS = ["repo", "path", "blob_sha", "query", "collected_utc"]


def scanned_by_agentscan(path):
    """Code search matches name prefixes (.mcp.json.bak); keep only files agentscan really scans."""
    p = PurePosixPath(path)
    return p.name in INSTRUCTION_FILES or p.name in MCP_FILES or is_settings_file(p)


def query_order():
    """Size-major order: every file type gets a page before any type gets a second one."""
    return [f"{f} {s}" for s in SIZES for f in FILES]


def search(query, page, retries=6):
    for attempt in range(retries):
        r = subprocess.run(["gh", "api", "-X", "GET", "search/code", "-f", f"q={query}",
                            "-f", "per_page=100", "-f", f"page={page}"], capture_output=True, text=True)
        if r.returncode == 0:
            return json.loads(r.stdout)
        if "rate limit" in r.stderr.lower() or "403" in r.stderr or "429" in r.stderr:
            wait = 60 * (attempt + 1)
            print(f"  rate limited, waiting {wait}s", file=sys.stderr)
            time.sleep(wait)
            continue
        if "422" in r.stderr:  # past the 1,000-result window
            return {"items": []}
        raise RuntimeError(r.stderr.strip())
    raise RuntimeError(f"gave up on {query!r} page {page}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target-repos", type=int, default=1200)
    ap.add_argument("--max-pages", type=int, default=10)
    ap.add_argument("--delay", type=float, default=6.5, help="seconds between searches (limit is 10/min)")
    args = ap.parse_args(argv)

    queries = query_order()
    rows, seen, repos = [], set(), set()
    exhausted = set()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for page in range(1, args.max_pages + 1):
        for q in queries:
            if q in exhausted or len(repos) >= args.target_repos:
                continue
            items = search(q, page).get("items", [])
            if len(items) < 100:
                exhausted.add(q)
            for it in items:
                if not scanned_by_agentscan(it["path"]):
                    continue
                repo = it["repository"]["full_name"]
                key = (repo, it["path"])
                if key in seen:
                    continue
                seen.add(key)
                repos.add(repo)
                rows.append({"repo": repo, "path": it["path"], "blob_sha": it["sha"], "query": q,
                             "collected_utc": now})
            print(f"page {page:2d} {q:<55} +{len(items):3d} items  repos={len(repos)}", file=sys.stderr)
            time.sleep(args.delay)
        if len(repos) >= args.target_repos or len(exhausted) == len(queries):
            break

    rows.sort(key=lambda r: (r["repo"].lower(), r["path"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} files from {len(repos)} repositories to {OUT}")


if __name__ == "__main__":
    main()
