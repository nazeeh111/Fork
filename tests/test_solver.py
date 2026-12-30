"""Search is optional. These tests require the public SciPy and NumPy dependencies."""

from __future__ import annotations

from copy import deepcopy
from importlib.util import find_spec
from unittest import TestCase, skipUnless
from unittest.mock import patch

from fork import check, verify
from fork.check import seal
from fork.io import q, sha
from fork.margin import check_margin, margin
from fork.model import build
from fork.operations import dispatch
from fork.stress import check_stress, stress
from tools.cases import rail


def scalar():
    x = rail()
    x["design"]["plant"] = dict(
        kind="rational",
        channels=["s", "hidden"],
        blocks=[
            dict(
                id="latent",
                cap=8,
                stage=0,
                span=[0, 1],
                response={"s": [[1], [1]], "hidden": [[0, 0, 1], [1]]},
            )
        ],
    )
    x["evidence"]["observations"] = [dict(channel="s", value=4, error=1)]
    x["budget"]["actions"] = [
        dict(id="meter", cost=2, permitted=True, error={"s": "0.05"}, reason="authorized synthetic")
    ]
    x["claim"] = dict(
        format="fork.claim/1",
        kind="linear",
        unit="points",
        limit=4,
        weights={"s": 1},
        resolution=".2",
    )
    return x


@skipUnless(
    find_spec("numpy") is not None and find_spec("scipy") is not None,
    "Solver dependencies unavailable",
)
class Solver(TestCase):
    def test_reachable_decisions(self):
        for v, answer in [(1, "falsified"), (4, "ambiguous"), (6, "verified")]:
            x = scalar()
            x["claim"]["limit"] = v
            d = verify(**x)
            r = check(d, **x)
            self.assertEqual(r["status"], answer)
            self.assertLessEqual(q(r["claim"]["outer"][0]), 3)
            self.assertGreaterEqual(q(r["claim"]["outer"][1]), 5)
            self.assertEqual(r["plan"]["status"], "request" if v == 4 else "not_requested")
        x["evidence"]["observations"].append(dict(channel="s", value=7, error=".5"))
        self.assertEqual(check(verify(**x))["status"], "inconsistent")

    def test_inadmissible_model(self):
        x = scalar()
        x["design"]["plant"]["blocks"][0]["response"]["s"][1] = ["0.24999", -1, 1]
        with self.assertRaises(ValueError):
            build(**x)

    def test_no_vacuous_release(self):
        x = scalar()
        x["claim"]["limit"] = 100
        orig = verify(**x)
        b = deepcopy(orig["proof"])
        for k in ("max", "min"):
            b[k].pop("witness", None)
        other = seal(x, b)
        self.assertEqual(other["result"]["status"], "unresolved")
        with patch("fork.search.Oracle.solve", return_value={}):
            r = verify(**x)
            self.assertEqual(r["result"]["status"], "unresolved")
        for knob in ("grid", "steps", "rounds"):
            for value in (-1, 0, True, 999):
                with self.assertRaises(ValueError):
                    verify(**x, **{knob: value})

    def test_action_constraints(self):
        x = scalar()
        b = x["budget"]
        b["limit"] = 1
        self.assertEqual(check(verify(**x))["plan"]["status"], "over_budget")
        b["actions"][0]["permitted"] = False
        self.assertEqual(check(verify(**x))["plan"]["status"], "indistinguishable")
        x["claim"]["resolution"] = 3
        self.assertEqual(check(verify(**x))["plan"]["status"], "within_resolution")

    def test_agent_update(self):
        r = dispatch(dict(op="verify", args=scalar()))
        prop = dispatch(dict(op="request", args={"receipt": r}))
        obs = dict(
            format="fork.observation/1",
            values={"s": "3.3"},
            reference="synthetic check",
            acceptance=None,
            **{k: prop[k] for k in ("source", "parent", "condition", "action")},
        )
        d = dispatch(dict(op="update", args=dict(receipt=r, observation=obs)))
        self.assertEqual(
            dispatch(dict(op="step-check", args=dict(parent=r, observation=obs, child=d)))[
                "status"
            ],
            "verified",
        )
        with self.assertRaises(ValueError):
            dispatch(dict(op="update", args=dict(receipt=d, observation=obs)))

    def test_minimum_discrepancy(self):
        x = scalar()
        x["evidence"]["observations"].append(dict(channel="s", value=8, error=1))
        # The intervals end at 5 and start at 7. Increasing both radii by 1 is tight.
        d = margin(**x)
        r = check_margin(d, **x)
        self.assertEqual(r["status"], "excluded")
        lo, hi = map(q, r["extra_error"])
        self.assertTrue(lo <= 1 <= hi and hi - lo < q(".00001"))

    def test_strict_zero_radius_and_continuity(self):
        x = scalar()
        x["claim"]["limit"] = 6
        d = margin(**x, kind="breach")
        lo, hi = map(q, d["result"]["extra_error"])
        self.assertTrue(lo <= 1 < hi and hi - lo < q(".0001"))

    def test_discrepancy_survives_empty_model(self):
        x = rail()
        x["design"]["plant"]["blocks"] = [x["design"]["plant"]["blocks"][0]]
        x["design"]["plant"]["tones_hz"] = {"p": 1000}
        x["design"]["plant"]["load_rms_A"] = {"p": 1}
        x["budget"]["actions"] = []
        x["evidence"]["observations"] = [dict(channel="p.re", value=13, error=1)]
        x["claim"]["limit"] = 20
        # Since the task tone is the observed one, no compatible series
        # perturbation can increase its measured real part above 14 mOhm.
        d = verify(**x)
        self.assertEqual(check(d)["status"], "verified")
        report = check_stress(d, stress(d))
        self.assertIn(report["status"], ("excluded_for_all_sizes", "lower_only", "unresolved"))
        self.assertIsNone(report["attack_claim"])

    def test_openport_extension(self):
        from fork.expand import expand, replay

        x = rail()
        x["design"]["plant"]["blocks"] = x["design"]["plant"]["blocks"][:2]
        doc = verify(**x)
        self.assertEqual(check(doc)["status"], "verified")
        enlarged = expand(doc, "6")
        self.assertEqual(replay(doc, "6", enlarged)["status"], "ambiguous")
        self.assertNotEqual(sha(doc), sha(enlarged))
