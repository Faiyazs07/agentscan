"""Time full agentscan runs on real repositories from the corpus.

Shallow-clones a seeded random sample of corpus repositories one at a time, times
scan_path on the whole checkout (median of several rounds), records the exact
commit scanned, and deletes the clone. Writes study/data/timing.csv and appends a
receipt row to benchmarks/results.csv.

    python study/timing.py [--n 100] [--seed 7] [--workdir DIR]
"""
import argparse
import csv
import hashlib
import os
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "benchmarks"))
from run import FIELDS, RESULTS, code_state, percentile  # noqa: E402

from agentscan.cli import scan_path  # noqa: E402

DATA = Path(__file__).parent / "data"
TIMING_FIELDS = ["repo", "commit", "files", "findings", "scan_ms"]


def clone(repo, dest):
    r = subprocess.run(["git", "clone", "--quiet", "--depth", "1", f"https://github.com/{repo}.git", str(dest)],
                       capture_output=True, text=True, timeout=300,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if r.returncode != 0:
        return None
    return subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def time_scan(path, rounds):
    times, findings = [], 0
    for _ in range(rounds):
        t0 = time.perf_counter()
        findings = len(scan_path(path))
        times.append(time.perf_counter() - t0)
    return statistics.median(times), findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--workdir", type=Path, default=None)
    args = ap.parse_args(argv)

    commit, dirty = code_state()
    if dirty:
        sys.exit("agentscan has uncommitted changes; commit first so the receipt matches the code")
    repos = sorted({r["repo"] for r in csv.DictReader((DATA / "corpus.csv").open())})
    candidates = random.Random(args.seed).sample(repos, len(repos))  # seeded order; skip failures

    work = args.workdir or Path(tempfile.mkdtemp(prefix="agentscan-timing-"))
    rows = []
    for repo in candidates:
        if len(rows) >= args.n:
            break
        dest = work / "repo"
        shutil.rmtree(dest, ignore_errors=True)
        try:
            sha = clone(repo, dest)
        except subprocess.TimeoutExpired:
            sha = None
        if not sha:
            print(f"  skip {repo} (clone failed)", file=sys.stderr)
            continue
        files = sum(len(f) for _, _, f in os.walk(dest))
        seconds, findings = time_scan(dest, args.rounds)
        rows.append({"repo": repo, "commit": sha, "files": files, "findings": findings,
                     "scan_ms": f"{seconds * 1000:.2f}"})
        print(f"{len(rows):3d} {repo:<50} files={files:6d} {seconds * 1000:8.2f} ms", file=sys.stderr)
        shutil.rmtree(dest, ignore_errors=True)

    with (DATA / "timing.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=TIMING_FIELDS)
        w.writeheader()
        w.writerows(rows)

    secs = [float(r["scan_ms"]) / 1000 for r in rows]
    ident = "\n".join(f"{r['repo']}@{r['commit']}" for r in rows).encode()
    receipt = {
        "date_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "commit": commit, "python": sys.version.split()[0], "machine": f"{os.uname().sysname}-{os.uname().machine}",
        "corpus": f"real-{len(rows)}", "corpus_sha": hashlib.sha256(ident).hexdigest()[:12],
        "repos": len(rows), "findings": sum(int(r["findings"]) for r in rows),
        "total_s": f"{sum(secs):.3f}", "repo_p50_ms": f"{percentile(secs, 0.5) * 1000:.2f}",
        "repo_p95_ms": f"{percentile(secs, 0.95) * 1000:.2f}", "repo_max_ms": f"{max(secs) * 1000:.2f}",
        "note": f"full checkouts of corpus repos, seed {args.seed}, see study/data/timing.csv",
    }
    with RESULTS.open("a", newline="") as fh:
        csv.DictWriter(fh, fieldnames=FIELDS).writerow(receipt)
    for k, v in receipt.items():
        print(f"{k:>12}: {v}")


if __name__ == "__main__":
    main()
