"""The search sampler may vary. The checker and evidence must not."""

from __future__ import annotations

from importlib.util import find_spec
from unittest import TestCase, skipUnless

from bench.seeding import scenario
from fork import check, verify
from fork.io import q
from fork.model import build
from fork.search import Oracle
from fork.seeding import seed


class Sampling(TestCase):
    def test_columns_reallocated_without_readings(self):
        x = scenario(8, 7163)
        p = x["design"]["plant"]
        m = build(**x)
        t = set(map(q, p["tones_hz"].values()))
        cases = {}
        for rule in ("geometric", "uniform", "workload"):
            oracle = Oracle(m, grid=7)
            seed(oracle, m, p, rule, 18)
            sites = oracle.sites[m.groups[0]]
            self.assertEqual(len(sites), 8)
            self.assertIn(min(t), sites)
            self.assertIn(max(t), sites)
            cases[rule] = sites
        self.assertEqual(cases["workload"], t)
        self.assertNotEqual(cases["uniform"], t)
        self.assertNotEqual(cases["geometric"], t)
        with self.assertRaises(ValueError):
            seed(oracle, m, p, "external", 3)
        with self.assertRaises(ValueError):
            seed(oracle, m, p, "geometric", -1)

    @skipUnless(find_spec("scipy") is not None, "Needs optional numerical search")
    def test_irregular_replay(self):
        x = scenario(8, 7163)
        cert = verify(**x, grid=7, support="workload", steps=8)
        self.assertEqual(check(cert, **x)["status"], "ambiguous")
        self.assertLess(float(cert["result"]["claim"]["gap_upper"]["max"]), 0.1)
