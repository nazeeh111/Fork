"""Compare trace bounds with explicit systems, off-grid frequencies and sparse captures."""

from __future__ import annotations

import importlib.util
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from random import Random
from unittest import TestCase

from fork import check_trace, verify_trace
from fork.io import q, read, sha
from fork.spectral import ceiling, dot, moments
from fork.trace import parse, response, unpack
from fork.trace_files import read_job
from fork.trace_flow import advance, transition, verify_update
from tools.qualification_cases import E, R

NUMERIC = importlib.util.find_spec("scipy") is not None


class Trace(TestCase):
    def test_bernstein_off_grid(self):
        # 1-(x-1/7)^2 has a peak between ordinary test nodes.
        p = (F(47, 98), F(2, 7), F(-1, 2))
        self.assertGreaterEqual(ceiling(p), 1)
        self.assertLess(ceiling(p), F(10001, 10000))
        self.assertEqual(ceiling((F(-2), F(3))), 1)
        seed = Random(13)
        for n in (1, 2, 5, 9, 15, 23):
            values = tuple(F(seed.randrange(-10, 11), 17) for _ in range(n))
            high = ceiling(values)
            for j in range(-19, 20):
                x = F(j, 19)
                v = F(1)
                saved = [v, x]
                while len(saved) < n:
                    saved.append(2 * x * saved[-1] - saved[-2])
                self.assertLessEqual(dot(values, saved), high)
                self.assertEqual(list(moments([(x, F(1))], n)), saved[:n])

    def test_dominating_impulse(self):
        s = read_job(E)
        doc = verify_trace(s)
        p = parse(s)
        self.assertEqual(doc, read(R / "decision.json")["proof"]["trace"])
        for key, i in (("light", 0), ("heavy", 1)):
            row = unpack(p, doc["proof"][key])
            self.assertEqual(max(response(p.load, row)), q(doc["result"]["exact_outer"][i]))
        self.assertEqual(check_trace(s, doc)["status"], "falsified")
        for field, replacement in [
            ("upper", []),
            ("mix", [[0, 2]]),
            ("heavy", {"fir_ohm": ["-1"]}),
        ]:
            new = deepcopy(doc)
            new["proof"][field] = replacement
            with self.assertRaises(ValueError):
                check_trace(s, new)

    def test_contract_errors(self):
        for source, calibration in product(("permissioned", "synthetic"), (False, True)):
            s = read_job(E)
            s["source"] = source
            if calibration:
                s["history"][0]["approval"] = dict(
                    local_permission="Private signoff",
                    quality_checked=True,
                    calibration="Cal 01",
                    raw_sha256="ab" * 32,
                )
            if (source == "permissioned") == calibration:
                parse(s)
            else:
                with self.assertRaises(ValueError):
                    parse(s)
        s = read_job(E)
        s["history"][0]["drop_mv"][0] = None
        with self.assertRaises(ValueError):
            parse(s)

    @staticmethod
    def pulse():
        s = read_job(E)
        s["load_ma"] = [1, 2, 3, 4]
        s["claim"] = dict(metric="sample_mv", slot=4, limit=5, guard=1)
        s["history"] = [
            dict(
                id="one",
                reference="Constructed response",
                current_ma=[2],
                drop_mv=[2],
                error_mv="0.01",
            )
        ]
        s["fixture"].update(
            max_slots=4,
            peak_ma=2,
            error_mv="0.1",
            delivery_ma=0,
            quantum_ma="0.1",
            budget_slots=6,
            signed=True,
        )
        return s

    def test_tiny_charge_work(self):
        s = self.pulse()
        s["history"][0].update(current_ma=[1, 0, 0, 0], drop_mv=[1, 0, 0, 0], error_mv=0)
        s["claim"] = dict(metric="work_pj", limit=3, guard=1)
        response = verify_trace(s)
        self.assertEqual(check_trace(s, response)["status"], "verified")
        self.assertEqual(response["result"]["exact_outer"], ["3", "3"])

    def test_inject_extra_cost(self):
        s = read_job(E)
        base = verify_trace(s)
        x = deepcopy(base)
        x["result"]["revision"]["sharp"] = 1
        with self.assertRaises(ValueError):
            check_trace(s, x)

    def test_missing_approval(self):
        s = self.pulse()
        s["source"] = "permissioned"
        with self.assertRaises(ValueError):
            parse(s)

    def test_uniform_gain(self):
        s = self.pulse()
        s["history"][0]["current_error_ma"] = "0.02"
        p = parse(s)
        self.assertEqual(p.cap, F(201, 198))

    def test_bad_impulse(self):
        s = self.pulse()
        p = parse(s)
        with self.assertRaises(ValueError):
            unpack(p, dict(fir_ohm=[1, -3]))
        with self.assertRaises(ValueError):
            unpack(p, [[0, 1], [0, 2]])

    def test_upper_must_cover_all_slots(self):
        s = read_job(E)
        x = verify_trace(s)
        x["proof"]["upper"].pop()
        with self.assertRaises(ValueError):
            check_trace(s, x)

    def test_numerical_cases(self):
        if not NUMERIC:
            self.skipTest("Numerical search extras")
        s = self.pulse()
        cert = verify_trace(s)
        p = check_trace(s, cert)
        self.assertEqual(p["status"], "ambiguous")
        self.assertEqual(p["plan"]["minimum_slots"], 6)
        drive = list(map(F, p["plan"]["requests"][0]["current_ma"]))
        obs = dict(
            format="fork.trace-observation/1",
            parent=sha(cert),
            reference="Resistor-only test",
            captures=[dict(delivered_ma=list(map(str, drive)), drop_mv=list(map(str, drive)))],
        )
        follow = advance(s, cert, obs)
        self.assertEqual(verify_update(s, cert, obs, follow)["status"], "verified")
        bad = deepcopy(obs)
        bad["captures"][0]["delivered_ma"][0] = "1.9"
        with self.assertRaises(ValueError):
            transition(s, cert, bad)
        bad = deepcopy(follow)
        bad["spent_slots"] = 0
        with self.assertRaises(ValueError):
            verify_update(s, cert, obs, bad)
        s["fixture"]["max_slots"] = 3
        d = verify_trace(s)
        self.assertEqual(d["result"]["plan"]["status"], "indistinguishable")
        s["history"][0].update(current_ma=[2, 0], drop_mv=[2, 20])
        t = verify_trace(s)
        self.assertEqual(check_trace(s, t)["status"], "inconsistent")
