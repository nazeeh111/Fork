from __future__ import annotations

import unittest
from copy import deepcopy
from unittest.mock import patch

from fork.check import check
from fork.contact import compile_price
from fork.expand import replay
from fork.io import read
from fork.operations import dispatch
from tools.cases import ROOT

from .test_kernel import receipt, replace_seal


class TestCompiler(unittest.TestCase):
    def test_closes_gap(self):
        parent = receipt("contact")
        old = read(ROOT / "results/critical/limit-8.json")
        before = check(old)["plan"]
        self.assertEqual((before["adaptive_lower"], before["fixed_minimum"]), (7, 12))
        r = "0.150001"
        fixed = dispatch(dict(op="compile-price", args=dict(receipt=parent, radius=r)))
        with (
            patch("fork.frontier.frontier", side_effect=AssertionError("specialized replay")),
            patch("fork.search.Oracle.solve", side_effect=AssertionError("optimizer replay")),
        ):
            complete = replay(parent, r, fixed)
        self.assertEqual(complete["plan"]["fixed_minimum"], 12)
        self.assertTrue(complete["plan"]["adaptive_minimum"])
        bad = deepcopy(fixed)
        bad["proof"]["portfolio"]["opponents"] = []
        with self.assertRaises(ValueError):
            check(replace_seal(bad))

    def test_extremes(self):
        for radius, want in [
            ("0", 1),
            ("1/260", 1),
            ("24/325", 2),
            ("11/100", 7),
            (".125", 9),
            (".15", 9),
            ("100", 12),
        ]:
            x = compile_price(receipt("contact"), radius)
            r = check(x)
            self.assertEqual(r["plan"]["adaptive_lower"], want)
            self.assertEqual(r["plan"]["fixed_minimum"], want)
            self.assertEqual(r["claim"]["gap_upper"], {"min": "0", "max": "0"})

    def test_out_of_scope(self):
        with self.assertRaises(ValueError):
            compile_price(receipt(), 1)
        with self.assertRaises(ValueError):
            compile_price(receipt("contact"), -1)
