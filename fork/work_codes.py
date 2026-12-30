"""Exact aperiodic counterparts and complementary block codes.

Failure of the bounded search does not establish a global obstruction.
The independent work checker only needs the resulting lag identities.
"""

from __future__ import annotations

from itertools import product
from math import isqrt, lcm

from .io import Q, require
from .work import correlations, dot


def counterpart(x, cap=75000):
    """Seek a unit signed sequence with the normalized target autocorrelation."""
    n = len(x)
    c = correlations(x, n)
    a = [v * n / c[0] for v in c]
    if any(v.denominator != 1 or abs(v) > n - i or (int(v) + n - i) % 2 for i, v in enumerate(a)):
        return None
    if n == 1:
        return (Q(1),)
    y = [0] * n
    y[0] = 1
    y[-1] = int(a[-1])
    visited = 0

    def go(j):
        nonlocal visited
        visited += 1
        if visited > cap:
            return None
        k = n - j - 1
        if j > k:
            return tuple(map(Q, y)) if correlations(tuple(y), n) == tuple(a) else None
        partial = sum(y[i] * y[i + k] for i in range(1, j))
        right = a[k] - partial
        for lo, hi in product((1, -1), repeat=2):
            if j == k and lo != hi:
                continue
            if hi + lo * y[-1] != right:
                continue
            y[j], y[k] = lo, hi
            z = go(j + 1)
            if z is not None:
                return z
        return None

    return go(1)


def supported(n):
    return n > 0 and (n & (n - 1) == 0 or (n % 10 == 0 and (n // 10) & (n // 10 - 1) == 0))


def complementary(n):
    require(n >= 2 and supported(n), "Use a power of two, or ten times a power of two")
    if n % 10 == 0:
        # Discovered by enumerating the 512 sign words with first entry +1,
        # then matching opposite nonzero-lag vectors. Classical Golay length.
        a = (1, 1, -1, 1, -1, 1, -1, -1, 1, 1)
        b = (1, 1, -1, 1, 1, 1, 1, 1, -1, -1)
    else:
        a = b = (1,)
    while len(a) < n:
        a, b = (*a, *b), (*a, *(-k for k in b))
    return a, b


def tensor(a, b):
    return tuple(x * y for x in a for y in b)


def fractional_seven():
    """Two rational seven-block words from the even-lag identities."""
    a, b, c, d = map(Q, (17, 17, 16, 23))
    e = c + (d * d - b * b) / (2 * a)
    f = (c + e) * (2 * a + c - e) / (2 * d)
    left = (a, b, c, Q(0), c, -b, a)
    right = (a, d, e, -f, -e, d, -a)

    def unit(word):
        top = max(map(abs, word))
        return tuple(u / top for u in word)

    return unit(left), unit(right)


def designs(p, *, refine=True):
    """Construct candidates. A checker ignores the method used to find them."""
    used = {row.key for row in p.history}
    n = len(p.target)
    scale = max(map(abs, p.target))
    scaled = tuple(v / scale for v in p.target)
    match = None if p.family in ("polarity", "replay") else counterpart(p.target)
    seeds = [("direct", scaled)]
    if match is not None and correlations(match, n) != correlations(scaled, n):
        seeds.append(("flat", match))
    proposals = []
    for label, base in seeds:
        for r in filter(supported, range(1, p.slots // n + 1)):
            base_sum = r * dot(base, base)
            short = base
            if p.exposure is not None and base_sum > p.exposure:
                # Choose the largest scaling on a rational grid whose
                # product with every drive value stays representable.
                den = 10**9 // lcm(*(x.denominator for x in base))
                if not den:
                    break
                numerator = isqrt(int(p.exposure * den * den / base_sum))
                if not numerator:
                    break
                short = tuple(v * Q(numerator, den) for v in base)
            if any(v.denominator > 10**9 for v in short):
                break
            codes = ((1,),) if r == 1 else complementary(r)
            batch = []
            for i, code in enumerate(codes):
                key = f"{label}-{r}{'ab'[i]}"
                while key in used:
                    key = "x" + key
                used.add(key)
                batch.append(p.proposed(key, tensor(code, short)))
            proposals.append(tuple(batch))
    if refine and p.family in ("polarity", "replay") and p.slots >= 7 * n and p.exposure is None:
        words = fractional_seven()
        if p.gain is None or all(not v or abs(v) >= p.gain for w in words for v in w):
            pair = []
            for k, w in enumerate(words):
                key = "balanced-7" + ("a" if k == 0 else "b")
                while key in used:
                    key = "x" + key
                drive = tensor(w, scaled)
                if any(v.denominator > 10**9 for v in drive):
                    break
                pair.append(p.proposed(key, drive))
            if len(pair) == 2:
                proposals.append(tuple(pair))
    return proposals


def example(depth=2):
    require(depth in (1, 2), "Synthetic demonstration has one or two stages")
    base = (-1, 0, 1, 2, 0, 0, -1)
    return base if depth == 1 else tensor(base, base)
