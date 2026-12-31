"""Exercise history-order transfer, conditional cover prices and opportunity bounds."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fork import check_revisit, revisit
from fork.carryover import RETURNS
from fork.io import read
from fork.operations import dispatch
from tests.test_carryover import E, reply, sample
from tests.test_manifest_gate import invoke


def inputs(name="revisit", **kw):
    case = sample()
    probes = case.pop("probes")
    case["fixture"] = dict(read(E / (name + ".json")), **kw)
    if name == "followup":
        case["prior"] = dict(
            probes=probes,
            document=read(E / "memory-decision.json"),
            returns=read(E / "memory.json"),
        )
    return case


def play(test, job, returns):
    d = revisit(**job)
    readings = []
    for value in returns:
        r = d["result"]
        test.assertEqual(r["status"], "request")
        entry = dict(id=r["request"]["id"], reference="Simulated test")
        if value is None:
            entry["abort"] = "No valid returns"
        else:
            entry["contrast_mv"] = value
        readings.append(entry)
        report = dict(format=RETURNS, parent=r["plan_id"], readings=list(readings))
        freeze = deepcopy(d)
        previous = d
        d = revisit(**job, previous=previous, returns=report)
        test.assertEqual(freeze, previous)
        test.assertEqual(check_revisit(**job, document=d, returns=report), d["result"])
    return d


class Followup(TestCase):
    def test_assumptions_change_the_price(self):
        for name, n in [("revisit", 1), ("independent", 3)]:
            case = inputs(name)
            d = revisit(**case)
            z = check_revisit(**case, document=d)
            self.assertEqual(z["minimum_cost"], n)
            self.assertEqual(z["tests"][0], "slot-4")
            self.assertEqual(z["covers"]["slot-4"], [2, 3, 4] if n == 1 else [4])
            self.assertEqual(set(z["common_contrast_mv"]), {"slot-2", "slot-3", "slot-4"})
            end = play(self, case, [0] * n)["result"]
            self.assertEqual((end["status"], end["spent"]), ("verified", n))
            self.assertEqual(end["verified_profile_ma"], ["3"] * 4)
            self.assertEqual(F(end["peak_bound_mv"]), F("3.12"))

    def test_empty_and_incomplete_action_sets(self):
        for choice in (
            dict(slots=[]),
            dict(permitted=False),
            dict(peak_ma=2),
            dict(max_prefix_slots=2),
        ):
            case = inputs(**choice)
            z = revisit(**case)["result"]
            self.assertEqual(z["status"], "insufficient_menu")
            self.assertIn(4, z["uncovered_slots"])
            self.assertEqual(z["spent"], 0)
            self.assertGreater(F(z["alternative"]["breach_mv"]), 0)
            self.assertNotIn("request", z)
        self.assertEqual(
            revisit(**inputs("independent", budget=2))["result"]["status"], "over_budget"
        )
        with self.assertRaises(ValueError):
            revisit(**inputs(slots=[1, 1]))
        with self.assertRaises(ValueError):
            revisit(**inputs(reuse_prior=True))

    def test_semantic_proof_mutations(self):
        case = inputs("independent")
        doc = revisit(**case)
        with patch("fork.reassessment_search.plan", side_effect=AssertionError):
            self.assertEqual(check_revisit(**case, document=doc)["minimum_cost"], 3)
        for change in (
            "delete",
            "pivot",
            "count",
            "repeat",
            "unpaid",
            "reprice",
            "old",
            "different",
        ):
            j = deepcopy(case)
            d = deepcopy(doc)
            p = d["proof"]
            match change:
                case "delete":
                    del p["lower"][0]
                case "pivot":
                    p["lower"][-1]["pivot"] = 4
                case "count":
                    p["lower"][-1]["bound"] = 4
                case "repeat":
                    p["selected"][0] = p["selected"][1]
                case "unpaid":
                    p["selected"].pop()
                case "reprice":
                    j["fixture"]["budget"] = 2
                case "old":
                    j["report"]["drop_mv"] = "3.2"
                case "different":
                    j["fixture"]["model"] = "ordered"
            with self.assertRaises(ValueError, msg=change):
                check_revisit(**j, document=d)

    def test_prior_and_history_replay(self):
        case = inputs("followup")
        d = revisit(**case)
        self.assertEqual(
            d["result"]["prior"],
            dict(status="counterexample", spent=3, unit="credits", contrasts=2),
        )
        for file, status in (("matched-low", "verified"), ("matched-high", "counterexample")):
            y = read(E / (file + ".json"))
            e = revisit(**case, previous=d, returns=y)
            z = check_revisit(**case, document=e, returns=y)
            self.assertEqual(z["status"], status)
            self.assertEqual(z["spent"], 1)
        with self.assertRaises(ValueError):
            revisit(**inputs("followup", reuse_prior=False))
        case["prior"]["returns"]["readings"][-1]["contrast_mv"] = 0
        with self.assertRaises(ValueError):
            check_revisit(**case, document=d)

    def test_nonzero_error_reference_script_is_served(self):
        for model in ["revisit", "independent"]:
            case = inputs(model, error_mv="0.03")
            z = revisit(**case)["result"]
            count = z["minimum_cost"]
            # The reference slope 1/12 has +0.03 or -0.03 mV of noise.
            for noise in product([F(3, 100), F(-3, 100)], repeat=count):
                end = play(self, case, [str(F(1, 12) + x) for x in noise])["result"]
                self.assertEqual(end["status"], "verified")
                self.assertLessEqual(F(end["peak_bound_mv"]), F("3.5"))

    def test_stop_on_violation_or_abort(self):
        case = inputs("independent")
        for y, status in [("0.21", "counterexample"), (None, "aborted"), ("-0.05", "inconsistent")]:
            d = play(self, case, [y])
            self.assertEqual(d["result"]["status"], status)
            self.assertEqual(d["result"]["spent"], 1)
            self.assertNotIn("request", d["result"])

    def test_best_case_is_not_a_guarantee(self):
        # At 80% there is no guaranteed cover, yet one favorable reading
        # can settle all slots under the ordered model.
        fixed = inputs(service_fraction=".8")
        self.assertEqual(revisit(**fixed)["result"]["status"], "insufficient_menu")
        case = inputs(service_fraction=".8", try_remaining=True)
        d = revisit(**case)
        self.assertEqual(d["result"]["possible_minimum"], 1)
        self.assertEqual(d["result"]["initial_status"], "insufficient_menu")
        lower = d["result"]["hypothetical_returns"][0]["contrast_mv"]
        self.assertEqual(F(lower), -F(1, 25))
        low = play(self, case, [lower])
        self.assertEqual((low["result"]["status"], low["result"]["additional"]), ("verified", 1))
        mid = play(self, case, ["0.2"])
        self.assertEqual(mid["result"]["status"], "no_opportunity")
        self.assertEqual(mid["result"]["uncovered_slots"], [4])
        high = play(self, case, ["0.25"])
        self.assertTrue(high["result"]["forced_on_cold_contact"])
        self.assertEqual(high["result"]["status"], "counterexample")
        no = inputs("independent", try_remaining=True, budget=1)
        self.assertEqual(revisit(**no)["result"]["possible_minimum"], 3)
        self.assertEqual(revisit(**no)["result"]["status"], "over_budget")

    def test_no_repeat_or_unproven_optional_order(self):
        case = inputs("independent", service_fraction=".9", try_remaining=True)
        d = revisit(**case)
        for issue in (None, dict(selected=[], lower=[])):
            wrong = deepcopy(d)
            wrong["proof"]["continuations"][0] = issue
            with self.assertRaises(ValueError):
                check_revisit(**case, document=wrong)
        r = reply(d, contrast_mv=0)
        nxt = revisit(**case, previous=d, returns=r)
        self.assertEqual(nxt["result"]["possible_minimum"], 2)
        r["readings"].append(deepcopy(r["readings"][0]))
        with self.assertRaises(ValueError):
            revisit(**case, previous=nxt, returns=r)
        final = play(self, case, [0, 0, 0])
        self.assertEqual(final["result"]["additional"], 3)
        self.assertEqual(final["result"]["status"], "verified")

    def test_input_truth_and_cli_profile(self):
        args = inputs()
        z = revisit(**args)
        self.assertEqual(dispatch(dict(op="revisit", args=args)), z)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = (
                E,
                "--fixture",
                E / "followup.json",
                "--prior",
                E / "memory-decision.json",
                "--prior-returns",
                E / "memory.json",
            )
            self.assertEqual(invoke("revisit", *f, "--out", root / "order"), 0)
            r = root / "order/request.json"
            self.assertEqual(
                read(r)["arms_ma"],
                [["3", "3", "3", "1"], ["3", "3", "3", "0"], ["0", "0", "0", "1"]],
            )
            self.assertEqual(read(r)["slot_ns"], 1000)
            self.assertEqual(
                invoke(
                    "revisit",
                    *f,
                    "--out",
                    root / "checked",
                    "--using",
                    root / "order/decision.json",
                    "--returns",
                    E / "matched-low.json",
                    "--gate",
                ),
                0,
            )
            self.assertEqual(
                invoke(
                    "revisit-check",
                    *f,
                    root / "checked/decision.json",
                    "--returns",
                    E / "matched-low.json",
                    "--profile",
                    root / "checked/verified.csv",
                    "--gate",
                ),
                0,
            )
            self.assertEqual(
                invoke(
                    "revisit-check",
                    *f,
                    root / "checked/decision.json",
                    "--returns",
                    E / "matched-high.json",
                ),
                2,
            )
