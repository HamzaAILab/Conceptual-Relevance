"""Binary contexts and disjoint object partitions (§4.1)."""

import csv
import json
from pathlib import Path
from dataclasses import dataclass
import numpy as np


@dataclass
class Context:
    objects: list
    attributes: list
    matrix: np.ndarray

    def __post_init__(self):
        for labels in (self.objects, self.attributes):
            if not labels or len(set(labels)) != len(labels) or not all(labels):
                raise ValueError("Each axis needs unique nonempty labels")
        if self.matrix.shape != (len(self.objects), len(self.attributes)):
            raise ValueError("Matrix and labels disagree")
        if not np.isin(self.matrix, [0, 1]).all():
            raise ValueError("Expected binary incidence")
        self.matrix = self.matrix.astype(bool)


def load(path):
    """Burmeister B or CSV with ID column and header. Preserve duplicate rows."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if path.suffix.lower() == ".csv":
        header, *rows = csv.reader(lines)
        objects, attrs = [r[0] for r in rows], header[1:]
        values = [r[1:] for r in rows]
    else:
        if lines[0].strip() != "B":
            raise ValueError("Expected Burmeister format B")
        g, m = map(int, lines[2:4])
        start = 5 if not lines[4].strip() else 4
        objects = lines[start : start + g]
        attrs = lines[start + g : start + g + m]
        values = lines[start + g + m :]
        if len(values) != g:
            raise ValueError("Incorrect object count")
    alphabet = {"X": 1, "x": 1, ".": 0, "1": 1, "0": 0}
    try:
        return Context(
            objects, attrs, np.array([[alphabet[v] for v in r] for r in values])
        )
    except KeyError as exc:
        raise ValueError(f"Invalid cell {exc}") from exc


def dummy(shape, seed, patterns=12):
    """Bound lattice growth by repeating sparse prototypes. No benchmark claims."""
    g, m = shape
    rng = np.random.default_rng(seed)
    k = min(patterns, g // 2, m)
    base = rng.random((k, m)) < min(0.35, 4 / m)
    base[:, :k] |= np.eye(k, dtype=bool)
    return Context(
        [f"g{i}" for i in range(g)],
        [f"m{i}" for i in range(m)],
        base[rng.permutation(g) % k],
    )


def partition(ctx, seed, fraction, saved=None):
    ids = ctx.objects
    if saved:
        doc = json.loads(Path(saved).read_text())
        groups = [doc["reference"], doc["test"]]
    else:
        order = [ids[i] for i in np.random.default_rng(seed).permutation(len(ids))]
        cut = int(len(order) * fraction)
        groups = [order[:cut], order[cut:]]
    if not all(groups) or sorted(groups[0] + groups[1]) != sorted(ids):
        raise ValueError("Expected two disjoint, exhaustive, nonempty ID lists")
    pos = {s: i for i, s in enumerate(ids)}
    return [
        Context(group, ctx.attributes, ctx.matrix[[pos[s] for s in group]])
        for group in groups
    ]
