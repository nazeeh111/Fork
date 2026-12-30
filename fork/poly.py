"""Rational kernels and exact interval proofs using integer Bernstein coefficients.

No optimizer, arrays, interpolation grid or transcendental library is trusted.
Coefficients are ordered from constant to highest power.
"""

from __future__ import annotations

from functools import lru_cache
from heapq import heappop, heappush
from itertools import pairwise
from math import comb, factorial, gcd, lcm

from .io import Q, require

ZERO = (0,)
ONE = (1,)


def trim(p):
    n = len(p)
    while n > 1 and not p[n - 1]:
        n -= 1
    return tuple(p[:n])


def mul(a, b):
    z = [0] * (len(a) + len(b) - 1)
    for i, v in enumerate(a):
        if v:
            for j, w in enumerate(b):
                if w:
                    z[i + j] += v * w
    return trim(z)


def plus(a, b, k=1):
    z = list(a) + [0] * max(0, len(b) - len(a))
    for i, v in enumerate(b):
        z[i] += k * v
    return trim(z)


def ratio(n, d=ONE):
    require(n and d, "Empty polynomial")
    n, d = trim(n), trim(d)
    m = lcm(*(v.denominator for v in n + d))
    a = tuple(int(v * m) for v in n)
    b = tuple(int(v * m) for v in d)
    require(b != ZERO, "Zero denominator")
    g = gcd(*a, *b)
    return tuple(x // g for x in a), tuple(x // g for x in b)


def evaluate(poly, x):
    out = 0
    for v in reversed(poly):
        out = out * x + v
    return out


def at(kernel, x):
    n, d = kernel
    return Q(evaluate(n, x), evaluate(d, x))


@lru_cache(maxsize=1536)
def combine(terms):
    """Add signed kernels, combining numerators that have the same denominator."""
    sums = {}
    for c, (n, d) in terms:
        if c:
            sums[d] = plus(sums.get(d, ZERO), n, c)
    u, v = ZERO, ONE
    for den, num in sums.items():
        if num != ZERO:
            i, j = ratio(num, den)
            u = plus(mul(u, j), mul(i, v))
            v = mul(v, j)
    require(max(len(u), len(v)) <= 258, "Polynomial degree budget exceeded")
    return ratio(u, v)


@lru_cache(maxsize=512)
def basis(k):
    return tuple(comb(k, i) for i in range(k + 1))


def bern(p, degree, a, b):
    """Controls of p on [a,b], times a common positive scale degree! * D^degree.

    Homogenize p((A+Bz)/(D(1+z))) by Horner. Coefficient i is
    binomial(degree,i) times the ordinary Bernstein control, before scaling.
    """
    scale = lcm(a.denominator, b.denominator)
    x, y = int(a * scale), int(b * scale)
    z = [0]
    d = 1
    for i in range(degree + 1):
        if i:
            z = [z[0] * x, *[z[j] * x + z[j - 1] * y for j in range(1, i)], z[-1] * y]
            d *= scale
        if degree - i < len(p) and (w := p[degree - i] * d):
            z = [v + w * c for v, c in zip(z, basis(i), strict=True)]
    f = factorial(degree)
    return tuple(v * (f // c) for v, c in zip(z, basis(degree), strict=True))


def split(a):
    """de Casteljau at 1/2. Positive common factor 2^degree for each half."""
    left, right = [], []
    for level in range(len(a) - 1, -1, -1):
        left.append(a[0] << level)
        right.append(a[-1] << level)
        a = tuple(x + y for x, y in pairwise(a))
    return tuple(left), tuple(reversed(right))


@lru_cache(maxsize=2048)
def nonnegative(p, lo, hi, strict=False):
    """A True result is conclusive. Deliberately incomplete near internal zeros."""
    if lo == hi:
        x = evaluate(p, lo)
        return x > 0 if strict else x >= 0
    bound = 1 if strict else 0
    stack = [(bern(p, len(p) - 1, lo, hi), 0)]
    count = 0
    while stack:
        z, depth = stack.pop()
        if min(z) >= bound:
            continue
        if z[0] < bound or z[-1] < bound or depth >= 72 or count >= 12000:
            return False
        count += 1
        stack.extend((v, depth + 1) for v in split(z))
    return True


def dominates(kernel, lo, hi, cap):
    """Verify cap >= numerator/denominator everywhere on the closed interval."""
    n, d = kernel
    if lo == hi:
        return cap >= at(kernel, lo)
    return nonnegative(plus(tuple(cap.numerator * x for x in d), n, -cap.denominator), lo, hi)


def up(r, precision=10**11):
    return Q(-((-r.numerator * precision) // r.denominator), precision)


@lru_cache(maxsize=2048)
def maximize(kernel, lo, hi, accuracy=None):
    """Non-trusted search for a tight rational cap and a useful interior pole."""
    if accuracy is None:
        accuracy = Q(1, 10**8)
    n, d = kernel
    if lo == hi or max(len(n), len(d)) == 1:
        v = at(kernel, lo)
        return up(v), lo, v
    degree = max(len(n), len(d)) - 1
    heap = []
    best = at(kernel, lo)
    peak = lo
    calls = 0

    def add(u, v, a, b, depth):
        nonlocal best, peak, calls
        calls += 1
        if calls > 12000 or depth > 65:
            raise ArithmeticError("Subdivision exhausted")
        for k, t in ((0, a), (-1, b)):
            val = Q(u[k], v[k])
            if val > best:
                best, peak = val, t
        if min(v) <= 0:
            divide(u, v, a, b, depth)
            return
        # Compare integer ratios without converting high-degree controls to floats.
        numerator, denominator = u[0], v[0]
        for i, j in zip(u, v, strict=True):
            if i * denominator > j * numerator:
                numerator, denominator = i, j
        cap = up(Q(numerator, denominator))
        if cap > best:
            heappush(heap, (-cap, calls, u, v, a, b, depth))

    def divide(u, v, a, b, depth):
        left, right = split(u)
        low, high = split(v)
        mid = (a + b) / 2
        add(left, low, a, mid, depth + 1)
        add(right, high, mid, b, depth + 1)

    add(bern(n, degree, lo, hi), bern(d, degree, lo, hi), lo, hi, 0)
    while heap and -heap[0][0] > best + accuracy:
        _, _, *entry = heappop(heap)
        divide(*entry)
    return up(max(best, -heap[0][0] if heap else best)), peak, best
