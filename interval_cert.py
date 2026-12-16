"""Maximum-cardinality interval packing with an independently checkable dual.

A job occupies [start, stop); times are (possibly negative) integers.
Choose as many jobs as possible subject to a uniform parallelism limit.
Python 3.9+, standard library only. See README.md for usage and proof.
"""
from bisect import bisect_left
from collections import Counter
from typing import NamedTuple


class Certificate(NamedTuple):
    chosen: tuple[int, ...]      # 0-based indices into the original job list
    cuts: tuple[int, ...]        # times pricing the upper bound


def _normalize(jobs, capacity):
    if type(capacity) is not int or capacity < 0:
        raise ValueError("capacity must be a nonnegative integer")
    out = []
    for a, b in jobs:
        if type(a) is not int or type(b) is not int or a >= b:
            raise ValueError("jobs must be integer pairs (start, stop), start < stop")
        out.append((a, b))
    return out


class _Load:
    """Range increments, and rightmost position attaining the upper limit.

    peak[x] includes the increment lazy[x] but no increments from ancestors.
    All queries walk down with the appropriate residual limit.
    """
    def __init__(self, n):
        self.peak = [0] * (4*n)
        self.lazy = [0] * (4*n)
        self.n = n

    def add(self, a, b):
        def visit(node, lo, hi):
            if a <= lo and hi <= b:
                self.lazy[node] += 1
                self.peak[node] += 1
                return
            mid = (lo + hi) // 2
            if a < mid:
                visit(2*node, lo, mid)
            if b > mid:
                visit(2*node+1, mid, hi)
            self.peak[node] = self.lazy[node] + max(
                self.peak[2*node], self.peak[2*node+1])
        visit(1, 0, self.n)

    def last_full(self, a, b, capacity):
        def visit(node, lo, hi, required):
            if self.peak[node] < required:
                return -1
            if lo + 1 == hi:
                return lo
            required -= self.lazy[node]
            mid = (lo + hi) // 2
            if b > mid:
                found = visit(2*node+1, mid, hi, required)
                if found >= 0:
                    return found
            return visit(2*node, lo, mid, required) if a < mid else -1
        return visit(1, 0, self.n, capacity)


def solve(jobs, capacity):
    """Return an optimal packing and a matching upper bound in O(m log m)."""
    jobs = _normalize(jobs, capacity)
    if not jobs:
        return Certificate((), ())
    coords = sorted({t for job in jobs for t in job})
    rank = {t: i for i, t in enumerate(coords)}
    load = _Load(len(coords)-1)
    chosen, blocked = [], []
    for i in sorted(range(len(jobs)), key=lambda i: jobs[i][1]):
        a, b = (rank[x] for x in jobs[i])
        witness = load.last_full(a, b, capacity)
        if witness < 0:
            chosen.append(i)
            load.add(a, b)
        else:
            blocked.append((a, b, witness))
    cuts = []
    for a, b, witness in reversed(blocked):
        if not cuts or cuts[-1] >= b:
            cuts.append(witness)
        # If a previous cut is left of a then this witness was already
        # saturated to that cut's right at the time it was recorded.
        assert a <= cuts[-1] < b
    return Certificate(tuple(sorted(chosen)), tuple(coords[t] for t in reversed(cuts)))


def verify(jobs, capacity, cert):
    """Check a purported Certificate independently, without invoking solve.

    Invalid jobs/capacity raise ValueError as in solve. Malformed or
    insufficient certificates return False.
    """
    jobs = _normalize(jobs, capacity)
    if not isinstance(cert, Certificate):
        return False
    if not all(isinstance(field, tuple) for field in cert):
        return False
    if any(type(i) is not int or not 0 <= i < len(jobs) for i in cert.chosen):
        return False
    if any(type(t) is not int for t in cert.cuts):
        return False
    if any(len(set(field)) != len(field) for field in cert):
        return False
    changes = Counter()
    for i in cert.chosen:
        a, b = jobs[i]
        changes[a] += 1
        changes[b] -= 1
    active = 0
    for t in sorted(changes):
        active += changes[t]
        if active > capacity:
            return False
    cuts = sorted(cert.cuts)
    upper = capacity * len(cuts)
    for a, b in jobs:
        j = bisect_left(cuts, a)
        if j == len(cuts) or cuts[j] >= b:
            upper += 1
    return len(cert.chosen) == upper


def reuse_jobs(pages):
    """Jobs (previous, current) for potential hits in an offline bypass cache.

    Input pages must be hashable. A chosen job keeps its page after serving
    the previous request and until serving the current request. Pages may
    be discarded immediately; this is not forced-admission paging.
    """
    latest, jobs = {}, []
    for i, page in enumerate(pages):
        if page in latest:
            jobs.append((latest[page], i))
        latest[page] = i
    return jobs
