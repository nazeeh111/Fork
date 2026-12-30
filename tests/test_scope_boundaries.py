"""Release-blocking waveform cases. Check the gate and the opponent itself."""

from __future__ import annotations

from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction as F
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from bench import reset_ports, scope_replay
from fork import check_qualification, qualify
from fork.cli import main
from fork.io import q, read, write
from fork.meter import value
from fork.scope import read_returns
from fork.trace import parse, unpack
from fork.trace_files import read_job
from tests.test_portfolio import E
from tools.scope_demo import generate


def pair(folder, first, second):
    meta = dict(
        format="fork.scope/1",
        source="synthetic",
        kind="reset",
        reference="Exact artificial reset",
        slot_ns=100,
        slots=1,
        start_ns=0,
        max_gap_ns=50,
        time_error_ns=0,
        slew_mv_per_ns=0,
        voltage_error_mv=0,
        current_error_ma=0,
    )
    write(folder / "clock.json", meta)
    order = read(E / "linear-1.json")
    rows = []
    for n, (key, (amp, volts)) in enumerate(
        zip(("precision", "wide"), (first, second), strict=True), 1
    ):
        waveform = f"time_ns,current_ma,drop_mv\n25,{amp},{volts}\n75,{amp},{volts}\n"
        write(folder / f"{key}.csv", waveform.encode())
        rows.append(dict(id=key, scope=f"{key}.csv", meter="clock.json"))
        write(
            folder / f"{n}.json",
            dict(format="fork.scope-returns/1", parent=order["parent"], readings=rows),
        )


class AcquisitionProofs(TestCase):
    def cli(self, *args):
        with (
            patch("sys.argv", ["fork", *map(str, args), "--menu", str(E / "meters.json")]),
            redirect_stdout(StringIO()),
        ):
            return main()

    def decision(self, base, good):
        job = read_job(E)
        menu = read(E / "meters.json")
        initial = base / "order"
        self.assertEqual(self.cli("qualify", E, "--out", initial), 0)
        for i in (1, 2):
            ref = base / f"{i}.json"
            out = base / f"result-{i}"
            status = self.cli(
                "qualify",
                E,
                "--using",
                initial / "decision.json",
                "--reading",
                ref,
                "--out",
                out,
                "--gate",
            )
            self.assertEqual(status, 0 if good and i == 2 else 1)
            self.assertEqual(
                self.cli("qualify-check", E, out / "decision.json", "--reading", ref, "--gate"),
                status,
            )
            initial = out
        self.assertEqual((out / "verified.csv").exists(), good)
        doc = read(out / "decision.json")
        acquired = read_returns(base / "2.json", job, menu)
        check_qualification(job, read(E / "requirements.json"), doc, menu=menu, report=acquired)
        return doc["result"]

    def test_failed_delivery_cannot_be_widened_into_a_pass(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            pair(p, ("2.03", "2.03"), ("2.99", "2.99"))
            z = self.decision(p, False)
            self.assertEqual(z["status"], "inconsistent")
            self.assertEqual((z["spent"], z["spent_slots"]), (3, 6))
            self.assertEqual(z["conflict"], ["wide"])
            self.assertNotIn("verified_profile_ma", z)

    def test_tighter_readings_reverse_a_false_obstruction(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            pair(p, ("2.03", "2.1124"), ("3.06", "3.2248"))
            z = self.decision(p, True)
            self.assertEqual(z["verified_profile_ma"], ["3", "2"])
            self.assertEqual(F(z["peak_bound_mv"]), F("3.58"))
            self.assertEqual(z["status"], "verified")

    def test_actual_issued_opponent_crosses_every_raw_interval(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            x = generate(p)
            spec = read_job(p)
            a, m = read(p / "requirements.json"), read(p / "meters.json")
            for n in (1, 2):
                obs = read_returns(p / f"loss-{n}.json", spec, m)
                x = qualify(spec, a, menu=m, previous=x, report=obs)
            z = x["result"]
            self.assertEqual(z["status"], "counterexample")
            v = z["observation"]
            curve = [tuple(map(F, i)) for i in v["maximal_response"]]
            t, r = curve[-1]
            curve.append((t + 10, r + 10 * F(z["obstruction"]["continuation_ohm"])))
            for row, (current, voltage) in zip(obs["readings"], v["fit_ma_mv"], strict=True):
                lo, hi = map(F, row["acquired"]["interval_ma"])
                low, high = map(F, row["acquired"]["interval_mv"][0])
                self.assertTrue(lo <= F(current) <= hi)
                self.assertTrue(low <= F(voltage) <= high)
                self.assertEqual(value(curve, F(current)), F(voltage))
            edited = deepcopy(obs)
            edited["readings"][0]["acquired"]["interval_ma"] = ["1", "5"]
            with self.assertRaises(ValueError):
                check_qualification(spec, a, x, menu=m, report=edited)

    def test_unequal_pilot_widths_are_retained(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            generate(p)
            s = read_job(p)
            prior = s["history"][0]
            prior["acquired"]["interval_mv"][1] = ["0.48", "0.48"]
            # The first slot forces exactly 0.98 mA. The other has no
            # uncertainty in this constructed measurement.
            a = (q(prior["drop_mv"][0]) + q(prior["error_mv"])) / q("0.98")
            witness = {"fir_ohm": [str(a), str(q("0.48") / q("0.98"))]}
            unpack(parse(s), witness)
            witness["fir_ohm"][1] = "0.495"
            with self.assertRaises(ValueError):
                unpack(parse(s), witness)

    def test_width_is_checked_even_if_the_mean_is_contained(self):
        original = read(reset_ports.HERE / "imported.json")
        scope_replay.verify_import(original)
        k = next(iter(original["records"]))
        old = deepcopy(original)
        old["records"][k]["mean_interval_mv"] = [-10, 100]
        old["maximum_width_mv"] = 110
        with self.assertRaisesRegex(ValueError, "width"):
            scope_replay.verify_import(old)
        old = deepcopy(original)
        old["records"][k]["reduction"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "different reduction"):
            scope_replay.verify_import(old)
        del old["records"][k]
        with self.assertRaisesRegex(ValueError, "Missing"):
            scope_replay.verify_import(old)

    def test_complete_registry_before_any_simulation(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            fake = write(p / "plan-only.json", dict(plan=reset_ports.PLAN))
            with (
                patch.object(reset_ports, "version", side_effect=AssertionError("too early")),
                self.assertRaisesRegex(ValueError, "complete registered"),
            ):
                reset_ports.record("designs", p / "sim.json", fake)
            ordered = read(reset_ports.HERE / "orders.json")
            with (
                patch.object(reset_ports, "read", side_effect=[ordered, {}]),
                patch.object(reset_ports, "protocol"),
                patch.object(reset_ports, "jobs", return_value=[]),
                patch.object(reset_ports, "version", return_value="ngspice-47"),
                self.assertRaisesRegex(ValueError, "changed during"),
            ):
                reset_ports.record("designs", p / "replaced.json", fake)
            self.assertFalse((p / "replaced.json").exists())
