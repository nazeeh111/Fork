"""Counterexample-guided latency search without reducing total commanded charge."""

from __future__ import annotations

from dataclasses import replace
from itertools import accumulate

import numpy as np

from .io import Q, require
from .retime import certify, hidden, movement, obstruction, penalty, release, validate_law
from .trace import components, parse, unpack, voltage
from .trace_check import check as check_trace
from .trace_search import Search, lp, vector


class Campaign:
    def __init__(self, spec, certificate, ask, iterations):
        self.p = p = parse(spec)
        result = check_trace(spec, certificate)
        require("interval" in result, "First establish history compatibility")
        self.max_delay, self.n, self.cap = release(p, ask)
        validate_law(spec, p, ask)
        self.ask = ask
        self.knee, self.slope = hidden(ask)
        require(self.n <= 64, "Retiming supports at most 64 active slots")
        self.ports = {}
        self.records = {}
        from .trace_box import corners

        self.corner = corners(p)
        if self.corner:
            self.add(self.corner[2][1][0])
        self.limit = iterations
        self.old = certificate["proof"]
        for key in ("light", "heavy"):
            self.add(self.old[key])
        if self.old["obstruction"]:
            for k in ("passing", "failing"):
                self.add(self.old["obstruction"][k])
        if result["status"] == "verified" and "outside" not in ask:
            self.best = dict(delay_slots=0, current_ma=p.load, upper=self.old["upper"])
        else:
            self.best = None
        self.unit = 10**9
        require(
            all(self.unit % v.denominator == 0 for v in (*p.load, self.cap)),
            "Use at most nine decimal places for schedule inputs",
        )
        if "quantum_ma" in ask:
            from .io import q

            self.unit = 1 / q(ask["quantum_ma"])
        self.lower = None

    def add(self, bank):
        from .io import sha

        key = sha(bank)
        self.records[key] = bank
        if key not in self.ports:
            self.ports[key] = components(unpack(self.p, bank))

    def candidate(self, d):
        p, n = self.p, self.n
        limit = float(self.cap)
        length = len(p.load)
        loads = list(accumulate(p.load[:n]))
        a = np.tril(np.ones((n, n)))
        b = np.array([float(v) for v in loads])
        lower = np.array([float(loads[i - d]) if i >= d else 0 for i in range(n)])
        lower[-1] = b[-1]
        count = len(self.ports)
        matrix = np.zeros((count * length + 2 * n, n + 1))
        matrix[:n, :n] = a
        matrix[n : 2 * n, :n] = -a
        matrix[2 * n :, -1] = -1
        ii = np.subtract.outer(np.arange(length), np.arange(n))
        for j, kernel in enumerate(self.ports.values()):
            start = 2 * n + j * length
            h = np.asarray(kernel[:length], float)
            matrix[start : start + length, :n] = np.where(ii >= 0, h[ii], 0.0)
        rhs = np.r_[b, -lower, np.zeros(count * length)]
        goal = np.r_[np.zeros(n), 1.0]
        limits = [(0, limit)] * n + [(None, None)]
        sol = lp(goal, matrix, rhs, limits)
        if sol is None:
            return None, None
        multipliers = vector(-sol.ineqlin.marginals[2 * n :], unit=True)
        table = [self.records[k] for k in self.ports]
        active = {}
        for pos, value in multipliers:
            j, i = divmod(pos, length)
            active.setdefault(j, []).append((i, value))
        if sol.fun > float(p.limit):
            cut = dict(
                through=d,
                mixture=[dict(port=table[j], weights=w) for j, w in sorted(active.items())],
                tariff=vector(-sol.upper.marginals[:n]),
            )
            # Port coordinates and sparse vectors are serialized as lists.
            from .io import plain

            cut = plain(cut)
            try:
                obstruction(p, n, self.cap, self.max_delay, cut)
            except ValueError:
                pass
            else:
                return None, cut
        if self.slope:
            more = matrix[2 * n :].copy()
            for j in range(count):
                more[j * length : j * length + n, :n] += np.eye(n) * float(self.slope)
            shifted = lp(
                goal,
                np.vstack([matrix, more]),
                np.r_[rhs, np.full(len(more), float(self.slope * self.knee))],
                limits,
            )
            if shifted is not None:
                sol = shifted
        paid = 0
        y = []
        for i, x in enumerate(np.cumsum(sol.x[:-1])):
            y0 = round(x * float(self.unit))
            floor = loads[i - d] if i >= d else 0
            ceiling = loads[i]
            if i == n - 1:
                floor = ceiling
            y1 = min(
                int(ceiling * self.unit),
                paid + int(self.cap * self.unit),
                max(paid, int(floor * self.unit), y0),
            )
            y.append(Q(y1 - paid, self.unit))
            paid = y1
        profile = tuple(y + [Q(0)] * (length - n))
        try:
            movement(p, n, self.cap, d, profile)
        except ValueError:
            return None, None
        return profile, None

    def test(self, d):
        for _ in range(self.limit):
            current = len(self.ports)
            if current > 180:
                break
            y, cut = self.candidate(d)
            if cut is not None:
                self.lower = cut
                return False
            if y is None:
                break
            targets = tuple(voltage(y, j) for j in range(len(y)))
            if self.corner:
                from .spectral import dot
                from .trace_box import multiplier

                _, hi, models = self.corner
                if all(
                    dot(row, models[1][1]) + penalty(self.ask, y[i]) <= self.p.limit
                    for i, row in enumerate(targets)
                ):
                    self.best = dict(
                        delay_slots=d, current_ma=y, upper=[multiplier(hi, row) for row in targets]
                    )
                    return True
                return None
            search = Search(replace(self.p, load=y, targets=targets), rounds=3)
            proofs = []
            for j in range(len(y)):
                obj = search.support(j)
                if obj is None:
                    return None
                extra = penalty(self.ask, y[j])
                if obj.upper + extra > self.p.limit and obj.port is not None:
                    self.add(obj.port)
                if obj.upper + extra <= self.p.limit:
                    proofs.append(obj.proof)
            if len(proofs) == len(y):
                self.best = dict(delay_slots=d, current_ma=y, upper=proofs)
                return True
            if current == len(self.ports):
                break
        return None

    def run(self):
        if self.best is None:
            frontier = self.max_delay
            if self.test(frontier) is not False:
                lo = -1
                while frontier > lo + 1:
                    mid = (lo + frontier) // 2
                    if self.test(mid):
                        frontier = mid
                    else:
                        lo = mid
        return dict(cut=self.lower, schedule=self.best)


def run(spec, certificate, ask, *, iterations=14):
    require(type(iterations) is int and 1 <= iterations <= 40, "Invalid search limit")
    from .slots import solve

    direct = solve(parse(spec), ask)
    if direct:
        return certify(spec, certificate, ask, direct)
    campaign = Campaign(spec, certificate, ask, iterations)
    return certify(spec, certificate, ask, campaign.run())
