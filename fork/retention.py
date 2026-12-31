"""Exact alternatives for unknown mixtures of geometric relaxation modes.

An exposure is a polynomial in retention, in ascending powers. Strict
comparisons between exposures must hold after averaging under ONE common
positive measure. A weighted sum nonpositive on the whole interval rules
out simultaneous strict comparisons. No optimizer runs in this checker.
"""

from __future__ import annotations

from functools import lru_cache
from itertools import pairwise
from math import gcd

from .io import Q, items, q, require
from .poly import ZERO, evaluate, nonnegative, plus, ratio, trim


def exposure(history, band):
    """Stress at the next slot. The most recent hold has exponent zero."""
    return trim(tuple(max(Q(0), x * x - band * band) for x in reversed(history)) or ZERO)


def difference(a, b):
    return plus(a, b, -1)


def _primitive(p):
    """Clear a positive integer content without changing any signs."""
    p = trim(p)
    d = gcd(*p) or 1
    return tuple(x // d for x in p)


def _sturm(p):
    """Successive negative remainders up to positive factors."""
    chain = [p, _primitive([i * x for i, x in enumerate(p) if i])]
    while len(chain[-1]) > 1:
        u, v = chain[-2:]
        while u != ZERO and len(u) >= len(v):
            sign = 1 if v[-1] > 0 else -1
            u = _primitive(
                plus(tuple(abs(v[-1]) * x for x in u), (0,) * (len(u) - len(v)) + v, -sign * u[-1])
            )
            if max(x.bit_length() for x in u) > 32768:
                raise ArithmeticError("Sign certificate exceeds coefficient budget")
        if u == ZERO:
            break
        chain.append(tuple(-x for x in u))
    return chain


def _variation(chain, r):
    changes = last = 0
    for poly in chain:
        x = evaluate(poly, r)
        if x:
            s = 1 if x > 0 else -1
            changes += int(last == -s)
            last = s
    return changes


def _remove(p, r, sign):
    """Divide by x-r (left edge) or r-x (right edge), positive inside."""
    rest = [Q(p[-1])]
    for a in reversed(p[1:-1]):
        rest.append(a + r * rest[-1])
    return ratio(tuple(sign * x for x in reversed(rest)))[0]


@lru_cache(maxsize=4096)
def positive_point(row, lo, hi):
    """Return an exact positive point, or None only after proving no such point.

    Try an integer Bernstein enclosure first. At a tangency the coefficients
    can straddle zero indefinitely. Count distinct roots there using Sturm's
    rule, subdividing only intervals with multiple roots. A cap is a search
    failure, never a sign conclusion.
    """
    p = ratio(row)[0]
    if evaluate(p, lo) > 0:
        return lo
    if lo == hi or p == ZERO:
        return None
    if evaluate(p, hi) > 0:
        return hi
    mid = (lo + hi) / 2
    if evaluate(p, mid) > 0:
        return mid
    if nonnegative(tuple(-x for x in p), lo, hi):
        return None
    for edge, sign in ((lo, 1), (hi, -1)):
        while not evaluate(p, edge):
            p = _remove(p, edge, sign)
    for edge in (lo, hi):
        if evaluate(p, edge) > 0:
            r = mid
            for _ in range(512):
                if evaluate(p, r) > 0:
                    return r
                r = (r + edge) / 2
            raise ArithmeticError("Could not isolate a positive endpoint neighborhood")
    if len(p) <= 2:
        return None
    chain = _sturm(p)
    stack = [(lo, hi, _variation(chain, lo), _variation(chain, hi))]
    for _ in range(4096):
        if not stack:
            return None
        a, b, left, right = stack.pop()
        # Endpoints are strictly negative. A positive island needs two roots.
        if left - right < 2:
            continue
        # Pick a non-root strictly inside the interval.
        for k in range(2, len(p) + 2):
            r = a + (b - a) / k
            v = evaluate(p, r)
            if v:
                break
        require(v, "Insufficient split points")
        if v > 0:
            return r
        v = _variation(chain, r)
        stack.extend(((a, r, left, v), (r, b, v, right)))
    raise ArithmeticError("Sign subdivision budget exhausted")


def combined(rows, weights):
    out = ZERO
    for w, row in zip(weights, rows, strict=True):
        if w:
            out = plus(out, row, w)
    return out


def exclude(rows, weights, limits):
    require(len(items(weights, 96)) == len(rows), "One multiplier per strict comparison")
    lam = tuple(q(v) for v in weights)
    require(min(lam) >= 0 and sum(lam) == 1, "Use nonnegative weights with sum one")
    require(
        positive_point(combined(rows, lam), *limits) is None,
        "The proposed comparison fails at an admissible retention",
    )
    return lam


def modes(pairs, limits):
    parts = []
    a, b = limits
    for pair in items(pairs, 96):
        require(type(pair) is list and len(pair) == 2, "Give retention and mass")
        r, m = map(q, pair)
        require(a <= r <= b and m > 0, "Invalid relaxation mode")
        require(not parts or r > parts[-1][0], "Use increasing distinct retention values")
        parts.append((r, m))
    require(sum(m for _, m in parts) == 1, "Retention masses must sum to one")
    return tuple(parts)


def score(row, atoms):
    return sum(w * evaluate(row, r) for r, w in atoms)


def order(intervals):
    """Rows of strict exposure inequalities imposed by observed resistances."""
    return tuple(
        difference(a, b) for a, low, _ in intervals for b, _, high in intervals if low > high
    )


def failure(rows, target, cap, intervals):
    """To exceed cap, overtake every measured exposure capped at or below it."""
    active = [(p, u) for p, _, u in intervals if u <= cap]
    return (*rows, *(difference(target, p) for p, _ in active)), [u for _, u in active]


def interpolate(law, s):
    for (a, v), (b, w) in pairwise(law):
        if s <= b:
            return v + (s - a) * (w - v) / (b - a)
    return law[-1][1]


def realize(intervals, atoms, *, breach=None):
    """A single nondecreasing, continuous loss curve crossing every box.

    If a violation is requested, attain the largest value possible at that
    exposure for this spectrum, or a finite example if there is no cap.
    """
    bounds = [(score(p, atoms), low, high) for p, low, high in intervals]
    if breach is not None:
        row, cap = breach
        s = score(row, atoms)
        ceilings = [hi for x, _, hi in bounds if x >= s]
        y = min(ceilings) if ceilings else max([cap, *(lo for _, lo, _ in bounds)]) + 1
        require(y > cap, "The claimed exposure cannot exceed its allowance")
        bounds.append((s, y, y))
    curve = []
    for x in sorted({x for x, _, _ in bounds}):
        v = max(lo for s, lo, _ in bounds if s <= x)
        require(all(v <= hi for s, _, hi in bounds if s == x), "No monotone fit on these modes")
        curve.append((x, v))
    require(curve[0] == (0, 0), "The additional resistance at rest must vanish")
    return curve
