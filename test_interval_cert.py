import itertools
import random
import unittest
from interval_cert import Certificate, reuse_jobs, solve, verify


def by_subsets(jobs, c):
    # A maximum load occurs at the start of a job.
    for keep in range(len(jobs), -1, -1):
        for chosen in itertools.combinations(jobs, keep):
            if all(sum(a <= t < b for a, b in chosen) <= c for t, _ in chosen):
                return keep


def by_cache_states(pages, c):
    state = {frozenset(): 0}
    for x in pages:
        nxt = {}
        for cache, hits in state.items():
            choices = cache | {x}
            for n in range(min(c, len(choices))+1):
                for items in itertools.combinations(choices, n):
                    key = frozenset(items)
                    nxt[key] = max(nxt.get(key, 0), hits + (x in cache))
        state = nxt
    return max(state.values())


class Check(unittest.TestCase):
    def compare(self, jobs, capacity):
        cert = solve(iter(jobs), capacity)
        self.assertTrue(verify(iter(jobs), capacity, cert))
        self.assertEqual(len(cert.chosen), by_subsets(jobs, capacity))

    def test_all_small_multisets(self):
        options = list(itertools.combinations(range(4), 2))
        for n in range(6):
            for jobs in itertools.combinations_with_replacement(options, n):
                for c in range(4):
                    self.compare(jobs, c)

    def test_random(self):
        rng = random.Random(7128)
        for _ in range(500):
            jobs = [tuple(sorted(rng.sample(range(-5, 6), 2)))
                    for _ in range(rng.randrange(11))]
            self.compare(jobs, rng.randrange(6))

    def test_all_short_page_sequences(self):
        for n in range(7):
            for pages in itertools.product('abc', repeat=n):
                for c in range(4):
                    jobs = reuse_jobs(pages)
                    cert = solve(jobs, c)
                    self.assertTrue(verify(jobs, c, cert))
                    self.assertEqual(len(cert.chosen), by_cache_states(pages, c))

    def test_bypass(self):
        self.assertEqual(solve(reuse_jobs('aba'), 1).chosen, (0,))
        self.assertEqual(reuse_jobs('aaabac'), [(0, 1), (1, 2), (2, 4)])

    def test_bad_inputs(self):
        for jobs, limit in [([(3, 3)], 1), ([(3, 1)], 1), ([(1, 2.5)], 0),
                            ([], -1), ([], True), ([], '1')]:
            with self.assertRaises(ValueError):
                solve(jobs, limit)
            with self.assertRaises(ValueError):
                verify(jobs, limit, Certificate((), ()))

    def test_detect_bad_certificates(self):
        jobs = [(0, 2), (1, 3)]
        self.assertTrue(verify(jobs, 1, Certificate((0,), (1,))))
        for bad in [Certificate((0, 1), ()), Certificate((1, 1), ()),
                    Certificate((0,), (2,)), Certificate((), (1,)),
                    Certificate((True,), (1,)), Certificate((2,), (1,)),
                    Certificate((0,), (1, 1)), Certificate([0], (1,)), None]:
            self.assertFalse(verify(jobs, 1, bad))

    def test_huge_endpoints(self):
        self.compare([(-10**80, 0), (0, 10**80), (-1, 1), (-2, 3)], 1)


if __name__ == "__main__":
    unittest.main()
