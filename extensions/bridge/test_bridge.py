"""Mixed checks for calibration, release, impossibility and exact price."""

import unittest
from copy import deepcopy
from fractions import Fraction as F
from unittest.mock import patch

from fork.io import encode, loads, sha

from .check import check
from .engine import cover, solve, update
from .fixture import HEADER, demo, table
from .window import window


def offer(name, cost=1, error=0):
    return dict(id=name, node=name, error=error, cost=cost, permitted=True)


def device():
    return dict(
        format="fork.bridge/1",
        units="um",
        nodes={"left": [-10, 5], "right": [-10, 6]},
        links=[dict(left="right", right="left", lower=-3, upper=-1)],
        reference={"left": 0},
        targets={"right": 0},
        actions=[offer("left", 7, "1/2"), dict(offer("right"), permitted=False)],
        budget=7,
    )


def sheet(plan, *values):
    return dict(
        format="fork.bridge-returns/1",
        parent=sha(plan),
        readings=[
            dict(id=k, value=v, reference="Test only")
            for k, v in zip(plan["batch"], values, strict=False)
        ],
    )


class Proof(unittest.TestCase):
    def test_signed_edge_and_equality(self):
        d = device()
        plan = solve(d, challenge=[])
        self.assertEqual(check(d, plan, challenge=[]), "needs_evidence")
        self.assertEqual(plan["challenge"]["alternative"]["right"], "4")
        self.assertEqual(plan["minimum_cost"], 7)
        self.assertEqual(plan["coverage"], {"left": ["right"]})
        self.assertEqual(solve(dict(d, budget=6))["status"], "over_budget")
        d["targets"]["right"] = "-1/4"
        d["reference"]["left"] = 1
        self.assertEqual(solve(d)["status"], "invalid_reference")
        d["reference"]["right"] = "-1/4"
        p = solve(d)
        self.assertEqual(check(d, p), "insufficient_menu")
        self.assertEqual(p["obstruction"]["violates"], ["right"])
        self.assertNotIn("next", p)

    def test_denial_and_replay(self):
        d = device()
        for wrong in [["right"], ["left", "left"], ["missing"]]:
            with self.assertRaises(ValueError):
                solve(d, challenge=wrong)
        p = solve(d)
        with patch("extensions.bridge.engine.cover", side_effect=AssertionError):
            self.assertEqual(check(d, p), "needs_evidence")
        with self.assertRaises(ValueError):
            check(dict(d, budget=8), p)
        for alter in [
            dict(minimum_cost=6),
            dict(batch=[]),
            dict(coverage={}),
            dict(common_reports={}),
        ]:
            with self.assertRaises(ValueError):
                check(d, dict(p, **alter))
        z = deepcopy(p)
        z["greatest"] = {"left": "0", "right": "-1"}
        with self.assertRaisesRegex(ValueError, "tight path"):
            check(d, z)

    def test_weighted_cover_with_shared_alternatives(self):
        # Three probes. Each reaches two sites. No one probe can clear all three.
        d = device()
        d.update(
            nodes={k: [0, 2] for k in "abcdef"},
            actions=[offer("a", 3), offer("b", 3), offer("c", 5)],
            targets=dict.fromkeys("def", 0),
            reference=dict.fromkeys("abc", 0),
            links=[
                dict(left=u, right=v, lower=-2, upper=0)
                for u, adjacent in zip("def", ["ab", "bc", "ac"], strict=True)
                for v in adjacent
            ],
        )
        plan = solve(d, challenge=["a"])
        self.assertEqual(check(d, plan, challenge=["a"]), "needs_evidence")
        self.assertEqual(plan["batch"], ["a", "b"])
        self.assertEqual(plan["minimum_cost"], 6)
        self.assertEqual(plan["challenge"]["violates"], ["e"])
        for key in list(plan["lower_certificate"]):
            bad = deepcopy(plan)
            bad["lower_certificate"][key] += 1
            with self.assertRaises(ValueError):
                check(d, bad, challenge=["a"])
        self.assertEqual(check(d, loads(encode(plan)), challenge=["a"]), "needs_evidence")

    def test_no_inference_from_empty_or_unsafe_class(self):
        d = device()
        self.assertEqual(solve(dict(d, reference={"left": -11}))["status"], "invalid_reference")
        self.assertEqual(solve(dict(d, reference={"left": 2}))["status"], "invalid_reference")
        p = solve(dict(d, reference={"left": -11}, targets={"right": 5}))
        self.assertEqual(p["status"], "covered")
        self.assertIsNone(p["minimum_cost"])
        self.assertEqual(p["reference_error"], "empty")
        with self.assertRaises(ValueError):
            check(d, p)

    def test_contradiction_negative_cycle_and_forced_failure(self):
        d = device()
        p = solve(dict(d, nodes={"left": [3, 5], "right": [1, 6]}))
        self.assertEqual(p["status"], "forced_failure")
        self.assertEqual(p["forced"], ["right"])
        d["links"] += [dict(left="left", right="right", lower=-2, upper=0)]
        self.assertEqual(solve(d)["conflict"]["reason"], "negative_cycle")
        d = device()
        d["nodes"]["left"] = [-10, -10]
        self.assertEqual(solve(d)["conflict"]["reason"], "incompatible_bounds")

    def test_resource_exhaustion(self):
        from .engine import Exhausted

        with self.assertRaises(Exhausted):
            cover(["x"], {"a": ["x"], "b": ["x"]}, {"a": offer("a"), "b": offer("b")}, limit=0)
        with patch("extensions.bridge.engine.cover", side_effect=Exhausted):
            p = solve(device())
            self.assertEqual(p["status"], "unresolved")
            self.assertNotIn("next", p)
            self.assertIsNone(p["minimum_cost"])

    def test_refuses_malformed_inputs(self):
        d = device()
        for change in [
            dict(actions=[offer("left"), offer("left")]),
            dict(actions=[offer("left", True)]),
            dict(targets={"other": 0}),
            dict(reference={}),
            dict(nodes={"x": [1, 0]}),
            dict(budget=True),
            dict(source="hardware"),
            dict(actions=[offer("left", error=-1)]),
        ]:
            with self.assertRaises(ValueError):
                solve(dict(d, **change))


class Decisions(unittest.TestCase):
    def test_first_decision_and_no_rewrite(self):
        d = dict(
            device(),
            links=[],
            targets={"right": 0, "left": 0},
            reference={"right": -1, "left": -1},
            actions=[offer("left"), offer("right")],
        )
        p = solve(d)
        initial = update(d, p, sheet(p, -1), sha(p))
        self.assertEqual(initial["status"], "incomplete")
        after = update(d, p, sheet(p, -1, -2), sha(initial))
        self.assertEqual((after["status"], after["spent"]), ("covered", 2))
        for values, pin in [([-2, -2], sha(initial)), ([-1, -2], sha(p)), ([-1], sha(initial))]:
            with self.assertRaisesRegex(ValueError, "digest"):
                update(d, p, sheet(p, *values), pin)
        for y, status in [(1, "forced_failure"), (100, "inconsistent")]:
            early = update(d, p, sheet(p, y), sha(p))
            self.assertEqual((early["status"], early["spent"]), (status, 1))
            with self.assertRaisesRegex(ValueError, "terminal"):
                update(d, p, sheet(p, y, -2), sha(early))

    def test_abort_permissioned_parser(self):
        def grant(key):
            return dict(
                raw_sha256=sha(key),
                quality_checked=True,
                calibration="Fixture",
                local_permission="Parser test",
            )

        d = dict(device(), source="permissioned", basis="Parser test", approval=grant(0))
        p = solve(d)
        obs = sheet(p, 0)
        row = obs["readings"][0]
        row.pop("value")
        row["abort"] = "Stopped"
        for g in [None, grant(0)]:
            row["approval"] = g
            with self.assertRaises(ValueError):
                update(d, p, obs, sha(p))
        row["approval"] = grant(1)
        result = update(d, p, obs, sha(p))
        self.assertEqual((result["status"], result["spent"]), ("aborted", 7))

    def test_demo_decisions_and_failure_outside_calibration(self):
        text, meter = demo()
        d = table(text, meter)
        p = solve(d)
        self.assertEqual(p["batch"], ["zero.J13"])
        self.assertEqual(
            solve(d, challenge=["site.J13"])["challenge"]["violates"], ["site.J01", "site.J25"]
        )
        for x, status in [
            ("-0.12", "covered"),
            (0, "still_exposed"),
            ("0.16", "forced_failure"),
            ("0.6", "inconsistent"),
        ]:
            self.assertEqual(update(d, p, sheet(p, x), sha(p))["status"], status)
        # Offset change just beyond the assumed bound can cause false assurance.
        bad = F("4.93") - F("0.12") + 12 * F("0.017")
        self.assertGreater(bad, 5)
        wider = table(text, dict(meter, step="0.017"))
        with self.assertRaises(ValueError):
            update(wider, p, sheet(p, "-0.12"), sha(p))
        self.assertEqual(solve(wider)["status"], "over_budget")


class Drift(unittest.TestCase):
    def test_exact_upper_endpoint(self):
        text, meter = demo()
        win = window(text, meter)
        self.assertEqual(win["first_feasible"], "0")
        self.assertEqual(win["last_affordable"], "1/80")
        self.assertEqual(win["at_boundary"]["minimum_cost"], 1)
        self.assertEqual(win["above_boundary"]["minimum_cost"], 2)
        self.assertEqual(win["above_boundary"]["challenge"]["violates"], ["site.J01", "site.J25"])
        unlinked = table(text, dict(meter, step=1))
        self.assertEqual(solve(unlinked)["minimum_cost"], 25)

    def test_nonzero_floor_and_nondyadic_limit(self):
        # Four temperature channels. One calibration on the first channel.
        text = HEADER + "\n" + "\n".join(f"T{k},5,0,6,1,,{1 if k == 0 else ''}" for k in range(4))
        _, meter = demo()
        contract = dict(meter, units="K", range=[0, 10], offset=2, standard_error=0)
        win = window(text, contract)
        self.assertEqual(win["last_affordable"], "1/3")
        first = HEADER + "\nA,0,0,3,1,,1\nB,3,0,2,0,1,"
        win = window(first, dict(contract, budget=3, retest_error=0))
        self.assertEqual(win["first_feasible"], "1")
        self.assertEqual(win["status"], "unlimited")

    def test_forbidden_actions_and_empty_class(self):
        _, meter = demo()
        first = HEADER + "\nA,5,0,6,2,,"
        self.assertEqual(window(first, meter)["status"], "no_reference")
        second = HEADER + "\nA,5,0,5,0,,"
        self.assertEqual(window(second, meter)["status"], "no_affordable_step")
        for bad in [second + "\nA,4,0,6,2,,", second + "4.5", second.replace("site", "id")]:
            with self.assertRaises(ValueError):
                table(bad, meter)
