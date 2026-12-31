"""The checker must reason about all retentions, including tangencies."""

from __future__ import annotations

from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from unittest.mock import patch

from fork.carryover_search import separate
from fork.poly import evaluate, mul
from fork.retention import exclude, exposure, interpolate, order, positive_point, realize, score


class Retention(TestCase):
    def test_exact_positive_point(self):
        for degree in range(1, 5):
            for row in product(range(-1, 2), repeat=degree + 1):
                z = positive_point(row, F(0), F(1))
                if z is not None:
                    self.assertGreater(evaluate(row, z), 0)
                else:
                    self.assertTrue(all(evaluate(row, F(k, 40)) <= 0 for k in range(41)))
        # A narrow open interval, a rational double root and two edge roots.
        p = mul((-137, 1000), (137001, -1000000))
        r = positive_point(p, F(0), F(1))
        self.assertTrue(F(137, 1000) < r < F(137001, 1000000))
        self.assertIsNone(positive_point((-1, 6, -9), F(0), F(1)))
        edge = mul((-1, 6, -9), (0, 1, -1))
        self.assertIsNone(positive_point(edge, F(0), F(1)))
        self.assertIsNone(positive_point((0, 0, 1), F(0), F(0)))
        self.assertIsNotNone(positive_point((0, 1, -1000001), F(0), F(1)))

    def test_mixed_scaling_and_nongrid_game(self):
        a, b = F(0), F(1)
        for rows in [
            ((-7, 8, 8), (5, -16, 8)),
            ((-7, 8, 8), (5, -7, -7)),
            ((0, 1, -1), (-1, 3, -2), (2, -3)),
            ((-1, 6, -9), (1,)),
            ((-24, 10, 16), (30, -45)),
            ((-1, 4, -4), (0, 0, 1)),
            ((F(-1001, 1000), 4, -4), (1, -3)),
            ((-1, 6, -9, 1), (1, -10, 23)),
        ]:
            bad, lam = separate(rows, (a, b))
            if bad is None:
                exclude(rows, list(lam), (a, b))
            else:
                self.assertTrue(all(score(row, bad) > 0 for row in rows))
        with self.assertRaises(ValueError):
            exclude(((0, 1), (-1, 0)), [1, 0], (a, b))
        with self.assertRaises(ValueError):
            exclude(((0, 1), (-1, 0)), [0, 0], (a, b))

    def test_sturm_handles_endpoints_and_interior_double_roots(self):
        p = mul(mul((0, 1, -1), (-1, 6, -9)), (-1, 8, -16))
        positive_point.cache_clear()
        with patch("fork.retention.nonnegative", return_value=False):
            self.assertIsNotNone(positive_point(p, F(0), F(1)))
            self.assertIsNone(positive_point(tuple(-k for k in p), F(0), F(1)))
            self.assertIsNone(positive_point(mul((0, 1), (-1, 6, -9)), F(0), F(1)))
        positive_point.cache_clear()

    def test_unknown_function_crosses_every_box(self):
        modes = [(F(1, 2), F(1))]
        boxes = [((0,), F(0), F(0)), ((3, 2), F(1), F(2)), ((3, 0, 4), F("1.1"), F("1.5"))]
        fit = realize(boxes, modes)
        for p, low, high in boxes:
            self.assertTrue(low <= interpolate(fit, score(p, modes)) <= high)
        bad = [*boxes, ((4,), F(2), F(4))]
        with self.assertRaises(ValueError):
            realize(bad, modes)
        self.assertIn((1, 0, -4), order(bad))
        self.assertNotIn((1, -2), order(bad))  # Touching boxes may tie.
        self.assertEqual(exposure([F(5), F(2), F(0)], F(1)), (0, 3, 24))
