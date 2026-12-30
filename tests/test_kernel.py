"""Checks of the trusted arithmetic and the rejection paths. No numerical dependencies."""

from __future__ import annotations

import itertools
import math
import random
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from fork import check
from fork.check import display
from fork.cover import cut, gain, minimum
from fork.io import Q, encode, loads, q, read, sha, write
from fork.model import Action, build, program
from fork.poly import at, bern, combine, dominates, maximize, nonnegative, ratio, split
from fork.proof import point, replay
from tools.cases import ROOT, rail


def replace_seal(doc):
    doc["certificate_sha256"] = sha({k: v for k, v in doc.items() if k != "certificate_sha256"})
    return doc


def receipt(name="rail"):
    return read(ROOT / "results" / name / "receipt.json")


def poly(p, x):
    return sum(c * x**i for i, c in enumerate(p))


def controls(c, z):
    order = len(c) - 1
    return sum(math.comb(order, j) * a * z**j * (1 - z) ** (order - j) for j, a in enumerate(c))


class Kernel(unittest.TestCase):
    def test_number_contract(self):
        self.assertEqual(q("-.125"), Q(-1, 8))
        self.assertEqual(q("12.50e-1"), Q(5, 4))
        self.assertEqual(loads('{"value":0.00100}'), {"value": "0.00100"})
        for bad in [
            "-0/0",
            "1e1000",
            "2e-999",
            True,
            float("inf"),
            float("nan"),
            None,
            {},
            ["1"],
            "1_2",
            "   1",
        ]:
            with self.subTest(bad=bad), self.assertRaises((ValueError, ZeroDivisionError)):
                q(bad)
        for bad in ('{"x":1,"x":1}', "NaN", "-Infinity", "[1,]"):
            with self.assertRaises(ValueError):
                loads(bad)
        self.assertEqual(encode({"b": Q(2, 7), "a": 0.1}), b'{"a":"0.1","b":"2/7"}\n')

    def test_immutable_record(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "f.json"
            write(path, {"x": 1})
            inode = path.stat().st_ino
            write(path, {"x": 1})
            self.assertEqual(inode, path.stat().st_ino)
            with self.assertRaises(FileExistsError):
                write(path, {"x": 2})
            link = path.with_name("copy.json")
            link.symlink_to(path)
            with self.assertRaises(FileExistsError):
                write(link, {"x": 1})
            self.assertEqual(read(path), {"x": 1})

    def test_bernstein_change_of_basis(self):
        rng = random.Random(8128)
        for n in range(12):
            for _ in range(7):
                p = tuple(rng.randrange(-20, 30) for _ in range(n + 1))
                a = Q(rng.randrange(-10, 20), 11)
                b = a + Q(rng.randrange(1, 25), 7)
                z = Q(rng.randrange(100), 100)
                m = math.lcm(a.denominator, b.denominator)
                for size in (n, n + 2):
                    c = bern(p, size, a, b)
                    expected = poly(p, a + (b - a) * z) * math.factorial(size) * m**size
                    self.assertEqual(controls(c, z), expected)
                    lft, rgt = split(c)
                    self.assertEqual(controls(lft, z), controls(c, z / 2) * 2**size)
                    self.assertEqual(controls(rgt, z), controls(c, (1 + z) / 2) * 2**size)

    def test_global_dip_between_samples(self):
        lo, hi = Q(0), Q(1)
        z = (10**16, -2 * 10**16, 10**16)
        self.assertTrue(nonnegative(z, lo, hi))
        self.assertFalse(nonnegative(z, lo, hi, strict=True))
        n = 10**11
        d = (n * n - 1, -2 * n * (3 * n + 17), (3 * n + 17) ** 2)
        self.assertTrue(all(poly(d, Q(k, 24)) > 0 for k in range(25)))
        self.assertFalse(nonnegative(d, lo, hi))
        self.assertFalse(dominates(ratio([0, 2, -2]), lo, hi, Q(4999999, 10000000)))
        self.assertTrue(dominates(ratio([0, 2, -2]), lo, hi, Q(1, 2)))

    def test_random_rational_combinations(self):
        rng = random.Random(927)
        for _ in range(30):
            terms = tuple(
                (
                    Q(rng.randint(-10, 10), 11),
                    ratio([rng.randint(-5, 5), rng.randint(-9, 9), 1], [1, 0, rng.randint(1, 10)]),
                )
                for _ in range(3)
            )
            u = combine(terms)
            cap, loc, value = maximize(u, Q(1, 10), Q(15))
            self.assertTrue(dominates(u, Q(1, 10), Q(15), cap))
            self.assertLessEqual(cap - value, Q(1, 10**7))
            self.assertEqual(at(u, loc), value)
            for j in range(1, 151, 7):
                t = Q(j, 10)
                self.assertEqual(at(u, t), sum(c * at(k, t) for c, k in terms))
                self.assertLessEqual(at(u, t), cap)

    def test_signed_rounding(self):
        for n in range(-87, 87):
            x = Q(n, 17)
            self.assertLessEqual(q(display(x)), x)
            self.assertLessEqual(x, q(display(x, up=True)))
            self.assertLessEqual(q(display(x, up=True)) - q(display(x)), Q(1, 10**8))

    def test_discrete_price_against_exhaustion(self):
        rng = random.Random(779)
        for n in range(1, 8):
            for _ in range(30):
                a = [
                    Action("t" + str(j), rng.randint(1, 16), ((j, Q(1)),), True, "a")
                    for j in range(n)
                ]
                bs = [
                    frozenset(x.key for x in a if rng.choice((True, False)))
                    for _ in range(rng.randint(0, 14))
                ]
                brute = []
                for v in itertools.product((False, True), repeat=n):
                    keys = tuple(x.key for j, x in enumerate(a) if v[j])
                    if all(set(keys) & b for b in bs):
                        brute.append((sum(j.cost for j in a if j.key in keys), keys))
                self.assertEqual(minimum(bs, a), min(brute, default=None))

    def test_shared_endpoint_is_not_information_for_worst_case(self):
        m = Action("m", 3, ((0, Q(1)),), True, "ok")
        pair = ((Q(1),), (Q(3),))
        self.assertEqual(cut(pair, [m]), frozenset())
        self.assertEqual(gain(pair, m), 1)
        other = ((Q(1),), (Q(2),))
        self.assertEqual(gain(other, m), Q(1, 2))
        exact = Action("ideal", 3, ((0, Q(0)),), True, "ok")
        self.assertEqual(gain(other, exact), 1)
        self.assertEqual(gain((other[0], other[0]), exact), 0)


class Certificates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = receipt()

    def test_rail(self):
        r = check(self.doc, **rail())
        self.assertEqual(r["status"], "ambiguous")
        self.assertEqual(r["plan"]["fixed_minimum"], 12)
        self.assertTrue(r["plan"]["adaptive_minimum"])
        self.assertEqual(r["plan"]["request"]["action"], "sweep-b")
        self.assertLessEqual(q(r["claim"]["gap_upper"]["max"]), Q(1, 10000))

    def test_semantic_forgery_with_repaired_hash(self):
        for action in (
            "result",
            "price",
            "cap",
            "profile",
            "atom",
            "mass",
            "experiment",
            "edge",
            "evidence",
            "branch",
            "claim",
            "strict",
            "fake_isolation",
        ):
            d = deepcopy(self.doc)
            high = d["proof"]["max"]
            plan = d["proof"]["portfolio"]
            match action:
                case "result":
                    d["result"]["status"] = "verified"
                case "price":
                    high["bound"]["prices"][0] = "-1/10000"
                case "cap":
                    high["bound"]["caps"][-1] = 0
                case "profile":
                    high["bound"]["upper"] = 0
                case "atom":
                    high["witness"][0][0][1] = "-1"
                case "mass":
                    high["witness"][0][0][2] = 1000000
                case "experiment":
                    plan["selected"] = []
                case "edge":
                    plan["opponents"] = []
                case "evidence":
                    d["inputs"]["evidence"]["observations"][0]["value"] = -15
                case "branch":
                    d["result"]["plan"]["adaptive_lower"] = 0
                case "claim":
                    d["inputs"]["claim"]["limit"] = 5000
                case "strict":
                    d["inputs"]["claim"]["resolution"] = 0
                case "fake_isolation":
                    plan["opponents"][0][1] = plan["opponents"][0][0]
            d["input_sha256"] = sha(d["inputs"])
            replace_seal(d)
            with self.subTest(action=action), self.assertRaises(ValueError):
                check(d)

    def test_input_substitution(self):
        m = rail()
        m["design"]["id"] = "other-machine"
        with self.assertRaises(ValueError):
            check(self.doc, **m)
        with self.assertRaises(ValueError):
            check(self.doc, secret=1)

    def test_bad_design_contract(self):
        for field in (
            "cap",
            "frequency",
            "mistyped",
            "reuse",
            "permission",
            "over",
            "stage",
            "condition",
            "empty",
            "error",
            "cost",
            "seen",
            "absent",
        ):
            x = rail()
            b = x["budget"]
            a = b["actions"][0]
            plant = x["design"]["plant"]
            trial = {"action": "sweep-a", "values": {"a.re": 12, "a.im": 0}, "reference": "fixture"}
            match field:
                case "cap":
                    plant["blocks"][0]["cap"] = 0
                case "frequency":
                    plant["tones_hz"]["b"] = 8000
                case "mistyped":
                    a["permitted"] = 1
                case "reuse":
                    x["evidence"]["trials"] = [trial, trial]
                case "permission":
                    a["permitted"] = False
                    x["evidence"]["trials"] = [trial]
                case "over":
                    b["limit"] = 1
                    x["evidence"]["trials"] = [trial]
                case "stage":
                    plant["blocks"][0]["stage"] = True
                case "condition":
                    x["design"]["condition"] = "another state"
                case "empty":
                    plant["load_rms_A"] = {}
                case "error":
                    a["error"]["a.re"] = -1
                case "cost":
                    a["cost"] = 0
                case "seen":
                    del trial["values"]["a.im"]
                    x["evidence"]["trials"] = [trial]
                case "absent":
                    a["error"]["unknown"] = 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                build(**x)

    def test_pair_cost_witnesses(self):
        m = build(**rail())
        p = self.doc["proof"]["portfolio"]
        for w in p["opponents"]:
            self.assertGreater(point(program(m, "pair"), w), m.resolution)
        _lo, hi, empty = replay(program(m, "pair", p["selected"]), p["separation"])
        self.assertTrue(empty or hi <= m.resolution)
        self.assertEqual(check(receipt("thermal"))["plan"]["status"], "indistinguishable")

    def test_octaves(self):
        from tools.octaves import check_order

        root = ROOT / "examples/octaves"
        d = read(root / "order.json")
        self.assertGreater(q(check_order(d)["ratio_lower"]), Q(12))
        self.assertEqual(check(read(root / "grid-5.json"))["status"], "unresolved")
        self.assertEqual(check(read(root / "grid-15.json"))["status"], "ambiguous")
        d["certificate"]["minimum_tanks_to_violate"] = 15
        with self.assertRaises(ValueError):
            check_order(d)


if __name__ == "__main__":
    unittest.main()
