# Benchmarks

Every performance number this project quotes comes from a row in
[`results.csv`](results.csv). Each row records the git commit of the code that
was measured, so anyone can check it out and re-run it.

## Reproduce a row

```bash
python benchmarks/make_corpus.py /tmp/synthetic-200 --repos 200 --seed 0
git checkout <commit from the row>
PYTHONPATH=. python -S benchmarks/run.py /tmp/synthetic-200 --no-save
```

`corpus_sha` in the row must match the corpus you generated; if it does not,
you are not measuring the same input. Absolute times depend on the machine;
compare rows that share `machine` and `python`.

## Rules for adding a row

- The runner refuses to save if the measured code has uncommitted changes.
- Commit the new row on its own, with the before/after numbers in the message.
- Never edit or delete an existing row. A wrong row gets a new row with a note.

## Corpora

| Name | What it is |
|---|---|
| `real-100` | Full shallow clones of 100 corpus repositories chosen by `study/timing.py` (seed 7), median 402 files, largest 15,152. Per-repo commits are in `study/data/timing.csv`. |
| `synthetic-200` | 200 generated repos (~100k files, mostly `node_modules`). Measures directory walking and rule cost. It is **not** a sample of real repositories; real-repo timings come from the study. |

## History

| Commit | Change | Repo p50 | Repo p95 |
|---|---|---|---|
| `7a023cd` | Before: `rglob` walks into `node_modules`, then filters | 2.57 ms | 3.52 ms |
| `3758a12` | After: `os.walk` prunes skipped dirs (+ later rules) | 0.13 ms | 0.17 ms |
| `5203621` | Real repositories (`real-100`), in-process scan | 4.60 ms | 50.01 ms (max 101.46 ms) |

End-to-end CLI time (Python start-up included) on the largest repository in
`real-100`, DataDog/dd-trace-dotnet at `fd0777d` (15,152 files): 0.143–0.151 s
over three runs, measured with `date` around `agentscan <dir> --fail-on never`.
