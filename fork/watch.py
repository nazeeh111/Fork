"""Untrusted search on two independent discretizations.

Propose real-time obstructions on a response grid. On a separate time grid
seek infeasibility over arbitrary positive measures. Only fork.stream replays
the two proofs. A grid failure has no decision semantics.
"""

from __future__ import annotations

from functools import lru_cache
from types import SimpleNamespace

from .io import Q, plain, q, require
from .search import Oracle, Stats, relax, solve_lp
from .step import Step
from .stream import FORMAT, obstruction, problem, replay

FINE = 64


@lru_cache(maxsize=8)
def bank(n):
    import numpy as np

    # z is retention over one FINE subinterval. Normalization fixes unit response at the pilot.
    z = np.r_[0.0, np.exp(-np.geomspace(25, 1e-5, 128) / FINE), 1.0]
    z = z.round(13)
    power = np.arange(n * FINE + 2).reshape(-1, 1)
    y = np.vstack((np.zeros_like(z), np.cumsum(z[None, :] ** power, axis=0)))
    return z, y[FINE].copy(), y / y[FINE]


def try_pair(c, stop, stats):
    import numpy as np

    z, normal, x = bank(c.n)
    m = len(z)
    pad = min(0.00001, float(c.h - c.l) / 20, float(c.p - c.l) / 20, float(c.n * c.h - c.f) / 20)
    if pad <= 0:
        return None
    error = 2 * float(q(c.spec["pilot_error_mv"]))
    end = FINE * c.n
    zero = np.zeros(m)
    rows = [
        np.r_[-x[FINE], zero, 0],
        np.r_[x[FINE], zero, 0],
        np.r_[x[end], zero, 0],
        np.r_[zero, -x[FINE], 0],
        np.r_[zero, x[FINE], 0],
        np.r_[zero, -x[end], 0],
    ]
    rhs = [float(v) - pad for v in (-c.l, c.h, c.p, -c.l, c.h, -c.f)]
    objective = np.r_[zero, zero, 1]

    def add(i):
        # Bound the entire continuum over cell i using a secant and a chord.
        upper = 2 * x[i + 1] - x[i + 2]
        rows.extend((np.r_[upper, -x[i], -1], np.r_[-x[i], upper, -1]))
        rhs.extend((0.0, 0.0))

    rows.extend((np.r_[x[stop], -x[stop], -1], np.r_[-x[stop], x[stop], -1]))
    rhs.extend((0.0, 0.0))
    for i in range(FINE, stop, max(1, (stop - FINE) // 10)):
        add(i)
    for _ in range(14):
        r = solve_lp(objective, np.asarray(rows), np.asarray(rhs), stats)
        if not r.success or r.fun >= error - 1e-7:
            return None
        v = r.x[:-1].reshape(2, m)
        y = x[: stop + 2] @ v.T
        if stop > FINE:
            gaps = 2 * y[FINE + 1 : stop + 1] - y[FINE + 2 : stop + 2] - y[FINE:stop, ::-1]
            i, k = np.unravel_index(gaps.argmax(), gaps.shape)
            if gaps[i, k] >= error - 1e-7:
                add(FINE + i)
                continue

        def atoms(weights):
            return [
                [relax(t, 10**13), relax(w, 10**13)]
                for t, w in zip(z, weights / normal, strict=True)
                if w > 1e-12
            ]

        doc = plain(dict(scale=FINE, through=stop, passing=atoms(v[0]), failing=atoms(v[1])))
        try:
            obstruction(c, doc)
        except ValueError:
            return None
        return doc
    return None


def separate(c, scale, deadline, stats):
    ticks = list(range(scale + 1, deadline + 1))
    p = problem(c, scale, ticks)
    o = Oracle(SimpleNamespace(groups=p.groups), steps=14, grid=28)
    # Extra sites are accelerators only. The verifier prices the continuum.
    g = p.groups[0]
    o.sites[g].update(Q(1) - Q(1, 2**i) for i in range(3, 16))
    o.stats = stats
    r = o.solve(p, feasibility=True)
    if "empty" not in r:
        return None
    d = r["empty"]
    active = [
        (k, w)
        for k, w in zip(ticks, zip(d["prices"][6::2], d["prices"][7::2], strict=True), strict=True)
        if any(map(q, w))
    ]
    d["prices"] = d["prices"][:6] + [z for _, pair in active for z in pair]
    return plain(dict(scale=scale, ticks=[k for k, _ in active], certificate=d))


def monitor(spec, *, scale=4, diagnostics=None):
    c = Step(spec)
    require(
        not c.trivial and type(scale) is int and scale in (1, 2, 4, 8, 16) and scale * c.n <= 64,
        "Use two viable classes and a clock giving at most 64 subintervals",
    )
    stats = Stats()
    a = scale
    b = c.n * scale
    low = None
    while a + 1 < b:
        d = (a + b) // 2
        candidate = try_pair(c, FINE * d // scale, stats)
        if candidate:
            a = d
            low = candidate
        else:
            b = d
    if not low:
        low = try_pair(c, FINE, stats)
    high = None
    for until in range(b, c.n * scale + 1):
        candidate = separate(c, scale, until, stats)
        if candidate:
            high = candidate
            break
    if low and high:
        through = low["through"]
        last = high["ticks"][-1] * FINE // scale
        # Close the lower bound on a finer grid. Knots only locate the
        # time limit. Every point of the intervening continuum is checked.
        while through + 1 < last:
            test = (through + last) // 2
            trial = try_pair(c, test, stats)
            if trial is None:
                last = test
            else:
                through = test
                low = trial
    if diagnostics is not None:
        diagnostics.update(vars(stats))
    proof = dict(lower=low, upper=high)
    return dict(format=FORMAT, proof=proof, result=replay(spec, proof))
