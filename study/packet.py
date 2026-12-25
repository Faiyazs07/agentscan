"""Write the review sample as a readable Markdown packet in study/private/ (git-ignored).

For reviewers without a terminal: each sampled finding with its context, secrets
masked. Labels go back into study/data/labels.csv (finding_id,label,note).

    python study/packet.py [--cache DIR]
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch import DEFAULT_CACHE, blob_path  # noqa: E402
from review import CONTEXT, mask_line  # noqa: E402

DATA = Path(__file__).parent / "data"
OUT = Path(__file__).parent / "private"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    args = ap.parse_args(argv)
    private = {r["finding_id"]: r for r in csv.DictReader((args.cache / "findings_private.csv").open())}
    sample = [r["finding_id"] for r in csv.DictReader((DATA / "review_sample.csv").open())]
    OUT.mkdir(exist_ok=True)
    out = ["# Review packet (private, do not commit or share)", "",
           "Label each item **tp** or **fp** (or **skip**) using study/REVIEW_GUIDE.md.", ""]
    for k, fid in enumerate(sample, 1):
        r = private[fid]
        lines = blob_path(args.cache, r["blob_sha"]).read_bytes().decode("utf-8", errors="replace").splitlines()
        n = int(r["line"])
        out += [f"## {k}. {r['rule_id']} {r['rule']} [{r['severity']}]", "",
                f"`{r['repo']}` — `{r['path']}` line {n} — finding `{fid}`", "", "```"]
        for i in range(max(1, n - CONTEXT), min(len(lines), n + CONTEXT) + 1):
            out.append(f"{'>>' if i == n else '  '}{i:5d} | {mask_line(lines[i - 1])[:160]}")
        out += ["```", ""]
    (OUT / "review_packet.md").write_text("\n".join(out) + "\n")
    shutil.copy(args.cache / "findings_private.csv", OUT / "findings_private.csv")
    shutil.copy(args.cache / "salt.txt", OUT / "salt.txt")
    print(f"wrote {OUT / 'review_packet.md'} ({len(sample)} findings)")


if __name__ == "__main__":
    main()
