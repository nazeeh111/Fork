"""Untrusted accelerating oracle. The independent checker can reject every result."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction as Q
from math import isfinite
from warnings import catch_warnings, simplefilter

from . import proof
from .io import plain
from .model import dot, values
from .poly import maximize


@dataclass
class Stats:
    programs: int = 0
    lp_calls: int = 0
    exchange_steps: int = 0
    candidate_poles: int = 0
    failed_numerics: int = 0


def relax(f, scale=10**11):
    if not isfinite(f):
        raise ArithmeticError("Nonfinite optimizer proposal")
    return Q(round(float(f) * scale), scale)


def initial(g, count):
    if g.hi == g.lo:
        return {g.lo}
    lo, hi = g.lo, g.hi
    # Insert exact endpoints only once. Rounding them can create two
    # almost identical sites and silently change the comparison budget.
    if lo > 0 and hi / lo > 4:
        vals = [
            Q(format(float(lo) * float(hi / lo) ** (i / count), ".10g")) for i in range(1, count)
        ]
    else:
        vals = [lo + (hi - lo) * i / count for i in range(1, count)]
    return {lo, hi} | {x for x in vals if lo < x < hi}


def arrays(p, sites):
    import numpy as np

    cols = [(g, t) for g in p.groups for t in sorted(sites[g])]
    response = np.array([values(g, t) for g, t in cols], dtype=float).T
    size = len(cols)
    rows = len(p.rows)
    # Use block multiplication instead of constructing a giant identity operator.
    A = np.asarray(p.rows, dtype=float).reshape(rows, p.worlds, p.n)
    obj = np.asarray(p.objective, dtype=float).reshape(p.worlds, p.n)
    caps = np.asarray([float(g.cap) for g in p.groups])
    m = len(p.groups)
    U = np.zeros((m, size))
    indexes = {g: i for i, g in enumerate(p.groups)}
    for j, (g, _) in enumerate(cols):
        U[indexes[g], j] = 1
    G = np.kron(np.eye(p.worlds), U)
    features = np.hstack([A[:, j, :] @ response for j in range(p.worlds)])
    all_rows = np.vstack((features, G))
    rhs = np.r_[np.asarray(p.rhs, dtype=float), np.tile(caps, p.worlds)]
    c = (obj @ response).reshape(-1)
    if not all(np.all(np.isfinite(v)) for v in [c, rhs, all_rows]):
        raise ArithmeticError("Overflow in search matrix")
    return cols, all_rows, rhs, c


def solve_lp(c, A, b, stats):
    from scipy.optimize import OptimizeWarning, linprog

    stats.lp_calls += 1
    with catch_warnings():
        simplefilter("ignore", OptimizeWarning)
        r = linprog(
            c,
            A_ub=A,
            b_ub=b,
            bounds=(0, None),
            method="highs-ds",
            options={
                "primal_feasibility_tolerance": 1e-9,
                "dual_feasibility_tolerance": 1e-9,
                "threads": 1,
                "maxiter": 30000,
            },
        )
    return r


def atoms(problem, cols, x):
    parts = []
    for i in range(problem.worlds):
        seq = []
        for j, (g, t) in enumerate(cols):
            weight = relax(x[i * len(cols) + j], 10**13)
            if weight > 0:
                seq.append([g.name, t, weight])
        parts.append(seq)
    return parts


def pricing(problem, multipliers, empty, sites):
    prices = tuple(max(Q(0), relax(-x, 10**10)) for x in multipliers[: len(problem.rows)])
    upper = dot(problem.rhs, prices) + (0 if empty else problem.offset)
    caps = []
    additions = []
    for i, (g, k) in enumerate(proof.combinations(problem, prices, empty)):
        cap, t, _ = maximize(k, g.lo, g.hi)
        cap = max(Q(0), cap)
        caps.append(cap)
        upper += g.cap * cap
        grid_price = -float(multipliers[len(problem.rows) + i])
        # Extra poles accelerate the next solve. Their location cannot certify the bound.
        if float(cap) > grid_price + 1e-9 and t not in sites[g]:
            additions.append((g, t))
    return dict(prices=list(prices), caps=caps, upper=upper), additions


class Oracle:
    """Restricted-master exchange with rigorous continuous pricing.

    Each problem is first solved on a small grid. When a dual violation lurks
    between grid points the analytic maximizer supplies a new column. The grid
    persists across related queries. A timeout can leave a wider interval.
    """

    def __init__(self, model, *, steps=9, grid=24):
        self.steps = steps
        self.stats = Stats()
        self.sites = {g: initial(g, grid) for g in model.groups}
        self.stats.candidate_poles = sum(map(len, self.sites.values()))

    def solve(self, p, *, goal=None, feasibility=False, probe_only=False):
        import numpy as np

        self.stats.programs += 1
        best = {}
        low = high = None
        for _ in range(self.steps):
            try:
                cols, A, b, c = arrays(p, self.sites)
                # A small inward buffer makes short rational point witnesses possible.
                r = None
                for slack in (2e-7, 0.0):
                    shrink = np.minimum(np.maximum(np.abs(b), 1.0) * slack, 1e-6)
                    if len(b) > len(p.rows):
                        shrink[len(p.rows) :] = np.minimum(
                            shrink[len(p.rows) :], b[len(p.rows) :] * slack
                        )
                    r = solve_lp(-c, A, b - shrink, self.stats)
                    if r.success:
                        w = atoms(p, cols, r.x)
                        try:
                            v = proof.point(p, w)
                        except ValueError:
                            continue
                        if low is None or v > low:
                            low, best["witness"] = v, plain(w)
                        if feasibility or (goal is not None and low > goal):
                            return best
                        break
                if probe_only:
                    return best
                empty = not r.success
                if empty:
                    if not p.rows:
                        break
                    # Phase I. t>=0 is the largest relaxed row violation.
                    aux = np.r_[-np.ones(len(p.rows)), np.zeros(len(b) - len(p.rows))]
                    r = solve_lp(np.r_[c * 0, 1.0], np.column_stack((A, aux)), b, self.stats)
                    if not r.success:
                        break
                cert, extra = pricing(p, r.ineqlin.marginals, empty, self.sites)
                if empty:
                    if cert["upper"] < 0:
                        proof.bound(p, cert, empty=True)
                        return {"empty": plain(cert)}
                elif high is None or cert["upper"] < high:
                    high = proof.bound(p, cert)
                    best["bound"] = plain(cert)
                    if goal is not None and high <= goal:
                        return best
                if low is not None and high is not None and high - low <= Q(1, 50000):
                    break
                if not extra:
                    break
                for group, t in extra:
                    # A bounded decimal pole keeps subsequent circuits portable.
                    t = min(group.hi, max(group.lo, Q(format(float(t), ".13g"))))
                    if t not in self.sites[group]:
                        self.stats.candidate_poles += 1
                        self.sites[group].add(t)
                self.stats.exchange_steps += 1
            except (ArithmeticError, OverflowError, ValueError) as exc:
                self.stats.failed_numerics += 1
                self.last_numerical_error = str(exc)
                break
        return best
