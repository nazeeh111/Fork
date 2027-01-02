"""Cross-check the deciding edges independently of the numerical search."""

import copy
import unittest
from fractions import Fraction as F

from . import gripper, replicas


class Grip(unittest.TestCase):
    def test_shorter_tests_have_opponents(self):
        result = gripper.arithmetic(gripper.spec())
        self.assertEqual([r["slot"] for r in result["cheaper"]], [4, 6, 7])
        for row in result["cheaper"]:
            lower, upper = map(F, row["targets_um"])
            self.assertLessEqual(lower, 56)
            self.assertGreater(upper, 56)
            self.assertGreater(upper - lower, F(3, 2))
        self.assertEqual(F(result["width_um"]), F(3, 10))
        self.assertEqual(result["minimum"], 6)

    def test_changed_access_or_condition_invalidates_control(self):
        base = gripper.spec()
        for field, value in [("permitted", True), ("cost", 0)]:
            alt = copy.deepcopy(base)
            alt["budget"]["actions"][-1][field] = value
            with self.assertRaises(ValueError):
                gripper.arithmetic(alt)
        for doc, field in [("claim", "limit"), ("evidence", "condition")]:
            alt = copy.deepcopy(base)
            alt[doc][field] = "different"
            with self.assertRaises(ValueError):
                gripper.arithmetic(alt)

    def test_pilot_does_not_identify_final_displacement(self):
        histories = [gripper.trajectory(w, gripper.WAVE) for w in gripper.WORLDS.values()]
        self.assertEqual(histories[0][:2], histories[1][:2])
        self.assertEqual([h[-1] for h in histories], [F(195, 4), F(4009739, 62500)])
        for world, load in zip(gripper.WORLDS.values(), histories, strict=True):
            self.assertEqual(load[-1], load[1] + gripper.trajectory(world, gripper.WAIT)[-1])


class Replica(unittest.TestCase):
    v = F(8502463819, 501800000)

    def test_threshold_endpoints(self):
        limit = F(28136181, 1254500)
        tiny = F(1, 125450000)
        cases = [
            (limit - 3, "covered"),
            (limit - 3 + tiny, "still_exposed"),
            (limit + 3, "still_exposed"),
            (limit + 3 + tiny, "contact_failure"),
        ]
        for y, expected in cases:
            result, bounds = replicas.predict(6, y, self.v)
            self.assertEqual(result, expected)
            swapped, reversed_bounds = replicas.predict(y, 6, self.v)
            self.assertEqual(swapped, result)
            self.assertEqual(reversed_bounds, bounds[::-1])
            self.assertTrue(all(type(x) is F for pair in bounds for x in pair))

    def test_diagonal_and_saturation(self):
        for a, b in [(-3, 23), (6, 32), (480, 506), (506, 506)]:
            _, bounds = replicas.predict(a, b, self.v)
            self.assertEqual(len(bounds), 2)
            for lo, hi in bounds:
                self.assertEqual(lo, hi)
        for a, b in [(-3, 24), (6, 33), (479, 506), (506, 507)]:
            self.assertEqual(replicas.predict(a, b, self.v), ("inconsistent", []))
