"""Exact FCA with integer bit masks. Bit i denotes column or row i."""

from functools import cache


def bits(mask):
    while mask:
        low = mask & -mask
        yield low
        mask ^= low


def masks(matrix):
    return [sum(1 << int(i) for i in row.nonzero()[0]) for row in matrix]


def derive(mask, vectors, universe):
    """Definition 1. The empty intersection gives the opposite universe."""
    for bit in bits(mask):
        universe &= vectors[bit.bit_length() - 1]
    return universe


def minimal(family):
    """Keep the inclusion antichain, including unequal sized blockers."""
    # Equal-size distinct masks cannot include each other. For small
    # candidates it is cheaper to probe submasks than scan the antichain.
    groups = {}
    for h in family:
        groups.setdefault(h.bit_count(), set()).add(h)
    kept = set()
    for size in sorted(groups):

        def dominated(h):
            if (1 << size) > len(kept):
                return any(h & k == k for k in kept)
            k = h
            while k:
                k = (k - 1) & h
                if k in kept:
                    return True
            return False

        kept.update({h for h in groups[size] if not dominated(h)})
    return kept


def minigen(intent, covers):
    """Algorithm 1. Progressively hit each upper face, removing supersets."""
    generators = set()
    for upper in covers:
        face = intent ^ upper
        if not generators:
            generators = set(bits(face))
            continue
        candidates = set()
        for h in generators:
            if h & face:
                candidates.add(h)
            else:
                candidates.update(h | a for a in bits(face))
        generators = minimal(candidates)
    return generators


class Lattice:
    def __init__(self, ctx, limit=100000):
        self.rows, self.cols = masks(ctx.matrix), masks(ctx.matrix.T)
        self.G, self.M = (1 << len(self.rows)) - 1, (1 << len(self.cols)) - 1
        # All closed intents are intersections of zero or more rows.
        self.patterns = set(self.rows)
        self.intents = {self.M}
        for row in self.patterns:
            self.intents.update({row & b for b in self.intents})
            if len(self.intents) > limit:
                raise MemoryError("Lattice exceeds configured max_concepts")
        self.extents = {b: self.objects(b) for b in self.intents}
        self.upper = {}
        self.lower = {b: [] for b in self.intents}
        for b in self.intents:
            # Every maximal proper subintent equals b intersected with one
            # outside row. Minimal nonempty differences give exactly the faces.
            faces = minimal({b & ~r for r in self.patterns} - {0})
            self.upper[b] = sorted(b ^ f for f in faces)
            for u in self.upper[b]:
                self.lower[u].append(b)

    def objects(self, b):
        return derive(b, self.cols, self.G)

    def attributes(self, a):
        return derive(a, self.rows, self.M)

    def cr(self, b):
        """Algorithm 2 and Eqs. 5–8. Return score, alpha, beta, generator count."""
        width = b.bit_count()
        count = sum(self.objects(b ^ m) != self.extents[b] for m in bits(b))
        alpha = count / width if width else 0.0
        size = len(minigen(b, self.upper[b]))
        beta = size / ((1 << width) - 2) if width > 1 and size > 1 else 0.0
        return (alpha + beta) / 2, alpha, beta, size

    def scorer(self, method):
        """Fresh cache per split and pass. Eqs. 3–4 via closure class counts."""
        if method == "cr":
            return self.cr
        if method not in ("stability_in", "stability_ex"):
            raise ValueError(method)
        intentional = method == "stability_in"
        edges = self.lower if intentional else self.upper

        def total(b):
            return 1 << (self.extents[b] if intentional else b).bit_count()

        @cache
        def count(b):
            # Subsets partition by closure. Deduplicate descendants reached
            # through multiple covers before subtracting exact integers.
            seen = set()
            todo = list(edges[b])
            while todo:
                d = todo.pop()
                if d not in seen:
                    seen.add(d)
                    todo.extend(edges[d])
            return total(b) - sum(count(d) for d in seen)

        return lambda b: (count(b) / total(b),)
