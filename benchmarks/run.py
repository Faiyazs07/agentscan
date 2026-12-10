"""Time agentscan on a corpus and append a receipt row to benchmarks/results.csv.

    python benchmarks/run.py CORPUS_DIR [--note TEXT] [--no-save]

Each subdirectory of CORPUS_DIR is scanned as one repository. The row records
the git commit of the agentscan code that was imported, so every number can be
traced to the exact code that produced it. A row is only saved when that code
has no uncommitted changes.
"""
import argparse
import csv
import hashlib
import platform
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import agentscan
from agentscan.cli import scan_path

RESULTS = Path(__file__).parent / "results.csv"
FIELDS = ["date_utc", "commit", "python", "machine", "corpus", "corpus_sha", "repos", "findings",
          "total_s", "repo_p50_ms", "repo_p95_ms", "repo_max_ms", "note"]


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def code_state():
    """Commit and dirtiness of the agentscan package actually imported."""
    pkg = Path(agentscan.__file__).resolve().parent
    commit = git("rev-parse", "--short=12", "HEAD", cwd=pkg)
    dirty = bool(git("status", "--porcelain", "--", ".", cwd=pkg))
    return commit, dirty


def corpus_sha(root):
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(root)).encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:12]


def percentile(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, round(q * (len(values) - 1)))]


def measure(repos, rounds):
    """Return per-repo median times (seconds) and the finding count."""
    per_repo = {r: [] for r in repos}
    findings = 0
    for _ in range(rounds):
        findings = 0
        for r in repos:
            t0 = time.perf_counter()
            findings += len(scan_path(r))
            per_repo[r].append(time.perf_counter() - t0)
    return [statistics.median(ts) for ts in per_repo.values()], findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corpus")
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--note", default="")
    ap.add_argument("--no-save", action="store_true")
    args = ap.parse_args(argv)

    root = Path(args.corpus)
    repos = sorted(p for p in root.iterdir() if p.is_dir())
    measure(repos[:5], 1)  # warm the filesystem cache
    times, findings = measure(repos, args.rounds)
    commit, dirty = code_state()
    row = {
        "date_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": commit,
        "python": platform.python_version(),
        "machine": f"{platform.system()}-{platform.machine()}",
        "corpus": root.name,
        "corpus_sha": corpus_sha(root),
        "repos": len(repos),
        "findings": findings,
        "total_s": f"{sum(times):.3f}",
        "repo_p50_ms": f"{percentile(times, 0.50) * 1000:.2f}",
        "repo_p95_ms": f"{percentile(times, 0.95) * 1000:.2f}",
        "repo_max_ms": f"{max(times) * 1000:.2f}",
        "note": args.note,
    }
    for k, v in row.items():
        print(f"{k:>12}: {v}")

    if args.no_save:
        return 0
    if dirty:
        print("not saved: agentscan has uncommitted changes, so the commit hash would not match", file=sys.stderr)
        return 1
    new = not RESULTS.exists()
    with RESULTS.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
    print(f"saved to {RESULTS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
