"""A numerical commitment is never interpreted as an instrument authorization."""

from __future__ import annotations

import unittest
from copy import deepcopy

from fork.io import q, read, sha
from integrations.trial import advance, forecast, score
from tools.cases import ROOT

from .test_kernel import receipt


def bundle():
    p = ROOT / "results"
    h = p / "handoff"
    return [
        receipt("cell"),
        read(h / "before.json"),
        read(p / "loops/archive/1/observation.json"),
        receipt("loops/archive/1"),
        read(h / "after.json"),
        read(h / "target.json"),
    ]


class Trial(unittest.TestCase):
    def test_signed_step(self):
        p, b, o, c, a, t = bundle()
        self.assertEqual(forecast(p), b)
        self.assertEqual(advance(p, b, o, c, expected=sha(b)), a)
        result = score(p, b, o, c, a, t, start=sha(b), finish=sha(a))
        self.assertEqual(result, read(ROOT / "results/handoff/score.json"))
        self.assertGreater(q(result["improvement_mW"]), 0)
        self.assertFalse(result["strict_improvement_over_error_box"])
        lo, hi = map(q, result["improvement_bounds_mW"])
        self.assertLess(lo, 0)
        self.assertGreater(hi, 0)

    def test_disallow_direct_target_and_wrong_digest(self):
        with self.assertRaises(ValueError):
            forecast(receipt("rail"))
        p, b, o, c, a, t = bundle()
        for i, k, value in [
            (1, "predicted_mW", "7"),
            (4, "predicted_mW", "7"),
            (5, "condition", "elsewhere"),
            (5, "before", "fake"),
            (5, "errors", {"f10.re": 0, "f20.re": -1}),
            (5, "values", {"f10.re": 20}),
        ]:
            data = deepcopy([p, b, o, c, a, t])
            data[i][k] = value
            with self.subTest(k=k, i=i), self.assertRaises(ValueError):
                score(*data, start=sha(b), finish=sha(a))

    def test_target_radius(self):
        p, b, o, c, a, t = bundle()
        t["errors"] = dict.fromkeys(t["errors"], 0)
        answer = score(p, b, o, c, a, t, start=sha(b), finish=sha(a))
        self.assertTrue(answer["strict_improvement_over_error_box"])
        self.assertEqual(answer["improvement_bounds_mW"][0], answer["improvement_mW"])
