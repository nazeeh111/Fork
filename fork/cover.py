"""Exact finite information lower bounds from *particular* pairs of witnesses."""

from __future__ import annotations

from functools import cache
from itertools import product

from .io import Q, require


def cut(pair, actions):
    x, y = pair
    return frozenset(a.key for a in actions if any(abs(x[i] - y[i]) > 2 * e for i, e in a.errors))


def minimum(cuts, actions):
    """Solve a weighted transversal by branching on one smallest unhit edge.

    No reliance on hidden solver status. Empty edge means no possible cover.
    """
    if any(not c for c in cuts):
        return None
    cost = {a.key: a.cost for a in actions}
    minimal = []
    for c in sorted(set(cuts), key=lambda s: (len(s), sorted(s))):
        if not any(d <= c for d in minimal):
            minimal.append(c)
    if not minimal:
        return 0, ()
    require(sum(len(c) for c in minimal) <= 32768, "Too many witness incidences")
    covers = {k: sum(1 << i for i, c in enumerate(minimal) if k in c) for k in cost}

    @cache
    def rec(left):
        if not left:
            return (0, ())
        if rec.cache_info().misses > 200000:
            raise ArithmeticError("Transversal work limit")
        edge = minimal[(left & -left).bit_length() - 1]
        choices = []
        for key in sorted(edge):
            value, keys = rec(left & ~covers[key])
            choices.append((value + cost[key], tuple(sorted((*keys, key)))))
        return min(choices)

    return rec((1 << len(minimal)) - 1)


def common(boxes):
    return tuple(
        (max(p[0] for p in column), min(p[1] for p in column))
        for column in zip(*boxes, strict=True)
    )


def contains(box, z):
    return all(a <= v <= b for (a, b), v in zip(box, z, strict=True))


def adversarial(pairs, actions):
    """Choose a common report independently per test.

    Every cheap path must hit every opposing pair along this transcript. The
    transcript itself need not be globally attainable. Only the surviving prefix
    has to be, as witnessed by any pair it has not hit.
    """
    edges = [set() for _ in pairs]
    transcript = {}
    for a in actions:
        boxes = [
            tuple((max(x[i], y[i]) - e, min(x[i], y[i]) + e) for i, e in a.errors) for x, y in pairs
        ]
        possible = [b for b in boxes if all(lo <= h for lo, h in b)]
        if not possible:
            z = tuple(Q(0) for _ in a.errors)
        else:
            joint = common(possible)
            if all(lo <= h for lo, h in joint):
                z = tuple((lo + h) / 2 for lo, h in joint)
            else:
                # For two-channel tests sweep the lower corners of all intersections.
                # Higher-dimensional fallback is sound but may give a weaker bound.
                candidates = [tuple(lo for lo, _ in b) for b in possible]
                if len(a.errors) <= 2 and len(candidates) <= 40:
                    candidates = product(*(sorted(set(c)) for c in zip(*candidates, strict=True)))
                z = max(candidates, key=lambda v: sum(contains(b, v) for b in possible))
        transcript[a.key] = z
        for j, b in enumerate(boxes):
            if not contains(b, z):
                edges[j].add(a.key)
    return tuple(frozenset(e) for e in edges), transcript


def crossing_center(m, pair):
    """The initial opposing networks interpolate to the design limit."""
    x, y = pair
    u, v = m.value(x), m.value(y)
    require(u <= m.limit <= v and u < v, "Expected a strict gap spanning the limit")
    w = (m.limit - u) / (v - u)
    return tuple((1 - w) * a + w * b for a, b in zip(x, y, strict=True))


def strongest_transcript(m, pairs):
    edges, z = adversarial(pairs, m.allowed)
    result = minimum(edges, m.allowed)
    if not pairs or result is None:
        return result, edges, z
    # The center is used only as a common answer. It need not be inferred truth.
    anchor = crossing_center(m, pairs[0])
    cuts = tuple(
        frozenset(
            a.key
            for a in m.allowed
            if any(max(abs(x[i] - anchor[i]), abs(y[i] - anchor[i])) > e for i, e in a.errors)
        )
        for x, y in pairs
    )
    bound = minimum(cuts, m.allowed)
    if bound is None or bound[0] > result[0]:
        return bound, cuts, {a.key: tuple(anchor[i] for i, e in a.errors) for a in m.allowed}
    return result, edges, z


def gain(pair, action):
    """A two-world stress prior. The overlap volume gives exact expected information."""
    x, y = pair
    overlap = Q(1)
    for i, e in action.errors:
        gap = abs(x[i] - y[i])
        if e == 0:
            overlap *= int(not gap)
        else:
            overlap *= max(Q(0), 1 - gap / (2 * e))
    return 1 - overlap


def first(keys, pairs, actions):
    """Order a sufficient batch. Prioritize the strongest discovered pair."""

    def rank(a):
        return (-gain(pairs[0], a), -sum(gain(p, a) for p in pairs) / a.cost, a.cost, a.key)

    return min((a for a in actions if a.key in keys), key=rank)
