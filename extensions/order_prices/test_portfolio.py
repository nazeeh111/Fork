"""Exact controls for arbitrary measured histories, precision, prices and quotas."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from fractions import Fraction as F
from itertools import combinations, product
from pathlib import Path
from random import Random
from unittest.mock import patch

from extensions.order_margin.test_order_margin import release, save_case
from fork.io import read

from .panel import allocate, assess, main, prepare
from .transfer import History, Site, capacity, curve, exhaustive, optimum, plan, price


def oracle(blocks, counts, spread):
    menus = []
    for needs, tests in blocks:
        choices = []
        for length in range(len(tests) + 1):
            for labels in combinations(tests, length):
                if all(
                    any(
                        tests[j][0] + (0 if j == k else spread) <= b
                        for j in labels
                        if j == k or spread is not None
                    )
                    for k, b in needs.items()
                ):
                    choices.append((sum(tests[j][1] for j in labels), labels))
        menus.append(choices)
    values = []
    for paths in product(*menus):
        if all(sum(j in route for _, route in paths) <= counts[j] for j in counts):
            values.append(sum(x for x, _ in paths))
    return min(values, default=None)


class PanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = release()

    def assess(self, records, spread, costs=None, budget=8):
        return assess(
            records,
            basis="Synthetic fixed-contrast fixture",
            costs=costs or dict.fromkeys(records, 1),
            slack_mohm=200,
            spread_mohm=spread,
            budget=budget,
        )

    def test_conflict_threshold_and_no_vacuous_success(self):
        trials = dict(a=self.r, b=release("0.12"))
        no = self.assess(trials, "39.999999")
        self.assertEqual(no["status"], "no_shared_reference")
        self.assertEqual(no["required_reference_spread_mohm"], "40")
        self.assertGreater(F(no["conflict"]["lower_ohm"]), F(no["conflict"]["upper_ohm"]))
        self.assertEqual(self.assess(trials, 40)["minimum_cost"], 2)
        limited = self.assess(trials, 50)
        self.assertEqual(limited["status"], "insufficient_menu")
        self.assertEqual({site["job"] for site in limited["uncovered"]}, {"b"})

    def test_weighted_purchase_and_strict_threshold(self):
        inputs = dict(a=self.r, b=self.r)
        costs = dict(a=7, b=2)
        saved = self.assess(inputs, F(140, 3), costs)
        self.assertEqual(
            (saved["status"], saved["minimum_cost"], saved["resets"]), ("needs_evidence", 4, 6)
        )
        self.assertTrue(
            all(r["job"] == "b" and r["covers"] == ["a", "b"] for r in saved["proposed"])
        )
        changed = self.assess(inputs, F(140, 3) + F(1, 100000), costs)
        self.assertEqual((changed["status"], changed["minimum_cost"]), ("over_budget", 18))
        self.assertEqual(self.assess(inputs, "unlimited", costs)["minimum_cost"], 18)

    def test_role_of_counts(self):
        cheap = release(budget=2)
        x = self.assess(dict(a=cheap, b=self.r), 0, dict(a=1, b=3))
        self.assertEqual(
            (x["status"], x["method"], x["minimum_cost"]), ("needs_evidence", "count_quotas", 4)
        )
        self.assertEqual({r["job"] for r in x["proposed"]}, {"a", "b"})
        denied = release(budget=1)
        self.assertEqual(self.assess(dict(a=denied, b=denied), 0)["status"], "insufficient_quota")

    def test_incompatible_assumptions(self):
        with self.assertRaisesRegex(ValueError, "retention"):
            prepare(dict(a=self.r, b=release(retention=["1/4", "3/4"])))
        with self.assertRaisesRegex(ValueError, "clock"):
            prepare(dict(a=self.r, b=replace(self.r, task=replace(self.r.task, period=10))))
        with self.assertRaises(ValueError):
            self.assess(dict(a=self.r), 0, dict(a=True))
        with self.assertRaises(ValueError):
            self.assess(dict(a=self.r), -1)

    def test_weighted_optimum_matches_subsets(self):
        rng = Random(7189)
        for _ in range(1500):
            jobs = [str(n) for n in range(rng.randrange(1, 9))]
            b = {j: rng.randrange(1, 12) for j in jobs if rng.randrange(5)}
            offers = {
                j: (rng.randrange(0, 10), rng.randrange(1, 13)) for j in jobs if rng.randrange(5)
            }
            s = rng.choice([0, 1, 2, 4, 8, None])
            best, items = optimum(b, offers, s)
            self.assertEqual(best, exhaustive(b, offers, s))
            if best is not None:
                self.assertEqual(best, sum(offers[j][1] for j in items))
                self.assertTrue(
                    all(
                        any(
                            (i == j and offers[j][0] <= bound)
                            or (s is not None and offers[j][0] + s <= bound)
                            for j in items
                        )
                        for i, bound in b.items()
                    )
                )

    def test_quota_dp_enumeration_and_abort(self):
        rng = Random(8171)
        jobs = "abc"
        for _ in range(240):
            blocks = []
            for _ in range(3):
                b = {j: rng.randrange(2, 12) for j in jobs if rng.randrange(5)}
                tests = {
                    j: (rng.randrange(1, 8), rng.randrange(1, 6)) for j in jobs if rng.randrange(6)
                }
                blocks.append((b, tests))
            s = rng.choice([0, 1, 3, None])
            counts = {k: rng.randrange(4) for k in jobs}
            answer = allocate(blocks, counts, s)
            self.assertEqual(answer.get("cost"), oracle(blocks, counts, s))
        z = allocate([({"a": 9}, {"a": (1, 1), "b": (1, 5)})], {"a": 0, "b": 1}, 1, limit=0)
        self.assertEqual(z["status"], "unresolved")
        self.assertNotIn("chosen", z)

    def test_no_quadratic_table_needed_for_many_clients(self):
        names = [f"c{i}" for i in range(20000)]
        needs = dict.fromkeys(names, 10)
        offers = {n: (1, i + 1) for i, n in enumerate(names)}
        self.assertEqual(optimum(needs, offers, 9), (1, ("c0",)))
        amount, query = optimum(needs, offers, 10)
        self.assertEqual(amount, 200010000)
        self.assertEqual(len(query), 20000)

    def test_monotone_price_curve(self):
        rng = Random(5271)
        for _ in range(35):
            sites = tuple(
                Site(f"u{i}", 3, F(1 + rng.randrange(20), 1000), F(0), None, True, F(2))
                for i in range(4)
            )
            h = History("example", (F(3),), F(0), None, sites)
            c = curve([h], F(1))
            for v in (0, 1, 2, 4, 9, 11, 15, 30):
                s = F(v, 1000)
                self.assertEqual(price(c, s), plan(h, F(1), s, audit=True)[0])
            for k in range(1, 5):
                b = capacity(c, k)
                if not isinstance(b, str):
                    self.assertLessEqual(price(c, b / 1000), k)
                    self.assertGreater(price(c, b / 1000 + F(1, 1000000)), k)

    def test_cli_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp)
            step = save_case(job)
            file = job / "panel.json"
            args = [
                "panel",
                "--job",
                "first",
                str(job),
                str(step),
                "2",
                "--job",
                "second",
                str(job),
                str(step),
                "1",
                "--budget",
                "2",
                "--basis",
                "Synthetic replay",
                "--slack-mohm",
                "200",
                "--spread-mohm",
                "0",
                "--gate",
            ]
            for flag in ("--out", "--check"):
                with (
                    patch.object(sys, "argv", [*args, flag, str(file)]),
                    contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO())),
                ):
                    self.assertEqual(main(), 1)
            data = read(file)
            self.assertEqual(data["minimum_cost"], 2)
            data["status"] = "retained"
            file.write_text(json.dumps(data))
            with (
                patch.object(sys, "argv", [*args, "--check", str(file)]),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit) as exc,
            ):
                main()
            self.assertEqual(exc.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
