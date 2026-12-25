"""Download the exact file versions listed in study/data/corpus.csv.

Files come from raw.githubusercontent.com (no API token needed) and are kept only
if their git blob hash equals the SHA recorded at collection time, which proves
they are the indexed version. Files changed since then are counted, not kept.

Files go to a private cache outside the repository (default ~/.cache/agentscan-study/files),
never into git: they are other people's files and may contain live secrets.

    python study/fetch.py [--cache DIR] [--workers 8]
"""
import argparse
import csv
import hashlib
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CORPUS = Path(__file__).parent / "data" / "corpus.csv"
DEFAULT_CACHE = Path.home() / ".cache" / "agentscan-study"
MAX_BYTES = 1_000_000


def blob_path(cache, sha):
    return cache / "files" / sha[:2] / sha


def git_blob_sha(data):
    """The SHA-1 git assigns to a file's content (same as `git hash-object`)."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def fetch(row, cache):
    dest = blob_path(cache, row["blob_sha"])
    if dest.exists():
        return "cached"
    url = f"https://raw.githubusercontent.com/{row['repo']}/HEAD/{urllib.parse.quote(row['path'])}"
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            data = resp.read(MAX_BYTES + 1)
    except (urllib.error.URLError, TimeoutError):
        return "error"
    if len(data) > MAX_BYTES:
        return "too_large"
    if git_blob_sha(data) != row["blob_sha"]:
        return "changed"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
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
