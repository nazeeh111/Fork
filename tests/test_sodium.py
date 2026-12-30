"""Masks and independent policy checks, using generated pulses only."""

from __future__ import annotations

from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from bench import sodium, sodium_score
from bench.sodium_agents import discrimination, forest, policies
from bench.sodium_data import HEADER, masked, visible
from fork.io import Q, sha


def synthetic_records(eligible, variant=0):
    class Hidden:
        def __str__(self):
            raise AssertionError("Tried to inspect a hidden voltage")

    yield HEADER
    yield HEADER
    for step in range(3, 58, 6):
        yield [str(step - 1), "0", "50", "2.73", "0.002"]
        for n in range(1, 56):
            index = n // 5
            delta = 160000 + min(200000, index * index * 330 if variant else 4000 * index)
            s = f"{2.73 - delta / 1e6:.6f}" if index in eligible and n % 5 == 0 else Hidden()
            yield [str(step), "2", str(50 + 100 * n), s, "-1"]


class Transfer(TestCase):
    def test_noise_information(self):
        v = discrimination([Q(4), Q(4)], [0, 1], 5)
        self.assertEqual(v, (0, 0, 0, 0))
        v = discrimination([Q(0), Q(5)], [0, 1], 5)
        self.assertEqual(v[1:], (0.5, 0.5, 0.5))
        v = discrimination([Q(0), Q(20)], [1, 1], 5)
        self.assertEqual(v[1:], (1, 0, 0))
        self.assertEqual(discrimination([Q(0), Q(20)], [1, 0], 5)[1:], (1, 1, 1))

    def test_temporal_masks(self):
        for stage in ("pilot", "forecast", "score"):
            ids = visible(stage)
            views, meta = masked(iter(synthetic_records(ids)), "2-1", stage)
            self.assertEqual(len(views), 10)
            self.assertEqual(meta["duplicate_headers"], 1)
            self.assertEqual(len(views["2-1_step03"]["uv"]), len(ids))
            if stage != "score":
                self.assertNotIn("audit", views["2-1_step03"])
        with self.assertRaises(ValueError):
            visible("all")

    def test_agent_and_score_with_holdouts(self):
        dev = Random(301)
        bank = {
            str(i): (
                dev.randint(2500000, 4200000),
                [110000 + i * 1500 + k * 2000 for k in range(10)],
            )
            for i in range(121)
        }
        agent = forest(dict(list(bank.items())[:12]))
        res = policies((2750000, 2400000), bank, agent)
        self.assertEqual(set(res["questions"]["2500000-5000"]["choice"].values()), {0})

        def data(stage):
            traces = {}
            audit = {}
            for k in ("1", "2", "3-low-pulse"):
                views, meta = masked(
                    iter(synthetic_records(visible(stage), int(k == "1"))), k, stage
                )
                traces.update(views)
                audit[k] = meta
            return traces, audit

        with (
            TemporaryDirectory() as tmp,
            patch("bench.sodium.calibration", return_value=bank),
            patch("bench.sodium.forest", return_value=agent),
            patch("bench.sodium.frames", side_effect=data),
            patch("bench.sodium_score.frames", side_effect=data),
        ):
            root = Path(tmp)
            pilots = sodium.assign(root, True)
            with self.assertRaises(ValueError):
                sodium.predictions(root, "wrong", True)
            forecast = sodium.predictions(root, sha(pilots), True)
            with self.assertRaises(ValueError):
                sodium_score.summary(root, "wrong", True)
            tab = sodium_score.summary(root, sha(forecast), True)
            self.assertEqual(tab["conditions"]["starts"], 30)
            for s in tab["results"].values():
                self.assertEqual(
                    s["aggregate"]["Transport"]["raw"]["wait"],
                    s["aggregate"]["Matched"]["raw"]["wait"],
                )
            full = sodium_score.summary(root, sha(forecast))
            self.assertEqual(tab, full)
