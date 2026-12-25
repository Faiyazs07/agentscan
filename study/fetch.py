"""Download the exact file versions listed in study/data/corpus.csv.

Files go to a private cache outside the repository (default ~/.cache/agentscan-study/files),
never into git: they are other people's files and may contain live secrets.

    python study/fetch.py [--cache DIR] [--workers 8]
"""
import argparse
import base64
import csv
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CORPUS = Path(__file__).parent / "data" / "corpus.csv"
DEFAULT_CACHE = Path.home() / ".cache" / "agentscan-study"
MAX_BYTES = 1_000_000


def blob_path(cache, sha):
    return cache / "files" / sha[:2] / sha


def fetch(row, cache):
    dest = blob_path(cache, row["blob_sha"])
    if dest.exists():
        return "cached"
    r = subprocess.run(["gh", "api", f"repos/{row['repo']}/git/blobs/{row['blob_sha']}"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return "error"
    blob = json.loads(r.stdout)
    if blob.get("size", 0) > MAX_BYTES or blob.get("encoding") != "base64":
        return "skipped"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(base64.b64decode(blob["content"]))
    return "fetched"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args(argv)
    rows = list(csv.DictReader(CORPUS.open()))
    counts = {}
    with ThreadPoolExecutor(args.workers) as pool:
        for i, status in enumerate(pool.map(lambda r: fetch(r, args.cache), rows), 1):
            counts[status] = counts.get(status, 0) + 1
            if i % 200 == 0:
                print(f"{i}/{len(rows)} {counts}", file=sys.stderr)
    print(f"done: {counts}")


if __name__ == "__main__":
    main()
