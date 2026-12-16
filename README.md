# interval-cert

Choose the largest possible number of jobs when at most `capacity` can run
at once. Get not only the chosen jobs but also a matching upper bound that
a small, independent checker can verify. Python 3.9+, no dependencies.

Jobs are nonempty integer intervals `[start, stop)`; weights are all one.
Times may be negative or very large. Repeated jobs are distinct, jobs can
touch at endpoints, and capacity zero is supported.

    >>> from interval_cert import solve, verify, reuse_jobs
    >>> jobs = [(0, 4), (1, 2), (2, 3), (3, 5)]
    >>> cert = solve(jobs, 1)
    >>> cert
    Certificate(chosen=(1, 2, 3), cuts=(2,))
    >>> verify(jobs, 1, cert)
    True
    >>> pages = 'aba'
    >>> kept = solve(reuse_jobs(pages), 1)
    >>> len(pages) - len(kept.chosen)  # offline misses with bypass
    2

## Why the certificate proves optimality

Each chosen job must either contain a cut time or be one of the input jobs
avoiding all cuts. At each cut, at most `capacity` jobs can be chosen.
The checker sweeps endpoint changes to verify feasibility and checks that

    len(chosen) == capacity * len(cuts) + number_of_input_jobs_avoiding_all_cuts

This upper bound applies to every possible solution, not just greedy ones.
It does not require trusting the solver or checking its execution trace.

## How the solver obtains a tight bound

Process jobs in ascending finish order, accepting whenever feasible. On
rejection, record the rightmost saturated elementary segment in that job.
Visit rejections backwards. If the latest chosen cut lies at or beyond
the current stop, or no cut exists, take the recorded segment's left
endpoint as a new cut. A later job's selected cut cannot lie strictly to
the left of the earlier job's start: the earlier saturated segment would
already have been saturated to its right, inside the later job.

Thus every rejected job is covered. Whenever a new cut is chosen, all
jobs at this cut were already chosen on rejection and finish no later
than the rejected job. They cannot contain any of the previously selected
cuts. Each cut therefore accounts for exactly one full load of distinct
chosen jobs. All uncut jobs were chosen too, yielding equality.

Both solving and checking take O(m log m) time and O(m) space for m jobs.
The solver uses a coordinate-compressed lazy segment tree; the verifier
instead uses an endpoint sweep and binary searches.

## Offline caching

`reuse_jobs(pages)` returns consecutive requests to the same page as
intervals. Selecting a job keeps that page between the two requests for a
hit. This allows immediate bypass: a missed page need not enter the cache.
It does **not** solve paging with compulsory admission. Pages must be
hashable, and all occupy one slot.

Run `python -m unittest -v` and `python -m doctest README.md`. Tests
include exhaustive multiset and full cache-state comparisons on small
instances, duplicate endpoints, large integers and malformed certificates.
