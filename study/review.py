"""Label the review sample interactively. Run it yourself; labels are your judgement.

Shows each sampled finding in context from the private cache (secret values masked
on screen), asks tp / fp / skip, and appends to study/data/labels.csv. Safe to stop
and resume: findings that already have a label are not asked again.

    python study/review.py [--cache DIR]

See study/REVIEW_GUIDE.md for what counts as tp and fp.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch import DEFAULT_CACHE, blob_path  # noqa: E402

from agentscan.mask import mask_secret  # noqa: E402
from agentscan.rules import SECRET_ENV_NAME, SECRET_PATTERNS  # noqa: E402

DATA = Path(__file__).parent / "data"
CONTEXT = 4


# "SOME_TOKEN": "value" or SOME_TOKEN=value: literal values with no known key format.
KEY_VALUE = re.compile(r'(?P<key>"?[A-Za-z0-9_.-]+"?\s*[:=]\s*"?)(?P<value>[^"\s,}]+)')


def mask_line(line):
    for pat in SECRET_PATTERNS.values():
        line = pat.sub(lambda m: mask_secret(m.group(0)), line)

    def _mask_kv(m):
        if SECRET_ENV_NAME.search(m.group("key")) and not m.group("value").startswith("${"):
            return m.group("key") + mask_secret(m.group("value"))
        return m.group(0)
    return KEY_VALUE.sub(_mask_kv, line)


def show(row, cache):
    text = blob_path(cache, row["blob_sha"]).read_bytes().decode("utf-8", errors="replace").splitlines()
    n = int(row["line"])
    print(f"\n{row['repo']}/{row['path']}:{n}  [{row['severity']}] {row['rule_id']} {row['rule']}")
    print(f"  snippet: {row['snippet']}")
    for i in range(max(1, n - CONTEXT), min(len(text), n + CONTEXT) + 1):
        marker = ">>" if i == n else "  "
        print(f"{marker}{i:5d} | {mask_line(text[i - 1])[:160]}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    args = ap.parse_args(argv)
    private = {r["finding_id"]: r for r in csv.DictReader((args.cache / "findings_private.csv").open())}
    sample = [r["finding_id"] for r in csv.DictReader((DATA / "review_sample.csv").open())]
    labels_path = DATA / "labels.csv"
    done = set()
    if labels_path.exists():
        done = {r["finding_id"] for r in csv.DictReader(labels_path.open())}
    else:
        labels_path.write_text("finding_id,label,note\n")
    todo = [fid for fid in sample if fid not in done]
    print(f"{len(done)} labelled, {len(todo)} to go. Keys: t = true positive, f = false positive, s = skip, q = quit")
    with labels_path.open("a", newline="") as fh:
        w = csv.writer(fh)
        for k, fid in enumerate(todo, 1):
            show(private[fid], args.cache)
            while (ans := input(f"[{k}/{len(todo)}] t/f/s/q? ").strip().lower()) not in ("t", "f", "s", "q"):
                pass
            if ans == "q":
                break
            note = input("  note (optional, never paste a secret): ").strip() if ans in ("f", "s") else ""
            w.writerow([fid, {"t": "tp", "f": "fp", "s": "skip"}[ans], note])
            fh.flush()


if __name__ == "__main__":
    main()
