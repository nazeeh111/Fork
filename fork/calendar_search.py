"""Counterexample-guided integer feasibility for signed or ringing histories."""

from __future__ import annotations

from .calendar import equations, minimum, upper, verify_empty
from .calibration import certify, task
from .io import plain, require
from .trace import parse
from .trace_box import corners


def contraction(model, lo, hi):
    steps = []
    changed = True
    while changed and len(steps) < 8000:
        changed = False
        for index, (row, b) in enumerate(model.rows):
            slack = b - minimum(row, lo, hi)
            if slack < 0:
                return steps, [[index, 1]]
            for j, c in enumerate(row):
                if c:
                    width = slack // abs(c)
                    if width < hi[j] - lo[j]:
                        if c > 0:
                            hi[j] = lo[j] + width
                        else:
                            lo[j] = hi[j] - width
                        steps.append([index, j])
                        changed = True
    return steps, None


def integral(model, lo, hi):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    from .trace_search import lp

    n = len(lo)
    mat = np.array([r[0] for r in model.rows], float)
    rhs = np.array([r[1] for r in model.rows], float)
    scales = np.maximum(np.max(np.abs(mat), axis=1), 1.0)
    mat /= scales[:, None]
    rhs /= scales
    trial = milp(
        np.zeros(n),
        integrality=np.ones(n),
        bounds=Bounds(lo, hi),
        constraints=LinearConstraint(mat, -np.inf, rhs),
        options={"time_limit": 4},
    )
    if trial.x is not None:
        x = [round(z) for z in trial.x]
        if all(a <= b <= c for a, b, c in zip(lo, x, hi, strict=True)) and all(
            sum(k * u for k, u in zip(row, x, strict=True)) <= v for row, v in model.rows
        ):
            return x, None, None
    alt = lp(
        np.r_[np.zeros(n), 1.0],
        np.column_stack((mat, -np.ones(len(rhs)))),
        rhs,
        [*zip(lo, hi, strict=True), (None, None)],
    )
    if alt is not None:
        if alt.fun > 0:
            multipliers = -alt.ineqlin.marginals / scales
            values = [max(0, round(k * 10**24)) for k in multipliers]
            total = sum(w * b for (_, b), w in zip(model.rows, values, strict=True))
            combined = [
                sum(w * row[j] for (row, _), w in zip(model.rows, values, strict=True))
                for j in range(n)
            ]
            if minimum(combined, lo, hi) > total:
                return None, [[k, w] for k, w in enumerate(values) if w], None
        selected = [
            (abs(v - round(v)), k, int(v // 1))
            for k, v in enumerate(alt.x[:-1])
            if lo[k] <= int(v // 1) < hi[k]
        ]
        if selected:
            _, k, v = max(selected)
            return None, None, (k, v)
    k = max(range(n), key=lambda i: hi[i] - lo[i])
    require(hi[k] > lo[k], "Inconclusive numerical relaxation")
    return None, None, (k, (lo[k] + hi[k]) // 2)


def decide(job, command):
    x, cut = solve(job, equations(job, command))
    if x is not None:
        upper(job, x, command)
    return x, cut


def solve(job, model):
    nodes = 0

    def search(lo, hi, depth):
        nonlocal nodes
        nodes += 1
        if nodes > 2048 or depth > 60:
            raise ArithmeticError("Integer certificate work limit")
        steps, empty = contraction(model, lo, hi)
        if empty:
            return None, dict(narrow=steps, empty=empty)
        # Try earliest releases. A signed response can make these fail.
        if all(sum(k * u for k, u in zip(row, hi, strict=True)) <= v for row, v in model.rows):
            return hi, None
        try:
            x, empty, branch = integral(model, lo, hi)
        except ModuleNotFoundError as exc:
            if (exc.name or "").split(".")[0] not in {"scipy", "numpy"}:
                raise
            # The solver is only a source of suggestions. Bisect a
            # remaining integer range and let the exact work limit apply.
            widest = max(range(len(lo)), key=lambda j: hi[j] - lo[j])
            require(hi[widest] > lo[widest], "Inconsistent integer limits")
            x, empty, branch = None, None, (widest, (lo[widest] + hi[widest]) // 2)
        if x is not None:
            return x, None
        if empty:
            return None, dict(narrow=steps, empty=empty)
        k, v = branch
        top = list(hi)
        top[k] = v
        x, left = search(list(lo), top, depth + 1)
        if x is not None:
            return x, None
        bottom = list(lo)
        bottom[k] = v + 1
        x, right = search(bottom, list(hi), depth + 1)
        if x is not None:
            return x, None
        return None, dict(narrow=steps, split=[k, v], left=left, right=right)

    prefix, cut = search(list(model.lower), list(model.upper), 0)
    if prefix is None:
        verify_empty(model, cut)
        return None, cut
    x = [job.unit * (b - a) for a, b in zip([0, *prefix[:-1]], prefix, strict=True)]
    x.extend([0] * (len(job.p.load) - job.n))
    return x, None


def run(spec, certificate, ask):
    p = parse(spec)
    box = corners(p)
    if box is None or not p.fixture.grid:
        return certify(spec, certificate, ask, dict(unresolved=True))
    lower, high, models = box
    doc = dict(
        discrete=True,
        envelope=models[1][0],
        light=models[0][0],
        floor_index=lower[0][1],
        contacts=[high[j][1] for j in range(len(p.load))],
        schedule_ma=None,
        predecessor=None,
        price=None,
    )
    job = task(spec, certificate, ask, plain(doc), ordered=False)
    step = p.fixture.grid
    high = p.fixture.peak // step
    low = 0
    profile, block = decide(job, 0)
    if profile is not None:
        doc.update(price=0, schedule_ma=profile)
    else:
        profile, last = decide(job, high * step)
        if profile is None:
            doc.update(predecessor=last)
        else:
            while high > low + 1:
                k = (low + high) // 2
                x, cut = decide(job, k * step)
                if x is None:
                    low, block = k, cut
                else:
                    high, profile = k, x
            doc.update(price=high * step, schedule_ma=profile, predecessor=block)
    return certify(spec, certificate, ask, doc)
