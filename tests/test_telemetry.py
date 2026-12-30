"""Adversarial audit of the monitor, discrete obstructions and C readouts."""

from __future__ import annotations

from copy import deepcopy
from importlib.util import find_spec
from unittest import TestCase, skipUnless
from unittest.mock import patch

from fork import code_tree, integer_score, replan
from fork.adc import check_digital
from fork.clocked import check_clock
from fork.fixed import check_fixed, compile_clock, verify_kernel
from fork.io import q, read
from fork.obligations import choose, verify
from fork.operations import dispatch
from fork.stream import check_stream, evaluate
from tools.cases import ROOT

R = ROOT / "results"
E = ROOT / "examples"


class Monitors(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = read(E / "step/spec.json")
        cls.stream = read(E / "step/stream.json")
        cls.clock = read(E / "step/clock.json")

    def test_inter_sample_and_filter(self):
        with patch("fork.search.Oracle.solve", side_effect=AssertionError):
            r = check_stream(self.s, self.stream)
            self.assertEqual(list(map(q, r["bracket_ms"])), [q("3101.5625"), q(3125)])
            for name in ("passing", "failing"):
                sample = read(E / f"step/stream-{name}.json")
                result = evaluate(self.s, self.stream, sample)
                self.assertEqual(result["failure_margin_excluded"], name == "passing")
                self.assertEqual(result["pass_margin_excluded"], name == "failing")
            with self.assertRaises(ValueError):
                evaluate(self.s, self.stream, dict(sample, voltage_mv={}))
        a = deepcopy(self.stream)
        a["proof"]["lower"]["through"] = a["proof"]["lower"]["scale"] * 16
        with self.assertRaisesRegex(ValueError, "agreement"):
            check_stream(self.s, a)

    def test_unsupported_deadline_and_price(self):
        result = check_clock(self.s, self.clock)
        self.assertTrue(result["exact_fixed_count"] and result["exact_deadline"])
        self.assertEqual([a["tick"] for a in result["filter"]["samples"]], [4, 7])
        for key in ("price", "onset", "incomplete"):
            a = deepcopy(self.clock)
            if key == "price":
                a["proof"]["upper"]["certificate"]["prices"][0] = "-1"
            elif key == "onset":
                a["result"]["by_tick"] = 1
            else:
                a["proof"]["defeats"] = []
            with self.assertRaises(ValueError):
                check_clock(self.s, a)

    def test_separate_obligations(self):
        x = dict(self.s, pilot_mv=3260)
        out = choose(x)
        both = verify(x, out)
        self.assertEqual(both["accept"]["minimum"], 0)
        self.assertGreater(both["detect"]["minimum"], 0)
        with self.assertRaises(ValueError):
            verify(self.s, out)
        with self.assertRaises(ValueError):
            choose(dict(self.s, target_error_mv=50))

    def test_compiled_overflow_and_source(self):
        d, raw = compile_clock(self.s, self.clock)
        with patch("fork.fixed.generate", side_effect=AssertionError):
            z = check_fixed(self.s, self.clock, d, raw)
        self.assertEqual(z["kernel"]["weights"], [-439, 585])
        with self.assertRaises(ValueError):
            check_fixed(self.s, self.clock, d, raw.replace(b"score -=", b"score +="))
        for k in ("max_code", "pass_max", "maximum_absolute_accumulator", "weights"):
            bad = deepcopy(z["kernel"])
            bad[k] = [2**63, -1] if k == "weights" else 2**63
            with self.assertRaises(ValueError):
                verify_kernel(self.s, self.clock, bad, z["full_scale_uv"])
        with self.assertRaises(ValueError):
            compile_clock(self.s, self.clock, quantum_uv=7500)

    def test_agent_transport(self):
        package = dispatch(dict(op="compile", args=dict(spec=self.s, clock=self.clock)))
        result = dispatch(
            dict(op="compile-check", args=dict(spec=self.s, clock=self.clock, **package))
        )
        self.assertEqual(result["signals"]["ticks"], [4, 7])
        with self.assertRaises(ValueError):
            dispatch(dict(op="compile", args=dict(spec=self.s, clock=self.clock, directory="/tmp")))

    def test_code_coverage(self):
        d = E / "codes"
        spec, clock = read(d / "spec.json"), read(d / "clock.json")
        doc = read(d / "digital/proof.json")
        tree = doc["tree"]
        args = (spec, clock, doc["digital"], doc["fallback"].encode())
        r = code_tree.check_tree(*args, tree)
        self.assertEqual((r["earliest_tick"], r["relaxation_overlap"], r["nodes"]), (5, True, 9))
        with self.assertRaises(ValueError):
            code_tree.check_tree(*args, tree, quantum_uv=500)
        altered = deepcopy(tree)
        altered["proof"]["tree"]["cut"] += 1
        with self.assertRaises(ValueError):
            code_tree.check_tree(*args, altered)
        with self.assertRaises(ValueError):
            replan.validate(spec, clock, dict(doc, header=doc["fallback"]))
        with self.assertRaisesRegex(ValueError, "quantization"):
            compile_clock(spec, clock, quantum_uv=1000)

    def test_no_unproved_wait(self):
        k = "tn10-p07"
        model = read(R / f"clock/plans/{k}.json")
        path = R / f"digital/{k}"
        doc = read(path / "receipt.json")

        def replay():
            return check_digital(
                model["spec"],
                model["clock"],
                doc,
                (path / "filter.h").read_bytes(),
                quantum_uv=1000,
                full_scale_uv=5_000_000,
            )

        r = replay()
        self.assertTrue(r["exact"])
        self.assertEqual(r["earliest_tick_lower"], r["nominal_tick"] + 1)
        doc["lower"]["codes"][0] = 0
        with self.assertRaisesRegex(ValueError, "transcript"):
            replay()

    def test_integer_minimum_and_rounding(self):
        s = read(R / "short/spec.json")
        cert = read(R / "short/certificate.json")
        r = integer_score.check_score(s, cert)
        self.assertEqual(r["pass_constraint"]["bound"], -3256)
        self.assertEqual(r["fail_constraint"]["bound"], 3255)
        self.assertTrue(r["unique_minimum"])
        self.assertEqual(r["challengers_tested"], 24)
        for shift in (-1, 1):
            edit = deepcopy(cert["proof"])
            edit["threshold"] += shift
            with self.assertRaisesRegex(ValueError, "insufficient"):
                integer_score.replay(s, edit, quantum_uv=1000, full_scale_uv=5_000_000)
        mutated = deepcopy(cert)
        mutated["proof"]["pass_words"][1]["codes"][0] += 2
        with self.assertRaises(ValueError):
            integer_score.check_score(s, mutated)
        with self.assertRaises(ValueError):
            integer_score.check_score(s, cert, quantum_uv=2000)

    @skipUnless(find_spec("scipy"), "Needs numerical search")
    def test_fresh_search(self):
        from fork.clocked import plan_clock
        from fork.watch import monitor

        s = monitor(self.s)
        r = check_stream(self.s, s)
        self.assertEqual(r["status"], "bracket")
        self.assertLessEqual(q(r["bracket_ms"][1]), 3500)
        c = plan_clock(self.s, s)
        self.assertEqual(check_clock(self.s, c)["by_tick"], 7)

    @skipUnless(find_spec("scipy"), "Needs numerical search")
    def test_detuning(self):
        from bench.detune import scenario
        from fork import verify as search
        from fork.check import check

        x, _ = scenario(30041, "shifted")
        result = search(**x, steps=8, grid=9, support="phase")
        self.assertEqual(check(result, **x)["status"], "ambiguous")
