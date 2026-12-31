"""Exercise the continuum of retentions and every small grid history."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fork import check_carryover, qualify, verify_carryover
from fork.carryover import prepare
from fork.retention import score
from tests.test_carryover import E, reply, sample
from tests.test_manifest_gate import invoke


def propagate(currents, retention):
    state = F(0)
    for x in currents:
        state = retention * state + max(0, F(x) ** 2 - 1)
    return state


class Conditioning(TestCase):
    def setUp(self):
        self.job = sample("fixture")
        self.doc = verify_carryover(**self.job)

    def test_exact_charge_and_adversarial_boundary(self):
        z = check_carryover(**self.job, document=self.doc)
        self.assertEqual(z["minimum_cost"], "16000")
        self.assertEqual(
            z["request"]["arms_ma"], [["3", "4", "1"], ["3", "4", "0"], ["0", "0", "1"]]
        )
        w = z["charge_lower_bound"]
        self.assertEqual(w["max_charge_pc"], "15800")
        self.assertEqual(w["prefix_ma"], ["29/10", "4"])
        self.assertEqual(w["alternative"]["retention_mass"], [["9/10", "1"]])
        x = F(9, 10)
        self.assertEqual(propagate(w["prefix_ma"], x), F("21.669"))
        self.assertEqual(propagate([3, 3, 3], x), F("21.68"))
        self.assertLess(propagate(w["prefix_ma"], x), propagate([3, 3, 3], x))

    def test_all_small_histories_are_dominated(self):
        self.job["probes"].update(quantum_ma=1, max_prefix_slots=4)
        job = prepare(**self.job)
        for x in product(range(5), repeat=4):
            if not any(x):
                continue
            drive = job.rig.probes(sum(x))[0]
            self.assertEqual(sum(drive.prefix), sum(x))
            for r in [F(0), F(1, 10), F(1, 2), F(9, 10), F(1)]:
                self.assertLessEqual(propagate(x, r), score(drive.stress, [(r, F(1))]))
        # Enumerate all admissible integer histories of up to four slots.
        # The last demanded state is largest. A 0.9 witness rules out every
        # candidate below cost seven. The direct profile with 3,4 suffices.
        self.assertFalse(
            any(
                sum(x) < 7 and propagate(x, F(9, 10)) >= F("21.68")
                for x in product(range(5), repeat=4)
            )
        )
        self.assertEqual(verify_carryover(**self.job)["result"]["conditioning_quanta"], 7)

    def test_budget_sensitivity_and_zero_order(self):
        for change, status in [
            (dict(error_mv="0.1"), "insufficient_range"),
            (dict(budget_pc=15999), "over_budget"),
            (dict(permitted=False), "insufficient_range"),
            (dict(max_prefix_slots=1), "insufficient_range"),
            (dict(budget_pc=16000), "request"),
        ]:
            job = deepcopy(self.job)
            job["probes"].update(change)
            d = verify_carryover(**job)
            self.assertEqual(d["result"]["status"], status)
            if status != "request":
                self.assertNotIn("request", d["result"])
                with self.assertRaises(ValueError):
                    verify_carryover(**job, previous=d, returns=reply(self.doc, contrast_mv=0))
        job = deepcopy(self.job)
        job["spec"]["load_ma"] = [0, 0, 0, 1]
        del job["report"]
        job["base"] = qualify(job["spec"], job["ask"])
        d = verify_carryover(**job)
        self.assertEqual((d["result"]["status"], d["result"]["minimum_cost"]), ("verified", "0"))
        self.assertIsNone(d["result"]["charge_lower_bound"])

    def test_return_and_out_of_family_reading(self):
        for y, status in ((0, "verified"), ("0.3", "counterexample"), ("-0.05", "inconsistent")):
            response = reply(self.doc, contrast_mv=y)
            d = verify_carryover(**self.job, previous=self.doc, returns=response)
            self.assertEqual(d["result"]["status"], status)
            with patch("fork.conditioning.design", side_effect=AssertionError):
                z = check_carryover(**self.job, document=d, returns=response)
                self.assertEqual((z["spent"], z["remaining"]), ("16000", "4000"))

    def test_cheaper_and_repriced_proofs_rejected(self):
        for key, value in [
            ("steps", 69),
            ("steps", 71),
            ("steps", False),
            ("lower", None),
            ("lower", {"slot": 4, "modes": [["1/2", "1"]]}),
        ]:
            d = deepcopy(self.doc)
            d["proof"]["plan"][key] = value
            with self.assertRaises(ValueError):
                check_carryover(**self.job, document=d)
        for shift in [
            dict(peak_ma="3.99"),
            dict(read_ma=0),
            dict(error_mv=-1),
            dict(slot_ns=1),
            dict(permitted=1),
        ]:
            job = deepcopy(self.job)
            job["probes"].update(shift)
            with self.assertRaises(ValueError):
                verify_carryover(**job)

    def test_cli_outputs_one_approved_order(self):
        with TemporaryDirectory() as folder:
            from pathlib import Path

            from fork.io import read, write

            root = Path(folder)
            options = (E, "--probes", E / "fixture.json")
            self.assertEqual(invoke("carryover", *options, "--out", root / "order"), 0)
            y = read(root / "order/return-template.json")
            y["readings"][0].update(contrast_mv=0, reference="Simulation")
            p = write(root / "reply.json", y)
            self.assertEqual(
                invoke(
                    "carryover",
                    *options,
                    "--out",
                    root / "checked",
                    "--returns",
                    p,
                    "--using",
                    root / "order/decision.json",
                    "--gate",
                ),
                0,
            )
            self.assertEqual(
                invoke(
                    "carryover-check",
                    *options,
                    root / "checked/decision.json",
                    "--profile",
                    root / "checked/verified.csv",
                    "--returns",
                    p,
                    "--gate",
                ),
                0,
            )
