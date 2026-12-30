from __future__ import annotations

from copy import deepcopy
from importlib.util import find_spec
from itertools import combinations
from random import Random
from unittest import TestCase, skipUnless
from unittest.mock import patch

from fork.io import q
from fork.shape import solve
from fork.shape_check import check


def spec(values, error=5, limit=200, guard=40, end=10, times=None):
    idx = times or range(1, len(values) + 1)
    return dict(
        format="fork.shape/1",
        reference="synthetic regression",
        condition="test step",
        unit="mV",
        source="synthetic",
        limit=limit,
        horizon=end,
        target_error=error,
        instrument_error=error,
        guard=guard,
        budget=end,
        history=[
            dict(at=t, value=v, error=error, cost=t) for t, v in zip(idx, values, strict=True)
        ],
        actions=[
            dict(at=t, cost=t, permitted=True, reason="test") for t in range(max(idx) + 1, end)
        ],
    )


def read(x):
    return check(x, solve(x))


class Shapes(TestCase):
    def test_independent_replay(self):
        for x in (
            spec([90]),
            spec([100, 120, 127]),
            spec([95, 120, 50]),
            spec([10, 4, 95]),
            spec([25], limit=-30),
            spec([115, 135], times=[2, 3], end=14),
        ):
            proof = solve(x)
            with (
                patch("fork.shape.hull", side_effect=AssertionError),
                patch("fork.shape.failure_curve", side_effect=AssertionError),
            ):
                check(x, proof)
            fake = deepcopy(proof)
            fake["result"]["status"] = "counterfeit"
            with self.assertRaises(ValueError):
                check(x, fake)

    def test_correction_and_chord(self):
        d = read(spec([10, 50], error=0))
        self.assertEqual(d["status"], "inconsistent")
        self.assertEqual(d["minimum_additional_error"], "10")
        self.assertEqual(read(spec([20, 10], error=0))["minimum_additional_error"], "5")
        sharp = read(spec([100, 121, 133], error=0))
        self.assertEqual(list(map(q, sharp["intrinsic"])), [133, 217])

    def test_age_order_and_equality(self):
        # Last sample can touch both boxes at t=8. Equality never separates.
        x = spec([50], error=5, limit=200, guard=40, end=10)
        price = read(x)["plan"]
        self.assertTrue(q(price["at"]) > q(price["strictly_after"]))
        last = int(q(price["at"]))
        x["actions"] = [a for a in x["actions"] if a["at"] < last]
        self.assertEqual(read(x)["plan"]["status"], "indistinguishable")
        x = spec([0], error=1, limit=20, guard=10, end=40)
        x["actions"][-1]["cost"] = 1
        self.assertEqual(read(x)["plan"]["minimum"], 1)
        x["actions"][-1]["permitted"] = False
        self.assertGreater(read(x)["plan"]["minimum"], 1)
        x["budget"] = 0
        self.assertEqual(read(x)["plan"]["status"], "over_budget")

    def test_no_free_correction_or_cost_change(self):
        a = spec([100, 10], error=1)
        z = solve(a)
        z["proof"]["radius"] = 1
        with self.assertRaises(ValueError):
            check(a, z)
        x = spec([50])
        t = solve(x)
        t["proof"]["lower"]["through"] = 1
        with self.assertRaises(ValueError):
            check(x, t)
        x["actions"][2]["permitted"] = False
        with self.assertRaises(ValueError):
            check(x, solve(spec([50])))

    def test_prices_by_exhaustion(self):
        rnd = Random(231491)
        for _ in range(200):
            n = rnd.randint(1, 6)
            v = rnd.randint(1, 40)
            xs = [v * i + rnd.randint(-2, 2) for i in range(1, n + 1)]
            x = spec(xs, error=3, limit=rnd.randint(10, 420))
            for r in x["history"]:
                r["cost"] = rnd.randint(1, 8)
            full = read(x)
            support = full["sufficient_history"]
            if not support:
                continue
            # Every conclusive strict subset is compared at its own cost.
            prices = []
            for length in range(1, n + 1):
                for batch in combinations(x["history"], length):
                    y = dict(x, history=list(batch), actions=[])
                    if read(y)["status"] == full["status"]:
                        prices.append(sum(a["cost"] for a in batch))
            self.assertEqual(min(prices), support["cost"])

    @skipUnless(find_spec("scipy"), "Independent numerical reference")
    def test_linear_reference(self):
        from warnings import catch_warnings, simplefilter

        import numpy as np
        from scipy.optimize import linprog

        rng = Random(32801)
        for _ in range(90):
            times = sorted(rng.sample(range(1, 14), rng.randint(1, 6)))
            eps = rng.randrange(0, 9)
            level = rng.randrange(5, 40)
            x = spec(
                [int(level * i**0.65) + rng.randint(-8, 8) for i in times],
                times=times,
                limit=rng.randrange(30, 220),
                error=eps,
                end=14,
            )
            result = read(x)

            # Variables are the fourteen nonnegative decreasing increments.
            # Contrast with the exact construction, which uses chords.
            def oracle(goal, run=x):
                cost = np.r_[np.full(14, goal), int(goal == 0)]
                rows = []
                limits = []
                for i in range(13):
                    d = np.zeros(15)
                    d[i] = -1
                    d[i + 1] = 1
                    rows.append(d)
                    limits.append(0)
                for obs in run["history"]:
                    for sign in (1, -1):
                        d = np.zeros(15)
                        d[: obs["at"]] = sign
                        d[-1] = -1
                        rows.append(d)
                        limits.append(obs["error"] + obs["value"] * sign)
                with catch_warnings():
                    simplefilter("ignore")
                    return linprog(
                        cost,
                        A_ub=rows,
                        b_ub=limits,
                        bounds=[(0, None)] * 14 + [(0, 0 if goal else None)],
                        method="highs-ds",
                        options={"threads": 1},
                    )

            if result["status"] == "inconsistent":
                self.assertAlmostEqual(float(q(result["minimum_additional_error"])), oracle(0).fun)
            else:
                a, b = map(q, result["intrinsic"])
                self.assertAlmostEqual(float(a), oracle(1).fun)
                self.assertAlmostEqual(float(b), -oracle(-1).fun)
