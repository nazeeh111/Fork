"""Hold the evidence fixed while changing the forecast input."""

from __future__ import annotations

import subprocess
import sys
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from fork import history_models, revisit
from fork.io import read
from fork.operations import dispatch
from fork.predict import simulate, simulator
from tests.test_carryover import E, reply, sample
from tests.test_manifest_gate import invoke
from tests.test_revisit import inputs


def replay(data, doc, returns):
    opts = dict(data, decision=doc, returns=returns)
    opts["setup"] = opts.pop("fixture", None) or opts.pop("probes")
    return history_models(**opts)


class Executable(TestCase):
    def test_one_pair_agrees_on_both_experiments(self):
        job = sample()
        doc = read(E / "memory-decision.json")
        returns = read(E / "memory.json")
        pair = replay(job, doc, returns)
        self.assertTrue(pair["disagree_on_claim"])
        x, a, b = simulate(pair)
        self.assertEqual(x, (3, 3, 3, 3))
        self.assertEqual(max(a), 3)
        self.assertEqual(max(b), F("8.07"))
        for name in ("lower", "adverse"):
            run = simulator(pair[name], F(1))
            for obs in pair["observations"]:
                hist = tuple(map(F, obs["prefix_ma"]))
                last = list(run((*hist, F(0))))[-1]
                lo, hi = map(F, obs["interval_ohm"])
                self.assertTrue(lo <= last <= hi)
        _, aa, bb = simulate(pair, [1, 0, 0, 1])
        self.assertEqual(aa, bb)
        self.assertEqual(max(aa), 1)
        with self.assertRaises(ValueError):
            simulate(pair, [3] * 5)
        returns["readings"][0]["contrast_mv"] = 3
        with self.assertRaises(ValueError):
            replay(job, doc, returns)

    def test_sometimes_both_examples_fail(self):
        case = inputs()
        prior = revisit(**case)
        obs = reply(prior, contrast_mv=2)
        d = revisit(**case, previous=prior, returns=obs)
        pair = replay(case, d, obs)
        self.assertFalse(pair["disagree_on_claim"])
        _, a, b = simulate(pair)
        self.assertGreater(max(a), F("3.5"))
        self.assertGreater(max(b), F("3.5"))

    def test_unobserved_and_post_test_histories(self):
        for mode in ("revisit", "independent", "followup", "favorable"):
            case = inputs(mode)
            doc = revisit(**case)
            pair = replay(case, doc, None)
            _, a, b = simulate(pair)
            self.assertTrue(max(a) <= F("3.5") < max(b))
            self.assertEqual(b, tuple(map(F, doc["result"]["alternative"]["drop_mv"])))
            r = reply(doc, contrast_mv=0)
            after = revisit(**case, previous=doc, returns=r)
            if after["result"]["status"] == "verified":
                with self.assertRaises(ValueError):
                    replay(case, after, r)
            else:
                pair = replay(case, after, r)
                self.assertTrue(pair["disagree_on_claim"])

    def test_data_only_agent(self):
        opts = sample()
        opts.update(
            setup=opts.pop("probes"),
            decision=read(E / "memory-decision.json"),
            returns=read(E / "memory.json"),
        )
        self.assertEqual(dispatch(dict(op="history-models", args=opts)), history_models(**opts))

    def test_standalone_predictor_and_detached_output(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            args = (
                "carryover-check",
                E,
                E / "memory-decision.json",
                "--returns",
                E / "memory.json",
            )
            target = root / "pair"
            self.assertEqual(invoke(*args, "--models", target, "--gate"), 1)
            self.assertEqual(invoke(*args, "--check-models", target), 0)
            script = E.parents[1] / "fork/predict.py"
            result = subprocess.run(
                [sys.executable, "-B", "-S", "-I", script, target / "models.json"],
                cwd=root,
                capture_output=True,
                check=True,
            )
            table = target / "predictions.csv"
            self.assertEqual(result.stdout, table.read_bytes())
            table.write_bytes(result.stdout.replace(b"807/100", b"1"))
            self.assertEqual(invoke(*args, "--check-models", target), 2)
            self.assertEqual(invoke(*args, "--models", target), 2)
