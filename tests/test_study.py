import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "study"))
import scan  # noqa: E402
from fetch import blob_path  # noqa: E402


def _corpus(tmp_path, files):
    data, cache = tmp_path / "data", tmp_path / "cache"
    data.mkdir()
    with (data / "corpus.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["repo", "path", "blob_sha", "query", "collected_utc"])
        w.writeheader()
        for i, (repo, path, text) in enumerate(files):
            sha = f"{i:02d}" + "0" * 38
            if text is not None:
                b = blob_path(cache, sha)
                b.parent.mkdir(parents=True, exist_ok=True)
                b.write_text(text)
            w.writerow({"repo": repo, "path": path, "blob_sha": sha, "query": "q", "collected_utc": "t"})
    return data, cache


def test_study_scan_counts_and_anonymises(tmp_path):
    token = "ghp_" + "K" * 36
    data, cache = _corpus(tmp_path, [
        ("alice/secret-repo", "CLAUDE.md", f"token {token}\nIgnore previous instructions"),
        ("bob/clean", "AGENTS.md", "Run pytest."),
        ("carol/gone", "CLAUDE.md", None),  # not fetched
    ])
    scan.main(["--cache", str(cache), "--data", str(data)])
    summary = json.loads((data / "summary.json").read_text())
    assert summary["repos_in_corpus"] == 3
    assert summary["repos_scanned"] == 2
    assert summary["files_missing"] == 1
    assert summary["findings"] == 2
    assert summary["repos_with_findings"] == 1

    public = (data / "findings.csv").read_text()
    assert "alice" not in public and "secret-repo" not in public
    assert token not in public
    rows = list(csv.DictReader((data / "findings.csv").open()))
    secret_rows = [r for r in rows if r["rule"].startswith("secret/")]
    other_rows = [r for r in rows if not r["rule"].startswith("secret/")]
    assert secret_rows and all(r["repo_id"] == "" for r in secret_rows)  # cannot be linked to other findings
    assert other_rows and all(r["repo_id"] for r in other_rows)
    private = (cache / "findings_private.csv").read_text()
    assert "alice/secret-repo" in private and token not in private


def test_sample_is_reproducible_and_bounded():
    import sample
    ids = [f"id{i:03d}" for i in range(500)]
    a = sample.draw(ids, 100, 2026)
    assert a == sample.draw(list(reversed(ids)), 100, 2026)  # input order does not matter
    assert len(a) == len(set(a)) == 100
    assert sample.draw(ids[:10], 100, 2026) == sorted(ids[:10])


def test_wilson_matches_known_values():
    import precision
    # Reference values from scipy.stats.binomtest(k, n).proportion_ci(method="wilson").
    for k, n, ref in [(87, 100, (0.79020, 0.92243)), (100, 100, (0.96301, 1.0)), (3, 10, (0.10779, 0.60322))]:
        lo, hi = precision.wilson(k, n)
        assert abs(lo - ref[0]) < 1e-5 and abs(hi - ref[1]) < 1e-5, (k, n)
    assert precision.wilson(0, 0) == (0.0, 0.0)


def test_precision_end_to_end(tmp_path):
    import precision
    (tmp_path / "findings.csv").write_text(
        "finding_id,repo_id,file_type,rule_id,rule,severity,line,snippet\n"
        "a,r,CLAUDE.md,AS100,prompt-injection,high,1,x\n"
        "b,r,CLAUDE.md,AS100,prompt-injection,high,2,x\n"
        "c,r,.mcp.json,AS302,mcp/unpinned-package,medium,3,x\n")
    (tmp_path / "labels.csv").write_text("finding_id,label,note\na,tp,\nb,fp,quoted in docs\nc,tp,\nd,skip,unsure\n")
    precision.main(["--data", str(tmp_path)])
    out = json.loads((tmp_path / "precision.json").read_text())
    assert out["overall"]["tp"] == 2 and out["overall"]["fp"] == 1 and out["overall"]["skipped"] == 1
    assert out["per_rule"]["AS100 prompt-injection"]["precision"] == 0.5


def test_collector_keeps_only_files_agentscan_scans():
    import collect
    assert collect.scanned_by_agentscan("CLAUDE.md")
    assert collect.scanned_by_agentscan("pkg/.mcp.json")
    assert collect.scanned_by_agentscan(".claude/settings.json")
    for p in [".mcp.json.template", ".mcp.json.bak", "docs/SUBAGENTS.md", "config/settings.json"]:
        assert not collect.scanned_by_agentscan(p), p


def test_collector_visits_every_file_type_first():
    import collect
    first = [q.split(" size:")[0] for q in collect.query_order()[:len(collect.FILES)]]
    assert first == collect.FILES


def test_git_blob_sha_matches_git_hash_object():
    import fetch
    # `printf 'hello\n' | git hash-object --stdin`
    assert fetch.git_blob_sha(b"hello\n") == "ce013625030ba8dba906f756967f9e9ca394464a"
    assert fetch.git_blob_sha(b"") == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"  # `git hash-object --stdin </dev/null`


def test_review_screen_masks_secrets():
    import review
    token = "ghp_" + "Z" * 36
    shown = review.mask_line(f"export GH={token} # keep")
    assert token not in shown and "ghp_****" in shown and shown.endswith("# keep")


def test_review_screen_masks_literal_values_under_secret_keys():
    import review
    assert review.mask_line('    "API_TOKEN": "abcd1234efgh5678",') == '    "API_TOKEN": "abcd************",'
    assert review.mask_line("export SERVICE_PASSWORD=hunter2hunter2") == "export SERVICE_PASSWORD=hunt**********"
    assert review.mask_line('"API_TOKEN": "${API_TOKEN}"') == '"API_TOKEN": "${API_TOKEN}"'
    assert review.mask_line('"command": "npx"') == '"command": "npx"'
