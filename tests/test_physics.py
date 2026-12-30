"""Structural alternatives, closed-form and exact nonlinear checks."""

from __future__ import annotations

import random
import unittest
from copy import deepcopy
from itertools import combinations

from fork import check
from fork.expand import replay
from fork.foster import build as foster
from fork.foster import check_foster, check_hidden, response
from fork.identify import check_identification, identify, independent, structural
from fork.io import Q, q, read, sha
from fork.margin import check_margin
from fork.model import build, values
from fork.openport import (
    constraints,
    evaluate,
    optimum,
    reduce_width,
    span,
    synthesize,
    verify_challenge,
)
from fork.repair import check_harden, harden
from fork.shunt import check_qualification, condition, enclosure, escape, loss2
from fork.stress import check_stress
from tools.cases import ROOT, rail

from .test_kernel import receipt


def recompute(doc):
    doc["sha256"] = sha({k: v for k, v in doc.items() if k != "sha256"})
    return doc


class Physics(unittest.TestCase):
    def test_strict_interpolation(self):
        f = list(map(q, ["1.5", "14.8", "15", "18", "3000"]))
        z = list(map(q, ["1", "-6", "0.1", "4", "3.5", "-9.8", "28", "5", "0.3", "-7"]))
        net = synthesize(f, z)
        self.assertEqual(evaluate(net, f), tuple(z))
        self.assertLessEqual(len(net), 2 * len(f))
        with self.assertRaises(ValueError):
            synthesize(f, [0, *z[1:]])

    def test_boundary_exact_closure(self):
        f = [1, 3, 6, 100, 999]
        z = [0, 3, 0, 0, 1, -1, "1.25", 0, 6, 5]
        for inc in (0, 1, 1000000):
            net = foster(f, z, extra=inc)
            self.assertEqual(check_foster(net)["resistors"], 1)
            for j, x in enumerate(f):
                actual = response(net, Q(x))
                self.assertLess(max(abs(actual[k] - q(z[2 * j + k])) for k in (0, 1)), q("1e-12"))
        d = foster(f, z)
        d["parallel"]["sections"][1][1] = "-1"
        with self.assertRaises(ValueError):
            check_foster(d)
        with self.assertRaises(ValueError):
            foster([1], [-1, 0])

    def test_identical_terminal_traces(self):
        orig = receipt()
        pair = read(ROOT / "results/rail/hidden/pair.json")
        brief = check_hidden(orig, pair)
        self.assertLess(q(brief["first_mVrms"][1]), 500)
        self.assertGreater(q(brief["second_mVrms"][0]), 500)
        a, b = pair["networks"].values()
        for k in ("resistor_mohm", "samples_mohm", "frequencies_hz", "parallel"):
            self.assertEqual(a[k], b[k])
        from fork.foster import components
        from fork.nodal import port

        for k in ("first", "second"):
            z = port(components(pair["networks"][k]), 80000, node="port", reference="p1")
            self.assertAlmostEqual(abs(z) * 2, float(brief[k + "_mVrms"][0]), places=6)
        pair["tone"] = "a"
        with self.assertRaises(ValueError):
            check_hidden(orig, pair)

    def test_open_port_cost_logic(self):
        x = receipt()
        v = read(ROOT / "results/rail/boundary.json")
        self.assertEqual(verify_challenge(x, v)["minimax"]["minimum"], 12)
        v["circuits"]["high"]["tanks_hex"][0][-1] = "1/3"
        with self.assertRaises(ValueError):
            verify_challenge(x, v)
        for n in ("mixture", "cell"):
            orig = receipt(n)
            self.assertEqual(
                verify_challenge(orig, read(ROOT / "results" / n / "boundary.json"))["minimax"][
                    "minimum"
                ],
                "infinite",
            )

    def test_cost_against_subset_enumeration(self):
        from dataclasses import replace

        from fork.model import Action

        rng = random.Random(517)
        base = build(**rail())
        for _ in range(50):
            actions = tuple(
                Action(
                    f"t{j}",
                    rng.randrange(1, 9),
                    tuple((k, Q(rng.randrange(6), 20)) for k in [0, 2] if rng.randrange(2)),
                    True,
                    "test",
                )
                for j in range(6)
            )
            m = replace(base, menu=actions, resolution=Q(rng.randrange(1, 20), 10))
            b = constraints(m)
            choices = []
            for count in range(7):
                for batch in combinations(actions, count):
                    s = tuple(None if v else 0 for v in m.claim)
                    for a in batch:
                        s = reduce_width(s, a, m)
                    width = span(m, s)
                    if width is not None and width <= m.resolution:
                        choices.append(sum(a.cost for a in batch))
            self.assertEqual(optimum(m, b)["minimum"], min(choices, default="infinite"))

    def test_binary_and_precision_prices_differ(self):
        doc = receipt("telemetry")
        qdoc = identify(doc)
        out = check_identification(doc, qdoc)
        self.assertEqual(out["minimum"], 5)
        self.assertEqual(out["upper"]["formula"], {"rise160": "1", "delta": "1"})
        self.assertEqual(out["affine_dimension"], [7, 7])
        self.assertEqual(check(doc)["plan"]["fixed_minimum"], 1)
        self.assertEqual(identify(receipt())["result"]["minimum"], "infinite")
        qdoc["result"]["minimum"] = 4
        with self.assertRaises(ValueError):
            check_identification(doc, recompute(qdoc))

    def test_structural_rank(self):
        model = build(**receipt("telemetry")["inputs"])
        directions = independent(structural(model))
        for g in model.groups:
            for i in range(10):
                t = g.lo + (g.hi - g.lo) * i / 10
                v = values(g, t)
                self.assertEqual(len(independent([*directions, v])), len(directions))

    def test_nonlinear_inequality(self):
        rng = random.Random(1581)
        for _ in range(70):
            d = Q(rng.randrange(0, 32), 8)
            k = Q(rng.randrange(1, 80), 4)
            r = Q(rng.randrange(1, 26), 4)
            x = -Q(rng.randrange(1, 25), 5)
            w = (r, x)
            if condition(w, k, d) > 0:
                z = escape(w, k, d)
                self.assertGreater(z[0], d)
                self.assertGreater(loss2(z, w), k * k)
            else:
                for y in range(-15, 15):
                    self.assertLessEqual(loss2((d, y), w), k * k)
            box = (r, r + 1, x - 1, x)
            poly = [(d, -4), (d + 4, -4), (d + 4, 4), (d, 4)]
            lo, hi = enclosure(poly, box, k)
            for _sample in range(5):
                rv = r + Q(rng.randrange(11), 10)
                xv = x - Q(rng.randrange(11), 10)
                zv = d + Q(rng.randrange(41), 10)
                y = Q(rng.randrange(-40, 41), 10)
                score = (zv * zv + y * y) * (rv * rv + xv * xv) - k * k * (
                    (rv + zv) ** 2 + (xv + y) ** 2
                )
                self.assertTrue(lo <= score <= hi)

    def test_shunt_comparison(self):
        doc = read(ROOT / "results/rail/shunts.json")
        catalog = read(ROOT / "examples/rail/shunts.json")
        r = check_qualification(receipt(), catalog, doc)
        self.assertEqual(
            r["passive_selection"], dict(id="damped-bank", cost=3, minimum_proved=True)
        )
        self.assertEqual(r["bounded_selection"]["id"], "polymer")
        self.assertLess(q(r["cases"][-1]["passive"]["supremum_mVrms_upper"]), 21)
        bad = deepcopy(doc)
        bad["result"]["cases"][2]["passive"]["status"] = "verified"
        with self.assertRaises(ValueError):
            check_qualification(receipt(), catalog, recompute(bad))

    def test_derating(self):
        r = receipt()
        self.assertEqual(harden(r, 0)["basis_points"], 7652)
        s = read(ROOT / "results/rail/harden.json")
        self.assertEqual(check_harden(r, s, radius=1)["basis_points"], 7528)
        self.assertTrue(s["largest_proved"])
        with self.assertRaises(ValueError):
            check_harden(r, s, radius=0)
        with self.assertRaises(ValueError):
            harden(r, -1)

    def test_open_series_and_repair(self):
        parent = receipt("rail/revised")
        for folder in [ROOT / "results/rail/revised", ROOT / "results/rail/revised/compact"]:
            doc = read(folder / "stress.json")
            low, high = map(q, check_stress(parent, doc)["infimum_mohm"])
            self.assertTrue(q("0.001") < low < high < q(".0011"))
            doc["proof"]["attack"]["addition_mohm"][0] = "-1"
            with self.assertRaises(ValueError):
                check_stress(parent, recompute(doc))
        child = receipt("expanded/nominal-repair")
        self.assertEqual(replay(parent, 1, child)["status"], "ambiguous")
        with self.assertRaises(ValueError):
            replay(parent, 0, child)
        with self.assertRaises(ValueError):
            replay(parent, 2, child)

    def test_model_rejection(self):
        parent = read(ROOT / "results/bit/g05-r06/initial.json")
        self.assertEqual(check(parent)["status"], "inconsistent")
        self.assertEqual(replay(parent, 1, receipt("expanded/missing-cell"))["status"], "falsified")
        m = read(ROOT / "results/spectrum/base/g05-r06.json")
        self.assertEqual(check_margin(m)["status"], "excluded")
        self.assertGreater(q(m["result"]["lower_exact"]), q(".32"))
        m["proof"]["dual"]["prices"][0] = "1"
        with self.assertRaises(ValueError):
            check_margin(recompute(m))


if __name__ == "__main__":
    unittest.main()
