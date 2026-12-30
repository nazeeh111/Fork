"""Independent principal minors, rank deficiency and a long-memory port."""

from __future__ import annotations

import importlib.util
from fractions import Fraction as F
from itertools import combinations, permutations, product
from unittest import TestCase, skipUnless

from fork import check_trace, verify_trace
from fork.toeplitz import complete, nodes
from fork.trace import parse, unpack
from tests.test_calibration import simple


def psd(a):
    for k in range(1, len(a) + 1):
        for indices in combinations(range(len(a)), k):
            d = 0
            for perm in permutations(indices):
                t = 1
                for i, j in zip(indices, perm, strict=True):
                    t *= a[abs(i - j)]
                swaps = sum(y < x for i, x in enumerate(perm) for y in perm[i + 1 :])
                d += (-1) ** swaps * t
            if d < 0:
                return False
    return True


class Histories(TestCase):
    def test_all_principal_minors(self):
        for tail in product(range(-2, 3), repeat=3):
            r = (2, *tail)
            try:
                port = complete([2, *[2 * i for i in tail]], 4)
            except ValueError:
                self.assertFalse(psd(r), r)
            else:
                self.assertTrue(psd(r), r)
                self.assertEqual(port, r)

    def test_extension_and_singular(self):
        self.assertEqual(complete([1, -2], 8), tuple((-1) ** j for j in range(8)))
        self.assertEqual(complete([1, 0, -2], 9), (1, 0, -1, 0, 1, 0, -1, 0, 1))
        self.assertEqual(complete([1, 1], 6), tuple(F(1, 2**i) for i in range(6)))
        self.assertEqual(complete([0], 12), (0,) * 12)
        for x in ([0, 1], [1, 2, 1], [1, "2.0000000000001"]):
            with self.assertRaises(ValueError):
                complete(x, len(x))

    def test_nonnegative_density_not_required(self):
        s = simple([1] * 8, 10, decay=[1] + ["0.9"] * 7)
        p = parse(s)
        with self.assertRaisesRegex(ValueError, "density"):
            unpack(p, dict(fir_ohm=s["history"][0]["drop_mv"]))
        doc = verify_trace(s)
        self.assertIn("lag_ohm", doc["proof"]["heavy"])
        self.assertEqual(check_trace(s, doc)["exact_outer"], ["73/10", "73/10"])

    @skipUnless(importlib.util.find_spec("numpy"), "Optional numerical SPICE export")
    def test_gram_realization(self):
        from math import cos

        for data in ([1, 1], [1, 0, -2], [1, 2], [1, -2], [1] + ["0.9"] * 7):
            vector = complete(data, 10)
            modes = nodes(vector)
            for i, r in enumerate(vector):
                self.assertAlmostEqual(float(r), sum(w * cos(i * t) for t, w in modes), places=9)
