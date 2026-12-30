"""Turn worst-case separation of two model classes into a physical drive.

Search on a finite set of modes is only a proposal. A successful experiment
is checked again on the full spectrum, after command quantization. A lower
bound uses two admissible ports and never relies on a failed optimization.
"""

from __future__ import annotations

import numpy as np

from .io import Q
from .trace import permitted, voltage
from .trace_check import one_separator
from .trace_search import atoms, basis, bounds, lp, margins, refine, reserve_cap, series, vector


def rounded(f, values):
    """Snap within the limits, including a return to zero in one update."""
    step = f.grid or Q(1, 10**10)
    peak = int(f.peak / step)
    jump = int(f.jump / step)
    x = [0]
    for val in values:
        a = x[-1]
        left = max(a - jump, -peak if f.signed else 0)
        right = min(a + jump, peak)
        x.append(max(left, min(right, round(float(val) / float(step)))))
    last = 0
    for i in range(len(x) - 1, 0, -1):
        x[i] = last = max(last - jump, min(last + jump, x[i]))
    return tuple(step * k for k in x[1:])


def accepted(p, drive, i, rule):
    try:
        permitted(p, drive)
        one_separator(p, drive, i, rule)
    except (ValueError, ArithmeticError):
        return False
    return True


def direct(p, needed):
    """A scaled workload is a useful upper bound when the fixture permits it."""
    f = p.fixture
    n = len(p.load)
    last = max(needed) + 1 if p.metric == "peak_mv" else n
    if last > f.length:
        return None
    x = p.load[:last]
    if not any(x):
        return None
    u = rounded(f, [float(v * f.peak / max(map(abs, x))) for v in x])
    if not any(u):
        return None
    factor = f.peak / max(map(abs, x))
    rules = []
    for j in needed:
        if p.metric == "work_pj":
            coefficients = [[k, q * p.period / 1000 / factor] for k, q in enumerate(x) if q]
        else:
            pos = j if p.metric == "peak_mv" else len(p.targets[j]) - 1
            coefficients = [[pos, 1 / factor]]
        h = len(p.history)
        rule = dict(index=j, score=coefficients, **{"pass": [[h + j, 1]], "fail": [[h, 1]]})
        if not accepted(p, u, j, rule):
            return None
        rules.append(rule)
    return dict(current_ma=u, rules=rules)


def system(p, ip, im, k, sense, drive, nodes):
    """Dual over two nonnegative spectra. For a given drive also synthesize
    a scalar score using all available slot readings, with their error costs.
    """
    f = p.fixture
    n = p.slots
    left_count, right_count = len(ip), len(im)
    t = basis(nodes, n)
    a = series([b.row for b in ip], n) @ t
    b = series([b.row for b in im], n) @ t
    size = len(nodes)
    base = left_count + right_count + 2
    control = k if drive is None else 2 * k
    mat = np.zeros((2 * size, base + control))
    mat[:size, :left_count] = -a.T
    mat[size:, left_count : left_count + right_count] = -b.T
    mat[:size, base - 2] = -1
    mat[size:, base - 1] = -1
    rhs = np.zeros(2 * size)
    limits = [(0, None)] * base
    if drive is None:
        # Last slot voltage as a linear function of each commanded sample.
        ramp = t[:k][::-1].T.copy()
        ramp[:, :-1] *= 2
        mat[:size, base:] = sense * ramp
        mat[size:, base:] = -sense * ramp
        peak = float(f.peak)
        limits.extend([(-peak if f.signed else 0, peak)] * k)
        # Absolute steps, including both transitions to/from zero.
        if f.jump < 2 * f.peak:
            diff = np.zeros((k + 1, base + k))
            diff[:k, base:] = np.eye(k)
            diff[1:, base:] -= np.eye(k)
            mat = np.vstack([mat, diff, -diff])
            rhs = np.r_[rhs, np.full(2 * (k + 1), float(f.jump))]
        cost = np.zeros(k)
    else:
        # Optimize a filter on this fixed capture. Positive and negative
        # parts have total mass <=1. The zero vector may abstain.
        rows = series([voltage(drive, j) for j in range(k)], n) @ t
        filters = np.column_stack([rows.T, -rows.T])
        mat[:size, base:] = filters
        mat[size:, base:] = -filters
        mat = np.vstack([mat, np.r_[np.zeros(base), np.ones(2 * k)]])
        rhs = np.r_[rhs, 1.0]
        limits.extend([(0, None)] * (2 * k))
        cost = np.tile(np.array([2 * float(p.uncertainty(j + 1)) for j in range(k)]), 2)
    return mat, rhs, limits, cost


def optimize(search, i, k, *, drive=None, sense=1):
    p = search.p
    f = p.fixture
    nodes = search.nodes
    ip, im = p.passing, p.failing(i)
    left_count, right_count = len(ip), len(im)
    index = left_count + right_count + 2
    for count in range(search.rounds):
        mat, rhs, limits, cost = system(p, ip, im, k, sense, drive, nodes)
        sol = None
        for conservative in (True, False):
            cap = reserve_cap(p) if conservative else float(p.cap)
            fixed = (
                np.r_[margins(p, ip), margins(p, im)]
                if conservative
                else np.r_[bounds(ip), bounds(im)]
            )
            search.calls += 1
            sol = lp(np.r_[fixed, cap, cap, cost], mat, rhs, limits)
            if sol is not None:
                break
        if sol is None:
            break
        size = len(nodes)
        dual = np.maximum(0.0, -sol.ineqlin.marginals[: size * 2])
        if drive is None:
            search.block(atoms(nodes, dual[:size]), atoms(nodes, dual[size:]))
            if search.through >= k:
                return None
            u = rounded(f, sol.x[index:])
            score = [[k - 1, sense]]
        else:
            u = drive
            score = vector(sol.x[index : index + k] - sol.x[index + k :], signed=True)
        rule = dict(
            index=i,
            score=score,
            **{
                "pass": vector(sol.x[:left_count]),
                "fail": vector(sol.x[left_count : left_count + right_count]),
            },
        )
        if score and accepted(p, u, i, rule):
            return u, rule
        # When rounding dominates, optimize the readout of the actual
        # grid command. The operation never changes the allowed drive.
        if drive is None and f.grid and any(u) and sol.fun < -2 * float(p.uncertainty(k)):
            result = optimize(search, i, k, drive=u)
            if result is not None:
                return result
        if drive is not None and (not score or sol.fun >= -1e-10):
            break
        if (
            drive is None
            and (not f.signed or f.delivery or f.grid)
            and sol.fun >= -2 * float(p.uncertainty(k))
        ):
            break
        nodes = refine(
            nodes, dual[:size] + dual[size:], np.pi / ((len(search.nodes) - 1) * 4**count)
        )
    return None


def free(search, i, k):
    found = optimize(search, i, k)
    if found is not None or search.p.fixture.signed or search.through >= k:
        return found
    return optimize(search, i, k, sense=-1)


def shortest(search, i, hi):
    """Binary search is only an acceleration. The bracket is certified."""
    lo = search.through
    if hi <= lo:
        return None
    best = free(search, i, hi)
    if best is None:
        return None
    while hi > lo + 1:
        k = (hi + lo) // 2
        trial = free(search, i, k)
        if trial is not None:
            best, hi = trial, k
        else:
            lo = max(k, search.through)
    return best


def program(search, needed):
    p = search.p
    f = p.fixture
    if not needed or search.through >= f.length:
        return []
    old = direct(p, needed)
    best = [old] if old else []
    cap = len(old["current_ma"]) if old else f.length + 1
    # A single trial can serve many different peak times. Each time can
    # use its own linear score and its own proof against all pass cases.
    remaining = list(needed)
    collection = []
    while remaining and len(collection) < 4:
        j = remaining.pop(0)
        trial = shortest(search, j, min(f.length, cap - 1) if old else f.length)
        if search.through >= f.length:
            return []
        if trial is None:
            break
        drive, first = trial
        rules = [first]
        todo = []
        for pos in remaining:
            result = optimize(search, pos, len(drive), drive=drive)
            if result is not None:
                rules.append(result[1])
            else:
                todo.append(pos)
        collection.append(dict(current_ma=drive, rules=rules))
        if not todo:

            def cost(rows):
                return sum(len(v["current_ma"]) + f.reset for v in rows)

            if not best or cost(collection) < cost(best):
                best = collection
            break
        if (
            old
            and sum(len(v["current_ma"]) + f.reset for v in collection)
            + search.through
            + 1
            + f.reset
            >= cap + f.reset
        ):
            break
        remaining = todo
    return best
