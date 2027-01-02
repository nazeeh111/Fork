"""Unfamiliar correction chains checked by enumerating meter states and purchases.

On these integer difference graphs each fixed partition admits integer
coordinate extrema whenever feasible. We use all possible integer correction
traces, and interval arithmetic for the devices conditional on each trace.
"""

import unittest
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, pairwise, product
from random import Random

from fork.io import q, require, sha

from . import engine, jumps
from .fixture import HEADER, demo, table
from .test_bridge import sheet
from .window import window


def brute(rows, k, d, reads, reference=False):
    """No shortest paths. Rotate over every possible quantized error history."""
    low, high, possible = [], [], False
    for z in product((-1, 0, 1), repeat=len(rows)):
        if sum(abs(v - w) > d for v, w in pairwise(z)) > k:
            continue
        lo, hi = [], []
        for i, (reading, e, limit, slack, _, _) in enumerate(rows):
            lbound = max(0, reading + z[i] - e)
            ubound = min(limit - slack if reference else 10, reading + z[i] + e)
            for name, x, error in reads:
                if name == "site.T" + str(i):
                    lbound = max(lbound, x - error)
                    ubound = min(ubound, x + error)
                if name == "zero.T" + str(i) and abs(x - z[i]) > error:
                    ubound = lbound - 1
            if lbound > ubound:
                break
            lo.append(lbound)
            hi.append(ubound)
        else:
            low.append([*lo, *z])
            high.append([*hi, *z])
            possible |= all(v <= row[2] for v, row in zip(lo, rows, strict=True))
    if not low:
        return None
    return (
        [min(col) for col in zip(*low, strict=True)],
        [max(col) for col in zip(*high, strict=True)],
        possible,
    )


def independent(seed):
    """Each action measures a correction or a site, including ties and denials."""
    rng = Random(667 + seed)
    n = rng.randint(2, 5)
    k = rng.randrange(1, n + 1)
    d = rng.choice([0, 1])
    rows = []
    for _ in range(n):
        y = rng.randint(2, 7)
        e = rng.choice([0, 1])
        guard = rng.randint(0, 2)
        rows.append(
            (
                y,
                e,
                rng.randint(y - e, y + 2) + guard,
                guard,
                rng.choice(["", 1, 3]),
                rng.choice(["", "", 2]),
            )
        )
    text = (
        HEADER
        + "\n"
        + "\n".join("T" + str(i) + "," + ",".join(map(str, row)) for i, row in enumerate(rows))
    )
    meter = dict(
        demo()[1],
        units="um",
        offset=1,
        step=d,
        budget=5,
        retest_error=rng.randrange(2),
        standard_error=rng.randrange(2),
    )
    doc = table(text, meter)
    plan = jumps.solve(text, meter, k)
    names = [kind + ".T" + str(i) for kind in ("site", "zero") for i in range(n)]
    _, reference, _ = brute(rows, 0, d, [], True)
    reports = {
        u["id"]: (reference[names.index(u["node"])] + q(u["error"]), q(u["error"]))
        for u in doc["actions"]
    }
    require(
        all(reports[k][0] == q(y) for k, y in plan["common_reports"].items()), "Other high report"
    )
    count = 0
    best = None
    for size in range(len(reports) + 1):
        for purchases in combinations(reports, size):
            count += 1
            cost = sum(a["cost"] for a in doc["actions"] if a["id"] in purchases)
            _, maxima, _ = brute(rows, k, d, [(key, *reports[key]) for key in purchases])
            success = all(maxima[i] <= row[2] for i, row in enumerate(rows))
            if set(purchases) == set(plan["batch"]) and plan["minimum_cost"] is not None:
                require(success and cost == plan["minimum_cost"], "Wrong plan")
            if success and (best is None or cost < best):
                best = cost
    require(best == plan["minimum_cost"], f"Cost at {seed}")
    model = engine.parse(doc)
    paid = [
        (
            name,
            rng.randint(-1, 1)
            if name.startswith("zero.")
            else rows[names.index(name)][0] + rng.randint(-2, 2),
        )
        for name in reports
        if rng.choice([True, False])
    ]
    raw = brute(rows, k, d, [(name, y, reports[name][1]) for name, y in paid])
    result = jumps.posterior(model, jumps.chain(doc), paid, d, k)
    if raw is None:
        require(result["status"] == "inconsistent", "False feasibility")
    else:
        lows, highs, passes = raw
        for i in range(n):
            box = result["bounds"][names[i]]
            require((box["low"], box["high"]) == (lows[i], highs[i]), f"Posterior at {seed}")
        status = (
            "forced_failure"
            if not passes
            else "covered"
            if all(highs[i] <= r[2] for i, r in enumerate(rows))
            else "still_exposed"
        )
        require(result["status"] == status, f"Wrong joint decision at {seed}")
    return plan["status"], result["status"], count


class BrokenCalibration(unittest.TestCase):
    def test_challenge_actual_jump_and_stopping(self):
        text, meter = demo()
        meter = dict(meter, budget=3)
        plan = jumps.solve(text, meter, 1)
        self.assertEqual(plan["minimum_cost"], 3)
        replay = jumps.solve(text, meter, 1, challenge=["zero.J13"])
        bad = replay["challenge"]
        self.assertEqual(bad["break_before"], ["site.J02"])
        self.assertGreater(F(bad["alternative"]["site.J01"]), 5)
        self.assertIn("site.J01", bad["violates"])
        values = [plan["common_reports"][k] for k in plan["batch"]]
        result = plan
        for i in range(1, 4):
            result = jumps.update(text, meter, 1, plan, sheet(plan, *values[:i]), sha(result))
        self.assertEqual(result["status"], "covered")
        self.assertEqual(result["spent"], 3)
        self.assertEqual(jumps.solve(text, meter, 2)["minimum_cost"], 25)
        with self.assertRaises(ValueError):
            jumps.update(text, meter, 2, plan, sheet(plan, values[0]), sha(plan))

    def test_required_jump_can_move(self):
        # Within either segment corrections agree exactly. The first and
        # last readings force a jump, but they do not locate it.
        text = HEADER + "\nA,4,0,6,1,1,1\nB,4,0,4,1,1,\nC,4,0,6,1,1,1"
        meter = dict(demo()[1], offset=1, step=0, standard_error=0)
        doc = table(text, meter)
        model = engine.parse(doc)
        readings = [("zero.A", -1), ("zero.C", 1)]
        z = jumps.posterior(model, jumps.chain(doc), readings, 0, 1)
        self.assertEqual(z["minimum_jumps"], 1)
        self.assertEqual(z["bounds"]["site.B"], {"low": 3, "high": 5, "limit": 4})
        self.assertEqual(z["status"], "still_exposed")
        self.assertEqual(
            jumps.posterior(model, jumps.chain(doc), readings, 0, 0)["status"], "inconsistent"
        )

    def test_floor_is_last_affordable(self):
        _, meter = demo()
        text = HEADER + "\nL,0,0,1,1,,1\nR,2,0,3,2,,"
        meter = dict(meter, offset=2, step="1/4", standard_error=0)
        w = window(text, meter)
        self.assertEqual((w["first_feasible"], w.get("last_affordable")), ("1", "1"))
        self.assertEqual(window(text, meter, 1)["status"], "no_affordable_step")

    def test_empty_reference_and_missing_control(self):
        text = HEADER + "\nX,5,0,5,0,,\nY,5,0,5,0,,1"
        _, meter = demo()
        self.assertEqual(jumps.solve(text, meter, 1)["status"], "insufficient_menu")
        self.assertEqual(
            jumps.solve(text.replace(",5,0,,", ",5,1,,"), meter, 1)["status"], "no_reference"
        )

    def test_unsupported_window_size(self):
        _, meter = demo()
        text = HEADER + "\n" + "\n".join(f"J{i},4.93,.01,5,.20,1," for i in range(129))
        self.assertEqual(window(text, meter, 1)["status"], "unresolved")

    def test_exhaustive_small_panels(self):
        for seed in range(12):
            with self.subTest(seed=seed):
                independent(seed)


if __name__ == "__main__":
    totals = Counter()
    for j in range(80):
        price, assessment, n = independent(j)
        totals["proposals_" + price] += 1
        totals["outcomes_" + assessment] += 1
        totals["purchase_sets"] += n
    print(dict(sorted(totals.items())))
