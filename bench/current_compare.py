"""Compare range controls and cross-check the prices using integer optimization.

The comparison optimizer treats the measured impulse boxes as primitive
data. It does not use the cumulative algorithm, its inverse, the opponent
or the returned plan. In the three supported strata diagonal dominance
independently establishes that the componentwise upper kernel is passive.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

from fork.io import plain, read, require, sha, write

from .current_study import DEST, questions


def assignment(job):
    amplitude = job["history"][0]
    h = [(F(x) + F(amplitude["error_mv"])) / 10 for x in amplitude["drop_mv"]]
    load = job["load_ma"]
    return h, load


def allowed(command, x, h):
    """Independent direct voltage and deadline inequalities for a proposed schedule."""
    if x is None:
        return False
    values = [F(i) for i in x]
    if any(a < 0 or a.denominator != 1 for a in values) or len(x) != 16 or values[-1]:
        return False
    b = F(10) if command == 0 else F(command) - F(1, 20)
    if max(values) > b:
        return False
    for i, v in enumerate(values):
        term = F(0) if v <= 10 else F(2, 5) * (v - 10) / (b - 10)
        if term + sum(w * y for w, y in zip(h, values[i::-1], strict=False)) > 17:
            return False
    return True


def moving(a, x):
    if not x:
        return False
    if sum(a) != sum(x):
        return False
    return (
        all(sum(a[: max(j - 3, 0)]) <= sum(x[:j]) <= sum(a[:j]) for j in range(1, 17))
        and x[15] == 0
    )


def feasible(job, tenths):
    """HiGHS MILP over the 15 slot commands, no cumulative greedy algorithm."""
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    h, a = assignment(job)
    n = 15
    b = (F(tenths, 10) - F(1, 20)) if tenths else F(10)
    height = min(50, int(b))
    extra = F(2, 5) / (b - 10) if b > 10 else F(0)
    c = np.tril(np.ones((n, n)))
    upper = np.cumsum(a[:n])
    floor = np.r_[np.zeros(3), upper[:-3]]
    floor[-1] = upper[-1]
    times = np.arange(16)[:, None] - np.arange(n)[None, :]
    mat = np.where(times >= 0, np.asarray(h, dtype=float)[times], 0.0)
    both = np.vstack([mat, mat + np.eye(16, n) * float(extra)])
    voltage = np.r_[np.full(16, 17.0), np.full(16, 17.0 + 10 * float(extra))]
    constraints = [LinearConstraint(c, floor, upper), LinearConstraint(both, -np.inf, voltage)]
    opt = milp(
        np.zeros(n),
        integrality=np.ones(n),
        bounds=Bounds(0, height),
        constraints=constraints,
        options=dict(time_limit=30, mip_rel_gap=0.0),
    )
    if opt.status == 2:
        return False
    require(opt.success, "Integer control solver did not return a definitive result")
    load = [*map(round, opt.x), 0]
    require(
        moving(a, load) and allowed(F(tenths, 10), load, h),
        "Integer solution failed exact substitution",
    )
    return True


def search(job):
    visited = {}

    def test(i):
        if i not in visited:
            visited[i] = feasible(job, i)
        return visited[i]

    if test(0):
        return 0, len(visited)
    if not test(350):
        return None, len(visited)
    low, high = 100, 350
    while high - low > 1:
        mid = (high + low) // 2
        if test(mid):
            high = mid
        else:
            low = mid
    return high, len(visited)


def capacity(load):
    # Ignore voltages. Check total work released during every interval
    # against every eligible service window. Consecutive unit loads with
    # common slack form an interval matching problem.
    count = 0
    for i in range(15):
        for j in range(i, 15):
            due = sum(load[i : j + 1])
            span = min(j + 3, 14) - i + 1
            count = max(count, (due + span - 1) // span)
    return 0 if count <= 10 else 10 * count + 1


def oracle(path, record=None):
    issued = read(path / "issued.json")
    checks = {}
    for index, _, spec in questions(path):
        if index[0] == "D":
            continue
        h, _ = assignment(spec)
        require(
            h[0] >= sum(map(abs, h[1:])) and min(h) >= 0,
            "Upper response needs a new passivity proof",
        )
        result = issued["decisions"][index]
        estimate, calls = search(spec)
        bits = result["minimum_ma"]
        check = None if bits in ("infinite", None) else 10 * F(bits)
        if check is not None and check > 350:
            check = None
        require(estimate == check, f"Independent control and peak proof differ at {index}")
        checks[index] = dict(grid_tenths=estimate, solves=calls)
        print(index, estimate, calls, flush=True)
    x = dict(
        format="fork.range-oracle/1",
        issued=sha(issued),
        cases=checks,
        scope="Separate numerical integer feasibility control. Candidate schedules rechecked exactly. Numerical infeasibility is not proof.",
    )
    if record:
        write(record, x)
    require(x == read(record or path / "oracle.json"), "Different control replay")
    return x


def controls(job, decision):
    h, a = assignment(job)
    require(decision["price_status"] != "unresolved", "Abstentions are outside range controls")
    b = decision["minimum_ma"]
    bound = None if b == "infinite" else F(b) * 10
    require(bound is None or bound.denominator == 1, "Acquisition price is off grid")
    answer = decision["proposed"]
    if bound is not None:
        require(
            moving(a, list(map(F, answer))) and allowed(bound / 10, answer, h),
            "Invalid certificate schedule",
        )
    least = bound if bound is not None and bound <= 350 else None
    commands = dict(Fork=least, Capacity=capacity(a), Largest=350, NoTest=0, FullReplay=10 * max(a))
    groups = {}
    for key, t in commands.items():
        prohibited = t is not None and t > 350
        spend = 0 if prohibited or t is None else t
        possible = least is not None and spend >= least
        groups[key] = Counter(
            n=1,
            orders=int(spend > 0),
            disallowed=int(prohibited),
            capable=int(possible),
            underpowered=int(least is not None and not possible),
            charged_slots=3 * int(spend > 0),
            tenths_ma=int(spend),
            extra_tenths=int(spend - least) if possible else 0,
        )
    return groups


def compare(root=DEST, *, save=False):
    data = read(root / "issued.json")
    from .receipt_pins import pinned

    milp = pinned("solver", read(root / "oracle.json"))
    require(milp["issued"] == sha(data), "Detached oracle")
    tables = defaultdict(lambda: defaultdict(Counter))
    for name, _, job in questions(root):
        i = name.split("-")
        row = data["decisions"][name]
        if i[0] == "D":
            require(row["price_status"] == "unresolved", "Holdout scope changed")
            continue
        reference = milp["cases"][name]["grid_tenths"]
        score = controls(job, row)
        expected = None if row["minimum_ma"] == "infinite" else F(row["minimum_ma"]) * 10
        if expected is not None and expected > 350:
            expected = None
        require(reference == expected, "Changed optimality check")
        for rule, values in score.items():
            for group in ("all", i[0], "file-" + i[1]):
                tables[group][rule].update(values)
    result = plain(
        dict(
            format="fork.current-controls/1",
            issued=sha(data),
            oracle=sha(milp),
            performance=tables,
            scope="A to C. Ability to guarantee qualification for every compatible linear reference. A single permitted calibration. No test operates outside 35 mA. D is reported separately.",
        )
    )
    if save:
        write(root / "controls.json", result)
    require(result == read(root / "controls.json"), "Changed range comparison")
    print(result["performance"]["all"], flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=DEST)
    parser.add_argument("--oracle", action="store_true")
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    if args.oracle:
        oracle(args.folder, args.folder / "oracle.json" if args.save else None)
    compare(args.folder, save=args.save)
