"""Integer proofs for complete trigonometric moment intervals.

A Chebyshev series in c=cos(theta) is bounded on the whole real interval
[-1,1]. No sampled grid is used in the checker. The Bernstein enclosure is
valid even when its resource limit is reached.
"""

from __future__ import annotations

from functools import lru_cache
from heapq import heappop, heappush
from math import comb, factorial, lcm

from .io import Q, require

SCALE = 10**9


def up(x, unit=SCALE):
    return Q(-((-x * unit) // 1), unit)


def down(x, unit=SCALE):
    return -up(-x, unit)


def poly_mix(pairs):
    """Linear combination of rational Chebyshev coefficient vectors."""
    out = []
    for weight, row in pairs:
        if not weight:
            continue
        if len(row) > len(out):
            out.extend([Q(0)] * (len(row) - len(out)))
        for i, x in enumerate(row):
            if x:
                out[i] += weight * x
    while out and not out[-1]:
        out.pop()
    return tuple(out)


@lru_cache(maxsize=64)
def matrix(n):
    # Substitute c=2t-1. For T_k, take the real part of
    # (sqrt(t)+i sqrt(1-t))**(2k). Elevate degree with (t+(1-t))**(n-k).
    # Divide the unnormalized coefficient by binom(n,j), scaled by n!.
    rows = []
    f = [factorial(i) for i in range(n + 1)]
    for k in range(n + 1):
        base = [(-1) ** (k - i) * comb(2 * k, 2 * i) for i in range(k + 1)]
        extra = [comb(n - k, i) for i in range(n - k + 1)]
        z = [0] * (n + 1)
        for i, v in enumerate(base):
            for j, y in enumerate(extra):
                z[i + j] += v * y
        rows.append(tuple(v * f[i] * f[n - i] for i, v in enumerate(z)))
    return tuple(rows)


def bernstein(p):
    n = len(p) - 1
    den = lcm(*(v.denominator for v in p))
    require(den.bit_length() <= 4096, "Coefficient denominators too large")
    a = [int(v * den) for v in p]
    table = matrix(n)
    return tuple(
        sum(row[j] * k for row, k in zip(table, a, strict=True)) for j in range(n + 1)
    ), den * factorial(n)


def bisect(row):
    # de Casteljau at the midpoint. All child controls share 2**n times
    # the old denominator. Track endpoints of each row of the triangle.
    k = len(row) - 1
    left = [row[0] << k]
    right = [row[-1] << k]
    while k:
        row = tuple(row[i] + row[i + 1] for i in range(k))
        k -= 1
        left.append(row[0] << k)
        right.append(row[-1] << k)
    return tuple(left), tuple(reversed(right))


@lru_cache(maxsize=1024)
def ceiling(p):
    """Proven upper bound on sum p[k]*T_k over [-1,1], rounded outward."""
    if not p:
        return Q(0)
    if len(p) == 1:
        return p[0]
    require(len(p) <= 128, "Spectrum exceeds proof horizon")
    trivial = p[0] + sum(map(abs, p[1:]))
    if all(a >= 0 for a in p[1:]):
        return trivial
    row, den = bernstein(p)
    bound = max(row)
    best = max(row[0], row[-1])
    # The priority queue contains intervals at different depths. Exact
    # comparisons avoid a floating-point branch in accepted certificates.
    queue = [(-Q(bound, den), 0, row, den)]
    lower = Q(best, den)
    n = len(p) - 1
    for count in range(min(512, 20 + 9 * n)):
        maximum = -queue[0][0]
        if maximum - lower <= Q(1, 10**8):
            break
        _, _, v, d = heappop(queue)
        a, b = bisect(v)
        d <<= n
        lower = max(lower, Q(a[-1], d))
        for j, child in enumerate((a, b), 1):
            top = Q(max(child), d)
            if top >= lower:
                heappush(queue, (-top, 2 * count + j, child, d))
        if not queue:
            return min(trivial, up(lower))
    return min(trivial, up(max(lower, -queue[0][0])))


def dot(a, b):
    require(len(a) <= len(b), "Short moment vector")
    return sum((x * b[i] for i, x in enumerate(a) if x), Q(0))


def moments(atoms, n):
    """Finite passive witnesses. Atoms are nonnegative masses on [-1,1]."""
    result = [Q(0)] * n
    for c, m in atoms:
        require(-1 <= c <= 1 and m > 0, "Invalid modal coordinate or mass")
        result[0] += m
        if n > 1:
            result[1] += c * m
        last, x = Q(1), c
        for i in range(2, n):
            last, x = x, 2 * c * x - last
            result[i] += m * x
    return tuple(result)
