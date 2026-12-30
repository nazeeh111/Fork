"""Advisory timing changes. Every endpoint carries a fresh independent check."""

from __future__ import annotations

import importlib.util
from copy import deepcopy
from unittest import TestCase

from fork import check_qualification, qualify
from fork.io import read
from fork.operations import dispatch
from fork.portfolio import READINGS
from fork.trace_files import read_job
from fork.tradeoffs import check, run
from tests.test_calibration import simple
from tests.test_portfolio import E
from tools.cases import ROOT


class Alternatives(TestCase):
    def test_timing_curve_and_missing_break(self):
        base = ROOT / "examples/accelerator"
        spec = read_job(base)
        ask = read(base / "requirements.json")
        menu = read(base / "meters.json")
        defaults = deepcopy(ask)
        args = dict(spec=spec, ask=ask, menu=menu)
        d = dispatch(dict(op="tradeoffs", args=args))
        z = dispatch(dict(op="tradeoffs-check", args=dict(args, document=d)))
        self.assertEqual(z["first_within_budget"], 3)
        self.assertEqual(
            [(r["first"], r["last"], r["minimum_credits"]) for r in z["ranges"]],
            [(0, 2, None), (3, 3, 2), (4, 9, 1)],
        )
        for k in range(10):
            price = qualify(spec, dict(ask, max_delay_slots=k), menu=menu)["result"][
                "minimum_credits"
            ]
            r = next(r for r in z["ranges"] if r["first"] <= k <= r["last"])
            self.assertEqual(price, r["minimum_credits"])
        self.assertEqual(ask, defaults)
        self.assertNotIn("request", z)
        bad = deepcopy(d)
        bad["proof"]["ends"] = [p for p in bad["proof"]["ends"] if p["delay"] != 3]
        with self.assertRaisesRegex(ValueError, "price breakpoint"):
            check(spec, ask, menu, bad)
        bad = deepcopy(d)
        bad["proof"]["controls"][-1]["perfect"]["schedule_ma"] = [0] * 12
        with self.assertRaises(ValueError):
            check(spec, ask, menu, bad)

    def test_relaxations_are_different_claims(self):
        s, a, m = read_job(E), read(E / "requirements.json"), read(E / "meters.json")
        for subset, price, expected in (
            ([0], 9, "exposure"),
            ([1], 9, "instrument_choices"),
            ([0, 1], 2, "budget"),
            ([0, 1], 3, "available"),
        ):
            menu = dict(m, offers=[m["offers"][i] for i in subset], budget=price)
            d = run(s, a, menu)
            z = check(s, a, menu, d)
            self.assertEqual(z["diagnostics"][0]["limiting_factor"], expected)
        a = dict(a, max_delay_slots=0)
        d = run(s, a, m)
        self.assertEqual(check(s, a, m, d)["diagnostics"][0]["limiting_factor"], "linear_core")
        self.assertEqual(
            run(dict(s, history=[], mass_cap_ohm=2), a, m)["result"]["status"], "unresolved"
        )

    def test_signed_proof_replays_without_solver(self):
        from bench.current_study import ASK
        from bench.reset_ports import HERE, protocol
        from bench.reset_study import inputs

        key, s = next((k, v) for k, v in inputs() if k == "D-1-2")
        menu = protocol()
        d = read(HERE / "proofs" / (key + ".json"))
        z = check_qualification(s, ASK, d, menu=menu)
        self.assertEqual(z["status"], "request")
        self.assertTrue(z["opponents"][0]["integer_cut"]["nodes"] > 0)
        r = dict(
            format=READINGS,
            parent=z["plan_id"],
            readings=[
                dict(
                    id=z["tests"][0],
                    readback_ma=z["request"]["command_ma"],
                    drop_mv=100,
                    reference="Synthetic excess",
                )
            ],
        )
        child = qualify(s, ASK, menu=menu, previous=d, report=r)
        fresh = check_qualification(s, ASK, child, menu=menu, report=r)
        self.assertEqual(fresh["status"], "counterexample")
        self.assertIn("Other schedules remain open", fresh["reason"])
        d["proof"]["portfolio"]["cuts"][0]["empty_system"]["narrow"] = []
        d["proof"]["portfolio"]["cuts"][0]["empty_system"]["empty"] = [[0, 1]]
        with self.assertRaises(ValueError):
            check_qualification(s, ASK, d, menu=menu)

    def test_mixed_readback_intersects(self):
        from fork.io import q
        from fork.meter import Offer, observations, value
        from fork.portfolio import machine

        s, a, m = read_job(E), read(E / "requirements.json"), read(E / "meters.json")
        d = qualify(s, a, menu=m)
        job = machine(s, a, d["proof"]["core"])
        t = [
            Offer("test" + str(j), q(i), q(0), q(0), q(e), 1)
            for j, (i, e) in enumerate(((2, "0.01"), ("2.05", "0.001"), (3, "0.3")))
        ]
        reports = [
            dict(readback_ma=x.command, drop_mv=q(v))
            for x, v in zip(t, ["1.96", "2.009", "3.24"], strict=True)
        ]
        z = observations(job, t, reports)
        self.assertFalse(z["linear_excluded"])
        self.assertFalse(z["upper_attainable"])
        for trial in t:
            self.assertLessEqual(
                value(z["schedule_curve"], trial.command), trial.command + 2 * trial.error
            )

    def test_long_dwell_without_density(self):
        if not importlib.util.find_spec("scipy"):
            self.skipTest("Optional integer search")
        history = [1] + ["0.9"] * 7
        s = simple(
            [3, 1, 0, 0, 0, 0, 0, 0], 5, step="0.01", decay=history, delivery="0.06", error="0.25"
        )
        m = read(E / "meters.json")
        a = dict(finish_slot=8, quantum_ma=1, peak_ma=3, max_delay_slots=3, linear_through_ma=1)
        z = check(s, a, m, run(s, a, m))
        self.assertEqual(z["status"], "analyzed")
