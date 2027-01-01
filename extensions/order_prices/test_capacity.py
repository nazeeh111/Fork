"""Check the inverse against arbitrary small, separately priced job sets."""

from __future__ import annotations

import unittest
from fractions import Fraction as F
from unittest.mock import patch

from extensions.order_margin.test_order_margin import release
from fork.io import q

from .capacity import capacity
from .panel import assess


class Capacity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.single = release()
        cls.rows = [
            cls.single,
            release("0.01"),
            release("0.03"),
            release("0.12"),
            release(budget=2),
        ]
        cls.inputs = dict(basis="Separate synthetic replicas", slack_mohm="200")

    def test_conflict_and_empty_interval(self):
        jobs = {"first": self.single, "second": self.rows[3]}
        result = capacity(jobs, budget=2, costs=dict.fromkeys(jobs, 1), **self.inputs)
        self.assertEqual(result["minimum_reference_spread_mohm"], "40")
        self.assertEqual(q(result["maximum_spread_mohm"]), F(140, 3))
        self.assertEqual(result["strictly_above"]["status"], "insufficient_menu")

    def test_worst_case_price_and_quotas(self):
        for jobs in [
            dict(a=self.single),
            dict(a=self.single, b=self.rows[1]),
            dict(a=self.rows[4], b=self.rows[2], c=self.rows[1]),
            dict(a=self.rows[3], b=self.single),
            dict(a=self.rows[4], b=self.rows[4]),
        ]:
            costs = {k: 2**j for j, k in enumerate(jobs)}
            for budget in (0, 1, 2, 3, 4, 6, 8, 11, 13, 20):
                kw = dict(self.inputs, costs=costs, budget=budget)
                bound = capacity(jobs, **kw)
                lo = q(bound["minimum_reference_spread_mohm"])
                hi = bound.get("maximum_spread_mohm")
                self.assertIn(bound["status"], ["priced", "insufficient"])
                levels = {F(0), lo, lo + F(1, 10000), F(20), F(35), F(40), F(50), F(80), F(1000)}
                if hi not in (None, "unlimited"):
                    levels.update([q(hi), q(hi) + F(1, 100000)])
                for level in levels:
                    z = assess(jobs, spread_mohm=level, **kw)
                    eligible = (
                        hi is not None and level >= lo and (hi == "unlimited" or level <= q(hi))
                    )
                    self.assertEqual(z["status"] in ("needs_evidence", "retained"), eligible)
                if hi is not None:
                    self.assertEqual(bound["supporting_quote"], assess(jobs, spread_mohm=hi, **kw))

    def test_unresolved_on_resource_limit(self):
        with patch("extensions.order_prices.capacity.cutoffs", return_value=None):
            z = capacity(
                dict(a=self.single, b=self.single), costs=dict(a=1, b=1), budget=2, **self.inputs
            )
        self.assertEqual(z["status"], "unresolved")
        self.assertNotIn("maximum_spread_mohm", z)

    def test_no_new_measurements_for_zero_residual(self):
        kw = dict(self.inputs, slack_mohm="0", budget=0, costs={"a": 1, "b": 5})
        z = capacity({"a": self.single, "b": self.rows[3]}, **kw)
        self.assertEqual(z["maximum_spread_mohm"], "unlimited")
        self.assertEqual(z["minimum_reference_spread_mohm"], "40")
        self.assertEqual(z["supporting_quote"]["status"], "retained")


if __name__ == "__main__":
    unittest.main()
