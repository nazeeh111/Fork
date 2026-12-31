"""Independent interval control for the five-offer transfer study.

No solver, root finder, polynomial routines or certificate code from Fork.
Fixed cold responses and candidate probes are the inputs. Each power of
retention is expanded by sampling without replacement from the endpoints
of a cell. The resulting Bernstein controls are upper and lower enclosures.
"""

from __future__ import annotations

from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from math import comb


def at(prefix, r):
    state = F(0)
    for u in prefix:
        state = r * state + max(0, u * u - 100)
    return state


@lru_cache(maxsize=128)
def powers(n, a, b):
    # Column j of the degree-n Bernstein representation of x^k has j
    # copies of b and n-j copies of a. Average all k-fold products.
    return tuple(
        tuple(
            sum(comb(j, i) * comb(n - j, k - i) * a ** (k - i) * b**i for i in range(k + 1))
            / comb(n, k)
            for k in range(n + 1)
        )
        for j in range(n + 1)
    )


@lru_cache(maxsize=8192)
def controls(prefix, n, a, b):
    stress = tuple(max(0, u * u - 100) for u in reversed(prefix))
    return tuple(sum(v * t for v, t in zip(c, stress, strict=False) if t) for c in powers(n, a, b))


def intersection(rows):
    """Can one blend of at most two curves satisfy every column?"""
    if len(rows) == 1:
        return min(rows[0]) >= 0
    lo, hi = F(0), F(1)
    for x, y in zip(*rows, strict=True):
        if x > y:
            lo = max(lo, -y / (x - y))
        elif x < y:
            hi = min(hi, y / (y - x))
        elif y < 0:
            return False
    return lo <= hi


@lru_cache(maxsize=20000)
def compare(target, options, a, b, model):
    if not options:
        return False
    if model == "midpoint":
        r = (a + b) / 2
        return max(at(k, r) for k in options) >= at(target, r)
    n = max(map(len, (*options, target))) - 1
    if n < 0:
        return True
    # A point test can rule out a proposed blend. A complete set of
    # coefficient tests can establish a blend on every retention value.
    points = {a, b}
    cells = [(a, b)]
    for _ in range(7):
        columns = [[] for _ in options]
        pure = True
        for left, h in cells:
            source = controls(target, n, left, h)
            ok = False
            for column, query in zip(columns, options, strict=True):
                v = [x - y for x, y in zip(controls(query, n, left, h), source, strict=True)]
                ok |= min(v) >= 0
                column.extend(v)
            pure &= ok
        if pure if model == "one_mode" else intersection(columns):
            return True
        probes = sorted(points)
        tested = [[at(k, r) - at(target, r) for r in probes] for k in options]
        if model == "one_mode":
            if any(max(z) < 0 for z in zip(*tested, strict=True)):
                return False
        elif not intersection(tested):
            return False
        cells = [c for left, h in cells for c in ((left, (left + h) / 2), ((left + h) / 2, h))]
        points.update(left for left, _ in cells)
    return None


def sufficient(profile, cold, subset, lo, hi, model):
    probable = True
    for t, x in enumerate(profile):
        if not x or not any(u > 10 for u in profile[:t]):
            continue
        options = tuple(
            tuple(F(k) for k in v["prefix_ma"])
            for v in subset
            if 2 * x * F(v["error_mv"]) <= (17 - cold[t]) * F(v["read_ma"])
        )
        answer = compare(profile[:t], options, lo, hi, model)
        if answer is False:
            return False
        probable &= answer is True
    return True if probable else None


def reference(probes, z):
    profile = tuple(map(F, z["profile_ma"]))
    cold = tuple(map(F, z["cold_upper_mv"]))
    a, b = map(F, probes["retention"])
    assert len(profile) == len(cold) == 16 and F(z["limit_mv"]) == 17
    assert len(probes["offers"]) == 5 and probes["max_tests"] == 2
    available = sorted(probes["offers"], key=lambda p: (p["cost"], p["id"]))
    assert all(
        v["permitted"] and max(*v["prefix_ma"], v["read_ma"]) <= probes["peak_ma"]
        for v in available
    )
    matrix = {}
    for n in range(3):
        for subset in combinations(available, n):
            key = tuple(v["id"] for v in subset)
            matrix[key] = dict(
                cost=sum(v["cost"] for v in subset),
                **{
                    name: sufficient(profile, cold, subset, a, b, name)
                    for name in ("midpoint", "one_mode", "mixtures")
                },
            )

    def best(model, limit=2):
        candidates = sorted(
            (v["cost"], len(k), k, v[model])
            for k, v in matrix.items()
            if len(k) <= limit and v[model] is not False
        )
        if not candidates:
            return dict(status="insufficient_menu")
        cost, _, key, valid = candidates[0]
        if valid is None:
            return dict(status="unresolved")
        return dict(
            status="available" if cost <= probes["budget"] else "over_budget",
            cost=cost,
            tests=list(key),
            covers_mixtures=matrix[key]["mixtures"],
        )

    return dict(
        midpoint=best("midpoint"),
        one_mode=best("one_mode"),
        single=best("mixtures", 1),
        mixtures=best("mixtures"),
        sets=len(matrix),
        undetermined=sum(
            v[k] is None for v in matrix.values() for k in ("midpoint", "one_mode", "mixtures")
        ),
    )
