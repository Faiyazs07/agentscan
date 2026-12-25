"""Compute precision from manual labels, with Wilson 95% confidence intervals.

Reads study/data/labels.csv (finding_id,label,note) where label is tp or fp, joins
it with study/data/findings.csv, and writes study/data/precision.json.

    python study/precision.py
"""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).parent / "data"
Z95 = 1.959963984540054


def wilson(successes, n, z=Z95):
    """Wilson score interval for a binomial proportion; better than p ± z·se for small n or p near 1."""
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def summarise(tp, fp):
    n = tp + fp
    lo, hi = wilson(tp, n)
    return {"n": n, "tp": tp, "fp": fp, "precision": round(tp / n, 4) if n else None,
            "ci95_low": round(lo, 4), "ci95_high": round(hi, 4)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=DATA)
    args = ap.parse_args(argv)
    findings = {r["finding_id"]: r for r in csv.DictReader((args.data / "findings.csv").open())}
    all_labels = list(csv.DictReader((args.data / "labels.csv").open()))
    labels = [r for r in all_labels if r["label"] in ("tp", "fp")]
    skipped = sum(1 for r in all_labels if r["label"] == "skip")
    overall = [0, 0]
    per_rule = defaultdict(lambda: [0, 0])
    for lab in labels:
        f = findings[lab["finding_id"]]
        i = 0 if lab["label"] == "tp" else 1
        overall[i] += 1
        per_rule[f"{f['rule_id']} {f['rule']}"][i] += 1
    result = {"overall": {**summarise(*overall), "skipped": skipped},
              "per_rule": {k: summarise(*v) for k, v in sorted(per_rule.items())}}
    (args.data / "precision.json").write_text(json.dumps(result, indent=2) + "\n")
    o = result["overall"]
    print(f"precision {o['precision']:.1%} ({o['tp']}/{o['n']}), "
          f"95% CI {o['ci95_low']:.1%}–{o['ci95_high']:.1%}, {skipped} skipped")


if __name__ == "__main__":
    main()
