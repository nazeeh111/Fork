"""Propose spectral witnesses and dual inequalities with adaptive column refinement.

Every output is independently re-evaluated using rational arithmetic. A
failed numerical search supplies no evidence of physical impossibility.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog

from .io import Q, require
from .spectral import dot, poly_mix
from .trace import COORD, OHM, components, parse, unpack
from .trace_check import bound, certify

PRECISION = 10**10


def series(rows, n):
    a = np.zeros((len(rows), n))
    for j, r in enumerate(rows):
        a[j, : len(r)] = r
    return a


def lp(cost, a, b, limits):
    if not (np.isfinite(cost).all() and np.isfinite(a).all() and np.isfinite(b).all()):
        return None
    for simplify in (True, False):
        try:
            z = linprog(
                cost,
                A_ub=a,
                b_ub=b,
                bounds=limits,
                method="highs-ds",
                options={
                    "time_limit": 10,
                    "presolve": simplify,
                    "primal_feasibility_tolerance": 1e-9,
                    "dual_feasibility_tolerance": 1e-9,
                },
            )
        except (ValueError, OverflowError, RuntimeError):
            continue
        if z.success and np.isfinite(z.x).all():
            return z
        if not simplify or z.status == 1:
            break
    return None


def vector(values, *, signed=False, unit=False):
    integers = [round(float(v) * PRECISION) for v in values]
    if not signed:
        integers = [max(0, x) for x in integers]
    den = sum(integers) if unit else PRECISION
    return [[i, Q(k, den)] for i, k in enumerate(integers) if k]


def basis(nodes, n):
    c = np.asarray(nodes, dtype=float) / COORD
    return np.polynomial.chebyshev.chebvander(c, n - 1).T


def trim(values):
    return [int(k) for k in sorted(set(np.clip(values, -COORD, COORD).tolist()))]


def atoms(nodes, values):
    return [
        [int(k), z] for k, v in zip(nodes, values, strict=True) if (z := round(float(v) * OHM)) > 0
    ]


def initial(n):
    count = max(32, 5 * n)
    return trim(np.rint(COORD * np.cos(np.linspace(0, np.pi, count + 1))).astype(np.int64))


def refine(nodes, values, step):
    """Zoom around active modes in angular rather than cosine coordinates."""
    base = np.array(nodes, dtype=np.int64)
    active = base[np.asarray(values) > 1e-13]
    if not len(active):
        return nodes
    theta = np.arccos(active / COORD)
    ext = theta[:, None] + step * np.array([-1.0, -0.5, -0.25, 0.25, 0.5, 1.0])[None, :]
    more = np.rint(COORD * np.cos(ext.flatten())).astype(np.int64)
    return trim(np.concatenate((base, more)))


def bounds(rows):
    return np.array([float(r.upper) for r in rows])


def margins(p, rows):
    """Small inward bias for constructing feasible rational witnesses only."""
    b = bounds(rows)
    reserve = np.zeros_like(b)
    for i in range(0, len(p.history), 2):
        d = max(0.0, b[i] + b[i + 1])
        reserve[i : i + 2] = min(0.01 * d, 2e-7 * (1 + abs(b[i])))
    reserve[len(p.history) :] = float(p.guard) * 1e-6
    return b - reserve


def reserve_cap(p):
    return float(p.cap) * 0.999999997


@dataclass
class Result:
    upper: Q
    proof: list
    mix: list
    port: list | None
    value: Q | None


class Search:
    def __init__(self, p, rounds=4):
        self.p = p
        self.rounds = rounds
        self.nodes = initial(p.slots)
        self.hist = series([r.row for r in p.history], p.slots)
        self.rows = series(p.targets, p.slots)
        self.attained = {}
        self.obstruction = None
        self.through = -1
        self.calls = 0

    def admit(self, data):
        key = tuple(tuple(r) for r in data)
        if key in self.attained:
            return self.attained[key]
        try:
            model = unpack(self.p, data)
        except ValueError:
            return None
        self.attained[key] = model
        return model

    def support(self, index=None, *, conflict=False):
        """Enclose one slot maximum, the negative of the smallest peak,
        or the feasibility slack for the historical observation box.
        """
        p = self.p
        low = index is None and not conflict
        require(not conflict or p.history, "An empty record is consistent")
        v = self.hist
        h = len(v)
        if low:
            v = np.vstack([v, self.rows])
        nodes = self.nodes
        best = None
        witness = None
        score = None
        target = p.targets[index] if index is not None else ()
        for r in range(self.rounds):
            cols = basis(nodes, p.slots)
            m = len(nodes)
            a = np.vstack([v @ cols, np.ones(m)])
            cost = np.zeros(m)
            extra = int(index is None)
            if extra:
                first = 0 if conflict else h
                a = np.column_stack([a, np.r_[np.zeros(first), np.ones(len(v) - first), 0.0]])
                cost = np.r_[cost, -1.0]
            else:
                cost = -(self.rows[index] @ cols)
            limits = [(0, None)] * m + [(None, None)] * extra
            for tighten in [True, False] if not conflict else [False]:
                b = margins(p, p.history) if tighten else bounds(p.history)
                b = np.r_[b, np.zeros(len(v) - h), reserve_cap(p) if tighten else float(p.cap)]
                self.calls += 1
                sol = lp(cost, a, b, limits)
                if sol is not None:
                    break
            if sol is None:
                break
            multipliers = -sol.ineqlin.marginals[:-1]
            proof = vector(multipliers[:h], unit=conflict)
            mix = vector(multipliers[h:], unit=True) if low else []
            if (low and not mix) or (conflict and not proof):
                break
            poly = poly_mix((-w, p.targets[j]) for j, w in mix) if low else target
            upper = bound(p, poly, p.history, proof)
            if best is None or upper < best.upper:
                best = Result(upper, proof, mix, None, None)
            trial = atoms(nodes, sol.x[:m])
            y = self.admit(trial)
            if y is not None:
                z = -p.value(y) if low else dot(target, y)
                if score is None or z > score:
                    score, witness = z, trial
            if conflict and best.upper < 0:
                break
            if score is not None and best.upper - score <= max(Q(1, 2000000), p.limit / 200000):
                break
            nodes = refine(nodes, sol.x[:m], np.pi / ((len(self.nodes) - 1) * 4**r))
        if best is not None:
            best.port = witness
            best.value = score
        return best

    def block(self, a, b):
        """A pair defeats every permitted experiment through the certified length."""
        p = self.p
        lo, hi = self.admit(a), self.admit(b)
        if (
            lo is None
            or hi is None
            or p.value(lo) > p.limit - p.guard
            or p.value(hi) < p.limit + p.guard
        ):
            return
        plus, minus = Q(0), Q(0)
        k = 0
        f = p.fixture
        for x, y in zip(components(lo)[: f.length], components(hi)[: f.length], strict=True):
            plus += max(0, x - y)
            minus += max(0, y - x)
            gap = f.peak * (plus + minus if f.signed else max(plus, minus))
            if gap > 2 * f.noise:
                break
            k += 1
        if k > self.through:
            self.through = k
            self.obstruction = dict(through=k, passing=a, failing=b)

    def envelope(self):
        p = self.p
        self.admit([])
        low = self.support()
        highs = []
        if low is not None:
            for j in range(len(p.targets)):
                t = self.support(j)
                if t is None:
                    break
                highs.append(t)
        if not self.attained or low is None or len(highs) != len(p.targets):
            if p.history:
                fail = self.support(conflict=True)
                if fail is not None and fail.upper < 0:
                    return dict(conflict=fail.proof)
            if not self.attained or low is None or len(highs) != len(p.targets):
                return dict(unresolved=True)
        order = sorted((p.value(value), key) for key, value in self.attained.items())
        lo, hi = [list(r) for r in order[0][1]], [list(r) for r in order[-1][1]]
        out = dict(
            light=lo,
            heavy=hi,
            mix=low.mix,
            lower=low.proof,
            upper=[t.proof for t in highs],
            tests=[],
            obstruction=None,
        )
        if order[0][0] <= p.limit - p.guard and order[-1][0] >= p.limit + p.guard:
            self.block(lo, hi)
            if p.fixture.approved:
                needed = [j for j, r in enumerate(highs) if r.upper >= p.limit + p.guard]
                needed.sort(key=lambda j: highs[j].upper, reverse=True)
                out["tests"] = self.program(needed)
            out["obstruction"] = self.obstruction
        return out

    def program(self, needed):
        from .trace_design import program

        return program(self, needed)


def run(spec, *, rounds=4):
    require(type(rounds) is int and 1 <= rounds <= 8, "Use one to eight refinement rounds")
    p = parse(spec)
    from .trace_box import shortcut

    return shortcut(spec) or certify(spec, Search(p, rounds).envelope())
