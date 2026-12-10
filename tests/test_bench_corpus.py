import hashlib
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "make_corpus", Path(__file__).parent.parent / "benchmarks" / "make_corpus.py")
make_corpus = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make_corpus)


def digest(root):
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(root)).encode())
            h.update(p.read_bytes())
    return h.hexdigest()


def test_corpus_is_deterministic(tmp_path):
    make_corpus.main([str(tmp_path / "a"), "--repos", "3"])
    make_corpus.main([str(tmp_path / "b"), "--repos", "3"])
    assert digest(tmp_path / "a") == digest(tmp_path / "b")


def test_corpus_has_requested_repo_count(tmp_path):
    make_corpus.main([str(tmp_path / "c"), "--repos", "4"])
    assert len(list((tmp_path / "c").iterdir())) == 4
