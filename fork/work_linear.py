"""A small exact LP oracle for finite pulse portfolios.

Its decisions are always replayed by a different computation. The input
origin is feasible because this LP concerns perturbations, never absolute
reports. No phase-I artificial variables or approximate basis recovery.
"""

from __future__ import annotations

from collections import defaultdict

from .io import Q, require
from .work import dot


def maximize(rows, limits, c):
    """Maximize c·x subject to |Ax| <= limits with all x free.

    Return a feasible maximizer and dual prices or an unbounded direction.
    Bland pivot selection. Every tableau starts with all slacks basic.
    """
    n = len(c)
    m = len(rows)
    width = 2 * (n + m)
    require(width <= 400, "Use fewer distinct slot profiles or a smaller menu")
    require(all(b >= 0 for b in limits), "Origin infeasible")
    a = []
    basic = []
    for row, limit in zip(rows, limits, strict=True):
        require(len(row) == n, "LP widths differ")
        for sign in (1, -1):
            b = [sign * v for v in row]
            index = 2 * n + len(a)
            basic.append(index)
            t = b + [-v for v in b] + [Q(0)] * (2 * m) + [Q(limit)]
            t[index] = Q(1)
            a.append(t)
    reduced = [*c, *(-v for v in c), *([Q(0)] * (2 * m + 1))]
    for iteration in range(2048):
        entering = next((j for j, v in enumerate(reduced[:-1]) if v > 0), None)
        if entering is None:
            x = [Q(0)] * width
            for i, t in enumerate(a):
                x[basic[i]] = t[-1]
            point = [x[j] - x[j + n] for j in range(n)]
            price = [reduced[2 * n + 2 * i + 1] - reduced[2 * n + 2 * i] for i in range(m)]
            require(dot(point, c) == dot(map(abs, price), limits), "Primal and dual disagree")
            require(
                all(
                    dot(column, price) == v
                    for column, v in zip(zip(*rows, strict=True), c, strict=True)
                )
                if rows
                else not any(c),
                "Unverified dual identity",
            )
            return point, price, iteration
        choices = [(t[-1] / t[entering], basic[j], j) for j, t in enumerate(a) if t[entering] > 0]
        if not choices:
            path = [Q(0)] * width
            path[entering] = Q(1)
            for i, t in enumerate(a):
                path[basic[i]] = -t[entering]
            return [path[j] - path[j + n] for j in range(n)], None, iteration
        _, _, which = min(choices)
        pivot = a[which][entering]
        cut = [v / pivot for v in a[which]]
        basic[which] = entering
        for j, t in enumerate([*a, reduced]):
            if j == which or not t[entering]:
                continue
            h = t[entering]
            t[:] = [v - h * y if y else v for v, y in zip(t, cut, strict=True)]
        a[which] = cut
    raise ArithmeticError("Exact work LP pivot cap")


def independent(columns):
    """Pivot the lag columns, preferring lag zero and large independent responses."""
    candidates = {j: list(column) for j, column in enumerate(columns) if any(column)}
    chosen = []
    while candidates:
        idx = 0 if not chosen else max(candidates, key=lambda j: (max(map(abs, candidates[j])), j))
        col = candidates.pop(idx)
        if not any(col):
            break
        chosen.append(idx)
        b = max(range(len(col)), key=lambda i: abs(col[i]))
        pivot = [x / col[b] for x in col]
        for v in candidates.values():
            if v[b]:
                val = v[b]
                v[:] = [x - val * y for x, y in zip(v, pivot, strict=True)]
    return chosen


def solve(p, probes):
    """Primal motion and dual estimator over stationary lags and slot deviations."""
    obs = (*p.history, *probes)
    features = [a.features(p.slots) for a in (*obs, p.desired)]
    lags = independent(zip(*(v[0] for v in features), strict=True))
    groups = defaultdict(list)
    if p.drift:
        for i, column in enumerate(zip(*(v[1] for v in features), strict=True)):
            if any(column):
                groups[column].append(i)
    matrix = []
    for j, (curve, _) in enumerate(features):
        matrix.append([*(curve[k] for k in lags), *(v[j] * len(idx) for v, idx in groups.items())])
    objective = matrix.pop()
    limits = [z.noise for z in obs]
    for j in range(len(groups)):
        line = [Q(0)] * len(objective)
        line[len(lags) + j] = Q(1)
        matrix.append(line)
        limits.append(p.drift * p.calibration)
    point, price, _ = maximize(matrix, limits, objective)
    dx = [Q(0)] * p.slots
    var = [Q(0)] * p.slots
    for col, v in zip(lags, point[: len(lags)], strict=True):
        dx[col] = v
    for group, v in zip(groups.values(), point[len(lags) :], strict=True):
        for i in group:
            var[i] = v
    gain = dot(point, objective)
    require(gain >= 0 and (price is not None or gain > 0), "Invalid perturbation")
    coeff = (
        None
        if price is None
        else {r.key: w for r, w in zip(obs, price[: len(obs)], strict=True) if w}
    )
    return gain, coeff, dx, var
