"""Run directly or via pytest. No network needed."""

import collections.abc
import json
import numpy as np
import pytest
import yaml
from src.model import Lattice, minigen, bits
from src.dataset import Context, load, dummy, partition
from src.train import ROOT, run
from src.evaluate import evaluate, pearson, tau

CFG = yaml.safe_load((ROOT / "config.yaml").read_text())


def subsets(mask):
    part = mask
    while True:
        yield part
        if not part:
            break
        part = (part - 1) & mask


def test_movies():
    lat = Lattice(load(ROOT / "data/Movies.csv"))
    b = 2 + 4 + 16
    assert lat.extents[b] == 2 + 16 + 32
    assert minigen(b, lat.upper[b]) == {6, 20}
    assert lat.cr(b) == (1 / 3, 1 / 3, 1 / 3, 2)
    assert lat.scorer("stability_in")(b) == (5 / 8,)
    assert lat.scorer("stability_ex")(b) == (3 / 8,)


@pytest.mark.parametrize("seed", range(12))
def test_exhaustive(seed):
    a = np.random.default_rng(seed).integers(2, size=(6, 5))
    lat = Lattice(Context(list("abcdef"), list("12345"), a))
    assert lat.intents == {lat.attributes(e) for e in range(64)}
    si, se = lat.scorer("stability_in"), lat.scorer("stability_ex")
    for b, A in lat.extents.items():
        gens = {e for e in subsets(b) if lat.objects(e) == A}
        minimal = {h for h in gens if not any(k != h and k & h == k for k in gens)}
        assert (minigen(b, lat.upper[b]) or {0}) == minimal
        assert (
            si(b)[0]
            == sum(lat.attributes(e) == b for e in subsets(A)) / 2 ** A.bit_count()
        )
        assert se(b)[0] == len(gens) / 2 ** b.bit_count()
        score, alpha, beta, _ = lat.cr(b)
        assert alpha == sum(all(m & h for h in minimal) for m in bits(b)) / max(
            1, b.bit_count()
        )
        assert beta == (
            len(minimal) / (2 ** b.bit_count() - 2) if len(minimal) > 1 else 0
        )
        assert score == (alpha + beta) / 2


@pytest.mark.parametrize(
    "filename", ["Movies.csv", "Cointoss-1.ctx", "Diagnosis.ctx", "Dolphins.ctx"]
)
def test_legacy(filename, monkeypatch):
    # Local compatibility alias for the original 0.7.11 library on Python 3.12.
    monkeypatch.setattr(
        collections, "MutableSet", collections.abc.MutableSet, raising=False
    )
    import concepts

    c = load(ROOT / "data" / filename)
    # Transpose to enumerate on the smaller axis. Dual lower covers are upper covers.
    old = concepts.Context(
        c.attributes, ["obj:" + s for s in c.objects], c.matrix.T.tolist()
    ).lattice
    lat = Lattice(c)

    def mask(x):
        return sum(1 << c.attributes.index(m) for m in x.extent)

    assert {mask(x) for x in old} == lat.intents
    for x in old:
        assert {mask(y) for y in x.lower_neighbors} == set(lat.upper[mask(x)])


def test_metrics():
    assert np.isnan(pearson([1, 1], [0, 1]))
    assert pearson([0, 1, 2], [4, 2, 0]) == pytest.approx(-1)
    assert tau([[1, 3]], [[3, 5]]) == 3.0


def test_full_pipeline(tmp_path):
    for d in CFG["datasets"].values():
        c = dummy(d["shape"], 42)
        assert list(c.matrix.shape) == d["shape"]
        a, b = partition(c, 42, 0.5)
        assert not set(a.objects) & set(b.objects)
        assert set(a.objects + b.objects) == set(c.objects)
    result = run(CFG, ROOT / "data", tmp_path, synthetic=True)
    assert len(result["completed"]) == 6
    evaluate(tmp_path)
    for file in ["figure2.png", "figure3.png", "metrics.csv", "table1.csv"]:
        assert (tmp_path / file).stat().st_size > 0
    sample = tmp_path / "Diagnosis/cr.json"
    before = sample.read_bytes()
    run(CFG, ROOT / "data", tmp_path, synthetic=True, resume=True)
    assert before == sample.read_bytes()
    assert not (tmp_path / "comparison.csv").exists()


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
