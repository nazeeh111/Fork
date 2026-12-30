"""Independent constructions and counterfactual checks for the pulse adapter."""

from __future__ import annotations

import unittest
from random import Random
from unittest.mock import patch

from bench.pulse import question, trial
from fork.check import check
from fork.io import Q, q, sha
from fork.operations import dispatch
from fork.pulse import endpoint, plan
from fork.step import check_endpoint, check_plan
from tools.read_pulses import Run


def fixture():
    return dict(
        question("step", dict(rest_mv="3770", pilot_mv="3430"), 5),
        source="synthetic",
        condition="step model test",
        reference="synthetic fixture",
    )


def sample(s, j, mv):
    return dict(step=j, mv=str(mv), reference="fixture", question=sha(s))


class Pulse(unittest.TestCase):
    def test_tight_price_without_generator(self):
        s = fixture()
        a = plan(s)
        r = a["result"]
        self.assertEqual((r["status"], r["step"], r["minimum"]), ("request", 8, 7))
        self.assertEqual(
            [e["status"] for e in r["comparisons"]],
            ["overlap", "overlap", "separates", "separates"],
        )
        with patch("fork.pulse.inverse", side_effect=RuntimeError):
            self.assertEqual(check_plan(s, a), r)
        row = a["proof"][0]
        old = row["pass"]["witness"][0]
        row["pass"]["witness"][0] = [["relax", 1, "340"]]
        with self.assertRaises(ValueError):
            check_plan(s, a)
        row["pass"]["witness"][0] = old
        a["result"]["minimum"] = 1
        with self.assertRaises(ValueError):
            check_plan(s, a)
        with self.assertRaises(ValueError):
            check_plan(dict(s, reference="different"), plan(s))

    def test_permissions_and_guard(self):
        s = fixture()
        s["actions"][2]["permitted"] = False
        self.assertEqual(plan(s)["result"]["step"], 12)
        self.assertEqual(plan(dict(s, budget=3))["result"]["status"], "over_budget")
        with self.assertRaises(ValueError):
            endpoint(s, sample(s, 8, 3410))
        s["actions"][3]["permitted"] = False
        self.assertEqual(plan(s)["result"]["status"], "indistinguishable")
        self.assertEqual(plan(dict(s, actions=[]))["result"]["status"], "indistinguishable")
        with self.assertRaises(ValueError):
            plan(dict(s, target_error_mv=100))
        with self.assertRaises(ValueError):
            plan(dict(s, source="permissioned"))
        t = dict(s, pilot_mv=3260)
        self.assertEqual(plan(t)["result"]["status"], "pass_margin_impossible")
        self.assertEqual(endpoint(t)["result"]["status"], "ambiguous")

    def test_replay_and_contradictions(self):
        s = fixture()
        for v, expected in [
            (3420, "verified"),
            (3300, "ambiguous"),
            (3150, "falsified"),
            (3500, "inconsistent"),
            (2710, "inconsistent"),
        ]:
            o = sample(s, 2 if v == 2710 else 8, v)
            d = endpoint(s, o)
            self.assertEqual(check(d)["status"], expected)
            self.assertEqual(check_endpoint(s, d, o)["status"], expected)
            with self.assertRaises(ValueError):
                check_endpoint(s, d, dict(o, mv=v + 2))
        for v, status in (
            (3500, "ambiguous"),
            (3770, "verified"),
            (3090, "falsified"),
            (3781, "inconsistent"),
        ):
            self.assertEqual(check(endpoint(dict(s, pilot_mv=v)))["status"], status)

    def test_noiseless_boundaries(self):
        s = dict(fixture(), pilot_error_mv=0, target_error_mv=0)
        for a in s["actions"]:
            a["error_mv"] = 0
        d = plan(s)
        self.assertEqual(check_plan(s, d)["step"], 8)
        for row in d["result"]["comparisons"]:
            if row["status"] == "overlap":
                self.assertIsNotNone(row["common_report_mv"])
        for j in [2, 4, 8, 12]:
            for y in [3430, 3243, 3100, 3770 - 340 * j]:
                o = sample(s, j, y)
                result = check_endpoint(s, endpoint(s, o), o)
                self.assertLess(q(result["claim"]["gap_upper"]["min"]), Q(1, 1000))
        # With fixed mass 100 and four steps, the passing world s4=100
        # and failing world s4=160 permit exactly one common report at 110.
        a = dict(step=2, cost=1, error_mv=10, permitted=True, reason="artifact")
        t = dict(s, rest_mv=400, pilot_mv=300, minimum_mv=270, guard_mv=30, horizon=4, actions=[a])
        self.assertEqual(plan(t)["result"]["status"], "indistinguishable")
        a["error_mv"] = "9.999999"
        self.assertEqual(plan(t)["result"]["status"], "request")

    def test_random_mixed_steps(self):
        r = Random(1976)
        for _ in range(25):
            n = r.randint(3, 22)
            j = r.randint(2, n - 1)
            modes = [(Q(r.randrange(11), 10), r.randrange(1, 120)) for _ in range(4)]

            def drop(k, modes=modes):
                return sum(w * sum(x**i for i in range(k)) for x, w in modes)

            s = dict(
                fixture(),
                horizon=n,
                pilot_mv=str(3770 - drop(1) + r.randint(-5, 5)),
                actions=[dict(step=j, cost=1, error_mv=5, permitted=True, reason="fixture")],
            )
            check_plan(s, plan(s))
            v = 3770 - drop(j) + r.randint(-5, 5)
            y = drop(n) + r.randint(-5, 5)
            o = sample(s, j, v)
            lo, hi = map(q, check_endpoint(s, endpoint(s, o), o)["claim"]["outer"])
            self.assertLessEqual(lo, y)
            self.assertGreaterEqual(hi, y)

    def test_agent_and_raw_masks(self):
        s = fixture()
        a = dispatch({"op": "pulse-plan", "args": {"spec": s}})
        self.assertEqual(
            dispatch({"op": "pulse-plan-check", "args": {"spec": s, "document": a}})["step"], 8
        )
        o = trial(s, 8, {"mv": 3420})
        doc = dispatch({"op": "pulse", "args": dict(spec=s, sample=o)})
        self.assertEqual(
            dispatch({"op": "pulse-check", "args": dict(spec=s, sample=o, receipt=doc)})["status"],
            "verified",
        )
        raw = dict(Time=[i / 10 for i in range(90)], Voltage=[3.7] * 90, Current=[-2.9] * 90)
        r = Run(raw, -10, 1, 1, 86)
        pilots = r.pilot()
        reading = r.followup(4)
        raw["Voltage"][81] = 1.5
        self.assertEqual(pilots, r.pilot())
        self.assertEqual(reading, r.followup(4))
        self.assertEqual(r.endpoint()["mv"], "1500.0")
        with self.assertRaises(ValueError):
            r.followup(16)
        shortened = Run(raw, -10, 1, 1, 16)
        self.assertIsNone(shortened.followup(4))
        self.assertIsNone(shortened.endpoint()["mv"])
