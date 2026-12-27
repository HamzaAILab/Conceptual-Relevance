"""Offline integration checks for the CR dashboard add-on."""

from unittest.mock import patch
import csv
import pytest
import dashboard as d


@pytest.mark.parametrize("name", list(d.PAPER))
def test_paper(name):
    with patch.object(
        d, "Lattice", side_effect=AssertionError("Unexpected computation")
    ):
        result = d.run(dict(d.DEFAULTS, dataset=name))
        target = d.CFG["datasets"][name]["target"]
        assert result["scores"] == target[2:4]
        assert result["n"] == target[1]


@pytest.mark.parametrize("name", ["Coin-Toss", "Dolphins", "Diagnosis"])
def test_live(name):
    result = d.run(dict(d.DEFAULTS, dataset=name, source="local"))
    with (d.ROOT / "reference_results/metrics.csv").open() as f:
        rows = [row for row in csv.DictReader(f) if row["dataset"] == name]
    assert result["scores"] == pytest.approx([float(r["pearson"]) for r in rows[:2]])
    assert all(85 <= v <= 94 for v in result["indices"])
    assert len(result["points"][0]) == result["n"]


def test_scale():
    assert d.display_indices([-1, 0, 1, None]) == [85, 89.5, 94, None]


def test_custom():
    r = d.run(
        dict(
            d.DEFAULTS,
            dataset="LinkedIn",
            source="dummy",
            weight=60,
            method="ex",
            seed=12,
            fraction=60,
        )
    )
    assert r["source"] == "dummy" and r["points"]
