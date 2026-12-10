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
| `synthetic-200` | 200 generated repos (~100k files, mostly `node_modules`). Measures directory walking and rule cost. It is **not** a sample of real repositories; real-repo timings come from the study. |

## History

| Commit | Change | Repo p50 | Repo p95 |
|---|---|---|---|
| `7a023cd` | Before: `rglob` walks into `node_modules`, then filters | 2.57 ms | 3.52 ms |
| `3758a12` | After: `os.walk` prunes skipped dirs (+ later rules) | 0.13 ms | 0.17 ms |
