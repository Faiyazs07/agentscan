"""Scan the fetched corpus and write the study results.

Committed (safe to publish):
  study/data/findings.csv  one row per finding; repositories replaced by a salted ID,
                           secret values masked
  study/data/summary.json  aggregate counts
Private (in the cache, never committed):
  findings_private.csv     real repo, path and line, for manual review and disclosure

    python study/scan.py [--cache DIR]
"""
import argparse
import csv
import hashlib
import hmac
import json
import secrets
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch import DEFAULT_CACHE, blob_path  # noqa: E402

from agentscan import __version__  # noqa: E402
from agentscan.cli import scan_file  # noqa: E402

DATA = Path(__file__).parent / "data"
PUBLIC_FIELDS = ["finding_id", "repo_id", "file_type", "rule_id", "rule", "severity", "line", "snippet"]
PRIVATE_FIELDS = ["finding_id", "repo", "path", "line", "column", "rule_id", "rule", "severity", "snippet",
                  "blob_sha"]


def file_type(path):
    name = Path(path).name
    if name in ("settings.json", "settings.local.json"):
        return ".claude/" + name
    return name


def salt(cache):
    p = cache / "salt.txt"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(secrets.token_hex(16))
    return p.read_text().strip().encode()


def anon(key, value):
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()[:12]


def is_secret_rule(rule):
    return rule.startswith("secret/") or rule == "mcp/inline-secret"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    ap.add_argument("--data", type=Path, default=DATA)
    args = ap.parse_args(argv)
    data = args.data
    key = salt(args.cache)
    corpus = list(csv.DictReader((data / "corpus.csv").open()))

    public, private = [], []
    repos, scanned_repos, flagged_repos = set(), set(), set()
    files_scanned = missing = 0
    t0 = time.perf_counter()
    for row in corpus:
        repos.add(row["repo"])
        blob = blob_path(args.cache, row["blob_sha"])
        if not blob.exists():
            missing += 1
            continue
        text = blob.read_bytes().decode("utf-8", errors="replace")
        files_scanned += 1
        scanned_repos.add(row["repo"])
        for f in scan_file(row["path"], text):
            fid = anon(key, f"{row['repo']}|{row['path']}|{f.line}|{f.column}|{f.rule_id}")
            flagged_repos.add(row["repo"])
            # Secret findings get no repo ID: other findings' snippets could be searched to find the repo.
            repo_id = "" if is_secret_rule(f.rule) else anon(key, row["repo"])
            public.append({"finding_id": fid, "repo_id": repo_id, "file_type": file_type(row["path"]),
                           "rule_id": f.rule_id, "rule": f.rule, "severity": f.severity, "line": f.line,
                           "snippet": f.snippet[:120]})
            private.append({"finding_id": fid, "repo": row["repo"], "path": row["path"], "line": f.line,
                            "column": f.column, "rule_id": f.rule_id, "rule": f.rule, "severity": f.severity,
                            "snippet": f.snippet[:120], "blob_sha": row["blob_sha"]})
    elapsed = time.perf_counter() - t0

    dupes = len(public) - len({r["finding_id"] for r in public})
    if dupes:
        sys.exit(f"{dupes} findings share an ID (same file, line, column and rule); fix locations before publishing")
    public.sort(key=lambda r: r["finding_id"])
    private.sort(key=lambda r: r["finding_id"])
    with (data / "findings.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=PUBLIC_FIELDS)
        w.writeheader()
        w.writerows(public)
    with (args.cache / "findings_private.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=PRIVATE_FIELDS)
        w.writeheader()
        w.writerows(private)

    rule_repo_pairs = {(r["rule_id"], r["repo"]) for r in private}
    summary = {
        "agentscan_version": __version__,
        "repos_in_corpus": len(repos),
        "repos_scanned": len(scanned_repos),
        "files_in_corpus": len(corpus),
        "files_scanned": files_scanned,
        "files_missing": missing,
        "findings": len(public),
        "repos_with_findings": len(flagged_repos),
        "by_rule": dict(sorted(Counter(r["rule_id"] + " " + r["rule"] for r in public).items())),
        "by_severity": dict(sorted(Counter(r["severity"] for r in public).items())),
        "by_file_type": dict(sorted(Counter(r["file_type"] for r in public).items())),
        "repos_by_rule": dict(sorted(Counter(rid for rid, _ in rule_repo_pairs).items())),
        "scan_seconds_all_files": round(elapsed, 3),
    }
    (data / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
