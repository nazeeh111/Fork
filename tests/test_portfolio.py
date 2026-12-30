"""Instrument menus, impossibility covers and genuinely coupled input errors."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction as F
from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from fork import check_qualification, qualify
from fork.io import q, read, sha
from fork.meter import Offer, companion, hull, observations
from fork.operations import dispatch
from fork.portfolio import READINGS, machine
from fork.trace import impulse_drives, parse, unpack
from fork.trace_files import read_job
from tests.test_calibration import possibilities, simple
from tools.cases import ROOT

E = ROOT / "examples/dual-range"


def hand_enumeration(s, a, menu):
    """No hull, subset-pruning or cumulative scheduler from the verifier."""
    loads = s["load_ma"]
    h = list(map(F, s["history"][0]["drop_mv"]))
    candidates = possibilities(loads, a["max_delay_slots"])
    threshold = F(s["claim"]["limit"])
    prices = []
    choices = [x for x in menu["offers"] if x["permitted"]]
    f = s["fixture"]
    max_tests = f["budget_slots"] // (f["reset_slots"] + 1)
    for size in range(min(max_tests, len(choices)) + 1):
        for chosen in combinations(choices, size):
            points = [(F(1), F(0))]
            for r in chosen:
                b = F(r["command_ma"]) - F(r["delivery_ma"])
                ambiguity = 2 * min(F(r["delivery_ma"]), F(r["readback_error_ma"]))
                points.append((b, ambiguity * h[0] + 2 * F(r["error_mv"])))

            # For a point of interest take the minimum of every
            # admissible chord, including all non-neighbor pairs.
            def cap(x, points=points):
                if x <= 1:
                    return 0
                return min(
                    (
                        y + (v - y) * (x - u) / (w - u)
                        for (u, y), (w, v) in product(points, repeat=2)
                        if u <= x <= w and u < w
                    ),
                    default=10**8,
                )

            if any(
                all(
                    sum(h[i] * x[j - i] for i in range(j + 1)) + cap(x[j]) <= threshold
                    for j in range(len(loads))
                )
                for x in candidates
            ):
                prices.append(sum(t["cost"] for t in chosen))
    return min(prices, default=None)


class Menus(TestCase):
    def setUp(self):
        self.s = read_job(E)
        self.a = read(E / "requirements.json")
        self.m = read(E / "meters.json")
        self.d = qualify(self.s, self.a, menu=self.m)
        self.job = machine(self.s, self.a, self.d["proof"]["core"])

    def follow(self, report, prior=None):
        d = qualify(self.s, self.a, report=report, previous=prior or self.d, menu=self.m)
        self.assertEqual(
            check_qualification(self.s, self.a, d, menu=self.m, report=report), d["result"]
        )
        return d

    def test_minimality_and_conditional_returns(self):
        r = self.d["result"]
        self.assertEqual(
            (r["minimum_credits"], r["covered_subsets"], len(r["opponents"])), (3, 3, 2)
        )
        self.assertEqual(r["tests"], ["precision", "wide"])
        self.assertEqual(r["excluded"]["loan"], "not_permitted")
        self.assertEqual(r["contingent_ma"], ["3", "2"])
        self.assertEqual(list(map(q, r["per_slot_ceiling_mv"])), [F("3.58"), F("3.58")])
        for kind in ("linear", "loss"):
            first = self.follow(read(E / f"{kind}-1.json"))
            self.assertEqual(first["result"]["request"]["id"], "wide")
            done = self.follow(read(E / f"{kind}-2.json"), first)["result"]
            self.assertEqual((done["spent"], done["remaining_slots"]), (3, 0))
            self.assertIsNone(done["request"])
            if kind == "linear":
                self.assertEqual(done["status"], "verified")
                self.assertEqual(F(done["peak_bound_mv"]), F(361, 102))
            else:
                self.assertEqual(done["status"], "counterexample")
                self.assertEqual(done["obstruction"]["at_most_pc"], "400")

    def test_hidden_common_inputs_have_one_amplitude(self):
        p = parse(self.s)
        k = self.d["proof"]["core"]
        self.assertEqual(impulse_drives(p, unpack(p, k["envelope"])), {"initial": F("0.98")})
        self.assertEqual(impulse_drives(p, unpack(p, k["light"])), {"initial": F(1)})
        # Both per-slot projections fit, but the first reading requires
        # 0.98 and the second one requires 1.0. A shared pulse cannot do it.
        with self.assertRaisesRegex(ValueError, "No single pulse amplitude"):
            unpack(p, {"fir_ohm": [1, "0.47"]})
        s = deepcopy(self.s)
        s["history"][0]["current_ma"][1] = "0.001"
        with self.assertRaisesRegex(ValueError, "bounded impulse"):
            parse(s)
        a = dict(self.a, linear_through_ma="0.999")
        with self.assertRaisesRegex(ValueError, "influenced"):
            qualify(self.s, a, menu=self.m)

    def test_common_script_includes_slack_caps(self):
        # A loose meter would distinguish the opponent if its delivery
        # were forced to the lower endpoint. The interval contains a
        # second delivery yielding a shared voltage and current reading.
        menu = (
            Offer("tight", F(2), F(0), F(0), F(0), 1),
            Offer("loose", F("2.06"), F("0.06"), F("0.06"), F(0), 1),
        )
        from fork.meter import adverse

        curve = adverse(self.job, menu)
        records = companion(self.job, menu, curve)["reports"]
        self.assertGreater(records[1]["opponent_ma"], menu[1].low)
        self.assertLess(records[1]["opponent_ma"], records[1]["linear_ma"])
        self.assertEqual(observations(self.job, menu, records)["status"], "compatible")
        self.assertEqual(hull([(F(0), F(0)), (F(1), F(2)), (F(1), F(1))])[-1], (1, 1))

    def test_coverage_and_meter_tampering(self):
        altered = deepcopy(self.d)
        altered["proof"]["portfolio"]["cuts"].pop()
        with self.assertRaisesRegex(ValueError, "adaptive path"):
            check_qualification(self.s, self.a, altered, menu=self.m)
        bad = deepcopy(self.d)
        bad["proof"]["portfolio"]["cuts"][0]["upper_units"][0] = 0
        with self.assertRaises(ValueError):
            check_qualification(self.s, self.a, bad, menu=self.m)
        m = deepcopy(self.m)
        m["offers"][0]["readback_error_ma"] = "0.005"
        with self.assertRaisesRegex(ValueError, "Different brief"):
            check_qualification(self.s, self.a, self.d, menu=m)
        with self.assertRaisesRegex(ValueError, "Different instrument"):
            bad = read(E / "linear-1.json")
            bad["readings"][0]["id"] = "wide"
            self.follow(bad)
        first = self.follow(read(E / "linear-1.json"))
        with self.assertRaisesRegex(ValueError, "Different brief"):
            self.follow(read(E / "loss-2.json"), first)

    def test_credit_time_and_permission(self):
        for budget, slots, price, status in (
            (2, 6, 3, "over_budget"),
            (3, 6, 3, "request"),
            (9, 3, 9, "request"),
            (8, 3, 9, "over_budget"),
            (99, 2, None, "insufficient_menu"),
        ):
            s = dict(self.s, fixture=dict(self.s["fixture"], budget_slots=slots))
            z = qualify(s, self.a, menu=dict(self.m, budget=budget))["result"]
            self.assertEqual((z["minimum_credits"], z["status"]), (price, status))
            self.assertEqual(z["request"] is not None, status == "request")
        banned = dict(self.s, fixture=dict(self.s["fixture"], permitted=False))
        self.assertEqual(
            qualify(banned, self.a, menu=self.m)["result"]["status"], "insufficient_menu"
        )
        known = dict(self.s, load_ma=[1, 1])
        z = qualify(known, self.a, menu=self.m)["result"]
        self.assertEqual((z["status"], z["minimum_credits"]), ("verified", 0))
        self.assertEqual(
            qualify(dict(self.s, history=[], mass_cap_ohm=1), self.a, menu=self.m)["result"][
                "status"
            ],
            "unresolved",
        )

    def test_aborted_and_incompatible(self):
        for row, verdict in (
            (dict(abort="external interlock"), "aborted"),
            (dict(readback_ma=1, drop_mv=2), "inconsistent"),
            (dict(readback_ma=2, drop_mv=0), "inconsistent"),
        ):
            r = read(E / "linear-1.json")
            r["readings"][0] = dict(id="precision", reference="Synthetic return", **row)
            z = self.follow(r)["result"]
            self.assertEqual((z["status"], z["spent"], z["remaining_slots"]), (verdict, 1, 3))
            self.assertIsNone(z["request"])
        r1 = read(E / "linear-1.json")
        r2 = read(E / "linear-2.json")
        r1["readings"][0]["drop_mv"] = 6
        r2["readings"][0]["drop_mv"] = 6
        self.assertEqual(self.follow(r2, self.follow(r1))["result"]["status"], "inconsistent")

    def test_all_meter_extremes(self):
        # Every delivery, readback and voltage corner of both instruments
        # under the reference kernel. The exact common transcript attains
        # the same worst-case ceiling that was proved before buying.
        m = self.m["offers"][:2]
        values = []
        for sgn in product((-1, 1), repeat=6):
            rows = []
            d = self.d
            for i, t in enumerate(m):
                actual = F(t["command_ma"]) + sgn[3 * i] * F(t["delivery_ma"])
                rows.append(
                    dict(
                        id=t["id"],
                        reference="Synthetic linear corner",
                        readback_ma=str(actual + sgn[3 * i + 1] * F(t["readback_error_ma"])),
                        drop_mv=str(actual + sgn[3 * i + 2] * F(t["error_mv"])),
                    )
                )
                d = qualify(
                    self.s,
                    self.a,
                    menu=self.m,
                    previous=d,
                    report=dict(
                        format=READINGS, parent=self.d["result"]["plan_id"], readings=rows.copy()
                    ),
                )
            self.assertEqual(d["result"]["status"], "verified")
            values.append(F(d["result"]["peak_bound_mv"]))
        self.assertLessEqual(max(values), F("3.58"))
        rows = []
        d = self.d
        for z in self.d["result"]["opponents"]:
            row = z["reports"][0]
            rows.append(
                {k: row[k] for k in ("id", "drop_mv", "readback_ma")}
                | dict(reference="Common report")
            )
            d = self.follow(
                dict(format=READINGS, parent=self.d["result"]["plan_id"], readings=rows.copy()), d
            )
        self.assertEqual(F(d["result"]["peak_bound_mv"]), F("3.58"))

    def test_independent_checker_and_agent(self):
        args = dict(spec=self.s, ask=self.a, menu=self.m)
        doc = dispatch(dict(op="qualify", args=args))
        with patch("fork.portfolio_search.plan", side_effect=AssertionError("search in checker")):
            self.assertEqual(
                dispatch(dict(op="qualify-check", args=dict(args, document=doc))), self.d["result"]
            )
        self.assertEqual(sha(doc), sha(self.d))
        real = deepcopy(self.s)
        real["source"] = "permissioned"
        with self.assertRaisesRegex(ValueError, "Permission"):
            qualify(real, self.a, menu=self.m)

    def test_against_direct_allocation_and_all_chords(self):
        for load, d, limit in product(
            ([4, 1, 0], [3, 2, 1], [2, 1, 1]), (0, 1, 2), ("2.3", "3", "3.6", "4.7")
        ):
            spec = simple(
                load, limit, decay=("1", "0.4", "0.1"), step="0.01", delivery="0.06", error="0.25"
            )
            spec["fixture"]["budget_slots"] = 4
            ask = dict(self.a, finish_slot=3, max_delay_slots=d)
            expected = hand_enumeration(spec, ask, self.m)
            z = qualify(spec, ask, menu=self.m)["result"]
            self.assertEqual(z.get("minimum_credits"), expected, msg=str((load, d, limit)))
