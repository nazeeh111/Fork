"""Independent direct-slot integer comparison with the multi-instrument proof.

Enumerate all pairs of reported error caps at every integral load,
independently of the convex stack in the engine. Eliminate the unknown
loss by a lookup table and solve for each portfolio using HiGHS.
"""

from __future__ import annotations

import argparse
from fractions import Fraction as F
from itertools import combinations, pairwise, product
from pathlib import Path

from fork.io import read, require, sha, write

from .reset_ports import HERE, MENU, PLAN, check_exponential, protocol
from .reset_study import inputs


def portfolios(menu):
    require(all(t["permitted"] for t in menu["offers"]), "Unregistered comparison instrument")
    return {
        "+".join(t["id"] for t in s) or "empty": s
        for i in range(3)
        for s in combinations(menu["offers"], i)
        if sum(t["cost"] for t in s) <= menu["budget"]
    }


def corners(job):
    h = job["history"][0]
    require(h["current_ma"] == [10] + [0] * 15 and h["error_mv"] == "0.02", "Incorrect pilot")
    gain = [(F(x) + F("0.02")) / 10 for x in h["drop_mv"]]
    # Check this particular reference using positive pivots of a dense
    # Toeplitz matrix, without constructing any density polynomial.
    c = [gain[0], *[x / 2 for x in gain[1:]]]
    a = [[c[abs(j - i)] for j in range(16)] for i in range(16)]
    for j in range(16):
        require(a[j][j] > 0, "No positive definite simultaneous comparator")
        for i in range(j + 1, 16):
            f = a[i][j] / a[j][j]
            for k in range(j + 1, 16):
                a[i][k] -= f * a[j][k]
    return gain


def lookup(s, h):
    points = [(F(10), F(0))]
    for t in s:
        d = F(t["delivery_ma"])
        peak = F(t["command_ma"]) - d
        width = 2 * min(d, F(t["readback_error_ma"]))
        points.append((peak, 2 * F(t["error_mv"]) + h[0] * width))
    values = [F(0)] * 11
    for i in range(11, int(max(x for x, _ in points)) + 1):
        values.append(
            min(
                u + (v - u) * (i - x) / (y - x)
                for (x, u), (y, v) in product(points, repeat=2)
                if x <= i <= y and x < y
            )
        )
    require(
        all(a + c >= 2 * b for a, b, c in zip(values, values[1:], values[2:], strict=False)),
        "Lookup must be convex",
    )
    return values


def validate(load, h, voltage, proposed, delay=3):
    require(
        len(proposed) == 16
        and proposed[-1] == 0
        and all(type(x) is int and 0 <= x < len(voltage) for x in proposed),
        "Invalid integer solution",
    )
    require(sum(load) == sum(proposed), "Wrong total charge")
    for i in range(1, 17):
        require(
            sum(load[: max(0, i - delay)]) <= sum(proposed[:i]) <= sum(load[:i]), "Invalid release"
        )
        volts = sum(h[j] * proposed[i - j - 1] for j in range(i)) + voltage[proposed[i - 1]]
        require(volts <= 17, "Solver schedule failed exact electrical substitution")


def solve(load, h, voltage, delay=3):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    # Variables are the 15 scheduled currents. Consecutive chords of
    # the discrete lookup are affine minorants tight at each grid point.
    n = 15
    a = np.tril(np.ones((n, n)))
    hi = np.cumsum(load[:n])
    lo = np.r_[np.zeros(delay), hi[:-delay]] if delay else hi.copy()
    lo[-1] = hi[-1]
    rows = [LinearConstraint(a, lo, hi)]
    v = np.array([[float(h[j - i]) if j >= i else 0 for i in range(n)] for j in range(n + 1)])
    for slope, bias in sorted(
        {(y - x, x - i * (y - x)) for i, (x, y) in enumerate(pairwise(voltage))}
    ):
        rows.append(
            LinearConstraint(v + float(slope) * np.eye(n + 1, n), -np.inf, float(17 - bias))
        )
    result = milp(
        np.zeros(n),
        constraints=rows,
        integrality=np.ones(n),
        bounds=Bounds(0, len(voltage) - 1),
        options={"mip_rel_gap": 0.0, "time_limit": 20},
    )
    if result.status == 2:
        return None
    require(result.success, "Unresolved integer optimization")
    x = [*map(round, result.x), 0]
    validate(load, h, voltage, x, delay)
    return x


def execute(orders, *, target=None):
    all_sets = portfolios(protocol())
    require(
        len(all_sets) == 12 and orders["plan"] == PLAN and orders["menu"] == MENU, "Changed menu"
    )
    fresh = target is not None
    if fresh:
        check_exponential()
        old = {}
    else:
        old = read(HERE / "oracle.json")
    cases = {}
    for key, job in inputs():
        load = job["load_ma"]
        h = corners(job)
        plans = {}
        for name, pair in all_sets.items():
            caps = lookup(pair, h)
            schedule = solve(load, h, caps) if fresh else old["cases"][key][name]
            if schedule is not None:
                validate(load, h, caps, schedule)
            plans[name] = schedule
        cases[key] = plans
        if fresh:
            print(key, len(plans), sum(t is not None for t in plans.values()), flush=True)
    result = dict(
        format="fork.reset-integer/1",
        plan=PLAN,
        menu=MENU,
        orders=sha(orders),
        solves=sum(len(v) for v in cases.values()),
        cases=cases,
        scope="Direct 15-variable HiGHS comparison. Feasible schedules rechecked exactly. Numerical infeasibility statuses are comparison data only.",
    )
    require(result["solves"] == 1152, "Incomplete competing allocation grid")
    if fresh:
        write(target, result)
    else:
        require(result == old, "Independent reference ledger changed")
    print("Independent portfolio check", sha(result), flush=True)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", type=Path)
    v = p.parse_args()
    execute(read(HERE / "orders.json"), target=v.record)
