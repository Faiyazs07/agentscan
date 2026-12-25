"""Draw the manual-review sample: a simple random sample of findings, with a fixed seed.

A simple random sample makes the measured precision an unbiased estimate for all
findings. The sample lists finding IDs only, which are safe to publish.

    python study/sample.py [--n 100] [--seed 2026]
"""
import argparse
import csv
import random
from pathlib import Path

DATA = Path(__file__).parent / "data"


def draw(finding_ids, n, seed):
    ids = sorted(set(finding_ids))
    rng = random.Random(seed)
    return sorted(rng.sample(ids, min(n, len(ids))))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--data", type=Path, default=DATA)
    args = ap.parse_args(argv)
    findings = {r["finding_id"]: r for r in csv.DictReader((args.data / "findings.csv").open())}
    chosen = draw(findings, args.n, args.seed)
    with (args.data / "review_sample.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["finding_id", "rule_id", "rule", "severity"])
        w.writeheader()
        for fid in chosen:
            r = findings[fid]
            w.writerow({"finding_id": fid, "rule_id": r["rule_id"], "rule": r["rule"], "severity": r["severity"]})
    print(f"sampled {len(chosen)} of {len(findings)} findings (seed {args.seed})")


if __name__ == "__main__":
    main()
