# Study: agent instruction files in public repositories

Measures how often public repositories ship risky agent instructions or MCP
configs, and how precise agentscan's findings are. Every number in the project
README links back to a file in `data/` produced by these scripts.

| Step | Script | Output (committed) |
|---|---|---|
| 1. Collect repositories with agent files (GitHub code search) | `collect.py` | `data/corpus.csv` |
| 2. Fetch those exact file versions to a private cache | `fetch.py` | nothing (cache only) |
| 3. Scan and aggregate | `scan.py` | `data/findings.csv`, `data/summary.json` |
| 4. Draw a seeded random sample of 100 findings | `sample.py` | `data/review_sample.csv` |
| 5. Label the sample by hand, following [the guide](REVIEW_GUIDE.md) | `review.py` | `data/labels.csv` |
| 6. Precision with Wilson 95% intervals | `precision.py` | `data/precision.json` |
| 7. Time full scans of real cloned repositories | `timing.py` | `data/timing.csv`, a row in `benchmarks/results.csv` |

## Ethics and data handling

- Only public repositories, found through GitHub's own search.
- Fetched files stay in a private cache (`~/.cache/agentscan-study`) and are never committed.
- Committed findings replace each repository with a salted HMAC ID; secret values are masked.
  The salt and the real locations stay in the cache, for review and disclosure only.
- No credential is ever tried. Plausible live secrets are reported privately to the
  maintainer (see `SECURITY.md` once added); nothing identifying them is published.

## Reproduce

```bash
gh auth login
python study/collect.py --target-repos 1500   # or reuse the committed corpus.csv
python study/fetch.py
python study/scan.py
python study/sample.py
python study/review.py                        # manual
python study/precision.py
python study/timing.py --n 100
```

Search results change over time, so `corpus.csv` is the frozen snapshot the
reported numbers come from; steps 2–7 reproduce from it.
