from __future__ import annotations

import itertools
import random
import unittest
from dataclasses import replace

from fork.frontier import (
    check_frontier,
    frontier,
    parse,
    reduced,
    schedule,
)
from fork.io import Q, q, read
from fork.model import Action
from tools.cases import ROOT

from .test_kernel import receipt


class PriceFrontier(unittest.TestCase):
    def test_price_breaks(self):
        x = receipt("contact")
        proof = read(ROOT / "results/contact/frontier.json")
        steps = check_frontier(x, proof)["stages"]
        self.assertEqual([s["minimum"] for s in steps], [1, 2, 7, 9, 12])
        self.assertEqual(
            [z["through"] for z in steps], ["1/260", "24/325", "11/100", "3/20", "infinite"]
        )
        for stage, after in itertools.pairwise(steps):
            for r, cost in [
                (q(stage["through"]), stage["minimum"]),
                (q(stage["through"]) + q("1e-10"), after["minimum"]),
            ]:
                d = frontier(x, radius=r)["query"]
                self.assertEqual(d["selection"]["minimum"], cost)
                self.assertGreater(q(d["cheaper_counterexample"]["width_mW"]), 4)
                self.assertLessEqual(q(d["width_upper_mW"]), 4)
        proof["stages"][0]["minimum"] = 0
        with self.assertRaises(ValueError):
            check_frontier(x, proof)

    def test_reject_unsupported(self):
        with self.assertRaises(ValueError):
            frontier(receipt("rail"))
        with self.assertRaises(ValueError):
            frontier(receipt("contact"), radius=-1)

    def test_random_costs(self):
        # Cross-check DP and closed switching points against every permitted subset.
        t = parse(receipt("contact"))
        rng = random.Random(381)
        for _ in range(45):
            acts = tuple(
                Action(
                    "test-" + str(j),
                    rng.randrange(1, 10),
                    tuple((i, Q(rng.randrange(50), 100)) for i in [0, 2, 4, 5] if rng.randrange(2)),
                    True,
                    "example",
                )
                for j in range(6)
            )
            z = replace(t, m=replace(t.m, menu=acts))
            steps = schedule(z, reduced(z))
            for rho in (Q(0), Q(1, 1000), Q(1, 25), Q(2, 10), Q(1), Q(10)):
                row = next(s for s in steps if s["through"] == "infinite" or rho <= s["through"])
                costs = []
                for pattern in itertools.product((0, 1), repeat=len(acts)):
                    subset = [a for a, include in zip(acts, pattern, strict=True) if include]
                    # Report overlap limits on the common contact.
                    lim = {
                        i: min(
                            [2 * e for a in subset for k, e in a.errors if k == i], default=Q(1000)
                        )
                        for i in (0, 2, 4)
                    }
                    base = min(z.b - z.a, *lim.values())
                    width = 9 * min(lim[0], base + 2 * rho) + 4 * min(lim[2], base + 2 * rho)
                    if width <= 4:
                        costs.append(sum(a.cost for a in subset))
                self.assertEqual(row["minimum"], min(costs, default="infinite"))

    def test_analytic_matches_generic_search(self):
        from fork.expand import replay

        p = ROOT / "results/contact/samples"
        parent = receipt("contact")
        count = 0
        for f in sorted(p.glob("*.json")):
            record = read(f)
            child = record["certificate"]
            if q(record["radius"]):
                r = replay(parent, record["radius"], child)
            else:
                self.assertEqual(parent, child)
                r = parent["result"]
            price = frontier(parent, radius=record["radius"])["query"]["selection"]["minimum"]
            self.assertEqual(r["plan"]["fixed_minimum"], price)
            self.assertEqual(r["plan"]["adaptive_lower"], price)
            count += 1
        self.assertGreaterEqual(count, 14)
