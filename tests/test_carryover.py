"""An old static pass is only the start of the history-dependent question."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fork import check_carryover, verify_carryover
from fork.carryover import RETURNS
from fork.io import read
from fork.operations import dispatch
from tests.test_manifest_gate import invoke

E = Path(__file__).resolve().parents[1] / "examples/carryover"


def sample(rig="probes"):
    return {
        k: read(E / (f + ".json"))
        for k, f in (
            ("spec", "spec"),
            ("ask", "requirements"),
            ("base", "cold"),
            ("report", "cold-reading"),
            ("probes", rig),
        )
    }


def reply(doc, **kw):
    return dict(
        format=RETURNS,
        parent=doc["result"]["plan_id"],
        readings=[dict(id=doc["result"]["request"]["id"], reference="Synthetic return", **kw)],
    )


class Carryover(TestCase):
    def setUp(self):
        self.job = sample()
        self.first = verify_carryover(**self.job)
        self.reading = read(E / "first.json")
        self.next = verify_carryover(**self.job, previous=self.first, returns=self.reading)

    def test_two_modes_evade_both_cheapest_tests(self):
        z = check_carryover(**self.job, document=self.first)
        self.assertEqual(z["minimum_cost"], 3)
        self.assertEqual(z["tests"], ["short", "train"])
        self.assertEqual(z["excluded"], {"reserved": "not_permitted"})
        w = z["challenge"]
        self.assertEqual(w["tests"], ["short", "spaced"])
        alt = w["alternative"]
        self.assertEqual(alt["slot"], 4)
        self.assertEqual(alt["retention_mass"], [["1/10", "1/2"], ["9/10", "1/2"]])
        self.assertEqual(F(alt["exposure"]), F(382, 25))
        self.assertEqual(alt["predicted_contrast_mv"], ["0", "0"])
        self.assertGreater(F(alt["drop_mv"][-1]), F("3.5"))
        self.assertEqual(z["request"]["arms_ma"], [["4", "1"], ["4", "0"], ["0", "1"]])

    def test_branch_cost_gate_and_fit(self):
        for file, expected in (
            ("quiet", "verified"),
            ("memory", "counterexample"),
            ("conflict", "inconsistent"),
        ):
            obs = read(E / (file + ".json"))
            doc = verify_carryover(**self.job, previous=self.next, returns=obs)
            z = check_carryover(**self.job, document=doc, returns=obs)
            self.assertEqual((z["status"], z["spent"], z["contrasts"]), (expected, 3, 2))
            if file == "quiet":
                self.assertEqual(F(z["peak_bound_mv"]), F("3.12"))
            if file == "memory":
                for predicted, row in zip(
                    z["alternative"]["predicted_contrast_mv"], obs["readings"], strict=True
                ):
                    self.assertLessEqual(abs(F(predicted) - F(row["contrast_mv"])), F(".04"))
            else:
                self.assertNotIn("alternative", z)
            with self.assertRaises(ValueError):
                check_carryover(**self.job, document=doc)
            with self.assertRaises(ValueError):
                verify_carryover(**self.job, returns=obs)

    def test_no_free_acquisition_or_rewritten_past(self):
        stopped = reply(self.first, abort="Instrument disconnected")
        z = verify_carryover(**self.job, previous=self.first, returns=stopped)
        self.assertEqual((z["result"]["status"], z["result"]["spent"]), ("aborted", 1))
        for edit in ("replace", "reorder", "after_abort", "different_parent", "short"):
            data = read(E / "quiet.json")
            prev = self.next
            if edit == "replace":
                data["readings"][0]["contrast_mv"] = "0.001"
            if edit == "reorder":
                data["readings"].reverse()
            if edit == "after_abort":
                data["readings"][0] = stopped["readings"][0]
                prev = z
            if edit == "different_parent":
                data["parent"] = "0" * 64
            if edit == "short":
                data["readings"].pop()
            with self.assertRaises(ValueError):
                verify_carryover(**self.job, previous=prev, returns=data)
        early = verify_carryover(
            **self.job, previous=self.first, returns=reply(self.first, contrast_mv=1)
        )
        self.assertEqual(early["result"]["status"], "counterexample")
        self.assertEqual(early["result"]["spent"], 1)

    def test_budget_restrictions_and_opportunity_cost(self):
        for change, expected, price in (
            (dict(budget=2), "over_budget", 3),
            (dict(max_tests=1), "request", 6),
            (dict(offers=[]), "insufficient_menu", None),
            (dict(permitted=False), "insufficient_menu", None),
            (dict(max_tests=0), "insufficient_menu", None),
            (dict(retention=["0.1", "0.1"]), "request", 1),
        ):
            job = deepcopy(self.job)
            job["probes"].update(change)
            z = verify_carryover(**job)["result"]
            self.assertEqual((z["status"], z["minimum_cost"]), (expected, price))
            self.assertEqual("request" in z, expected == "request")
        job = deepcopy(self.job)
        job["probes"]["offers"][-1]["permitted"] = True
        self.assertEqual(verify_carryover(**job)["result"]["minimum_cost"], 1)
        job["probes"]["offers"][-1]["prefix_ma"] = [6]
        self.assertEqual(
            verify_carryover(**job)["result"]["excluded"]["reserved"], "outside_contrast_limits"
        )

    def test_inputs_and_negative_proofs_are_enforced(self):
        for mutation in (
            "price",
            "dropped",
            "mixture",
            "weights",
            "wrong_sign",
            "stage",
            "base",
            "report",
            "clock",
            "permit",
            "raw",
            "profile",
        ):
            data = deepcopy(self.first)
            job = deepcopy(self.job)
            plan = data["proof"]["plan"]
            match mutation:
                case "price":
                    data["result"]["minimum_cost"] = 1
                case "dropped":
                    plan["refutations"].pop()
                case "mixture":
                    plan["refutations"][-1]["failure"]["modes"] = [["1/2", "1"]]
                case "weights":
                    plan["sufficient"]["comparisons"][-1] = [0, 1, 0]
                case "wrong_sign":
                    plan["sufficient"]["comparisons"][-1] = [0, -1, 2]
                case "stage":
                    data["proof"]["stages"] = []
                case "base":
                    job["base"]["result"]["verified_profile_ma"][0] = "1"
                case "report":
                    job["report"]["drop_mv"] = "3.1"
                case "clock":
                    job["probes"]["slot_ns"] = 100
                case "permit":
                    job["probes"]["offers"][0]["permitted"] = False
                case "raw":
                    job["report"]["reference"] = "Other recording"
                case "profile":
                    job["spec"]["load_ma"][0] = 1
            with self.assertRaises(ValueError, msg=mutation):
                check_carryover(**job, document=data)

    def test_replay_cannot_use_a_numerical_solver(self):
        with (
            patch("fork.carryover_search.classify", side_effect=AssertionError),
            patch("fork.carryover_search.purchase", side_effect=AssertionError),
        ):
            self.assertEqual(check_carryover(**self.job, document=self.first), self.first["result"])
        with patch("fork.carryover_search.purchase", side_effect=ArithmeticError):
            unknown = verify_carryover(**self.job)
            self.assertEqual(unknown["result"]["status"], "unresolved")
            self.assertNotIn("request", unknown["result"])

    def test_agent_and_cli_replay(self):
        self.assertEqual(dispatch(dict(op="carryover", args=self.job)), self.first)
        self.assertEqual(
            dispatch(dict(op="carryover-check", args=dict(self.job, document=self.first))),
            self.first["result"],
        )
        with TemporaryDirectory() as name:
            root = Path(name)
            first = root / "order"
            extra = ("--out", first)
            self.assertEqual(invoke("carryover", E, *extra, "--gate"), 1)
            request = read(first / "request.json")
            self.assertEqual(request["id"], "short")
            nxt = root / "second"
            self.assertEqual(
                invoke(
                    "carryover",
                    E,
                    "--using",
                    first / "decision.json",
                    "--returns",
                    E / "first.json",
                    "--out",
                    nxt,
                ),
                0,
            )
            dest = root / "final"
            cmd = ("carryover", E, "--using", nxt / "decision.json", "--out", dest, "--returns")
            self.assertEqual(invoke(*cmd, E / "quiet.json", "--gate"), 0)
            self.assertEqual(invoke(*cmd, E / "memory.json"), 2)
            profile = dest / "verified.csv"
            status = (
                "carryover-check",
                E,
                dest / "decision.json",
                "--returns",
                E / "quiet.json",
                "--profile",
                profile,
                "--gate",
            )
            self.assertEqual(invoke(*status), 0)
            profile.write_bytes(profile.read_bytes() + b"\n")
            self.assertEqual(invoke(*status), 2)
