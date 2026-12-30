"""Replaying original manifests must never depend on a reported reduction."""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fork import check_qualification, qualify
from fork.cli import main
from fork.io import read, write
from fork.scope import check_agent_inputs, read_returns
from fork.trace_files import read_job
from tests.test_portfolio import E
from tests.test_scope_boundaries import pair
from tools.scope_demo import generate


def invoke(*args):
    with (
        patch("sys.argv", ["fork", *map(str, args)]),
        redirect_stdout(StringIO()),
        redirect_stderr(StringIO()),
    ):
        return main()


class FileBoundary(TestCase):
    def test_unconfirmed_boxes_stay_out_of_gate(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            pair(p, ("2.03", "2.02"), ("2.99", "2.99"))
            s, m = read_job(E), read(E / "meters.json")
            direct = read_returns(p / "2.json", s, m)
            direct["readings"][1]["acquired"]["interval_ma"] = ["2.98", "3"]
            fake = write(p / "unsupported.json", direct)
            args = ("--menu", E / "meters.json")
            self.assertEqual(invoke("qualify", E, *args, "--out", p / "first"), 0)
            self.assertEqual(
                invoke(
                    "qualify",
                    E,
                    *args,
                    "--reading",
                    p / "1.json",
                    "--using",
                    p / "first/decision.json",
                    "--out",
                    p / "next",
                ),
                0,
            )
            before = p / "next/decision.json"
            self.assertEqual(
                invoke(
                    "qualify",
                    E,
                    *args,
                    "--using",
                    before,
                    "--reading",
                    p / "2.json",
                    "--gate",
                    "--out",
                    p / "stop",
                ),
                1,
            )
            for verb, sub in (
                ("qualify", ("--using", before)),
                ("qualify-check", (p / "stop/decision.json",)),
            ):
                self.assertEqual(invoke(verb, E, *args, *sub, "--reading", fake, "--gate"), 2)
            with self.assertRaisesRegex(ValueError, "original waveform"):
                check_agent_inputs(dict(op="qualify", args=dict(report=direct)))
            stripped = {k: v for k, v in direct["readings"][0].items() if k != "acquired"}
            with self.assertRaisesRegex(ValueError, "original waveform"):
                read_returns(write(p / "stripped.json", dict(direct, readings=[stripped])), s, m)

    def test_mixed_return_keeps_descriptors(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            pair(p, ("2.03", "2.03"), ("3.06", "3.06"))
            args = ("--menu", E / "meters.json")
            invoke("qualify", E, *args, "--out", p / "start")
            self.assertEqual(
                invoke(
                    "qualify",
                    E,
                    *args,
                    "--using",
                    p / "start/decision.json",
                    "--reading",
                    p / "1.json",
                    "--out",
                    p / "next",
                ),
                0,
            )
            handoff = read(p / "next/return-template.json")
            self.assertEqual(handoff["format"], "fork.scope-returns/1")
            self.assertEqual(handoff["readings"][0], read(p / "1.json")["readings"][0])
            handoff["readings"][1] = read(E / "linear-2.json")["readings"][1]
            new = write(p / "mixed.json", handoff)
            self.assertEqual(
                invoke(
                    "qualify",
                    E,
                    *args,
                    "--using",
                    p / "next/decision.json",
                    "--reading",
                    new,
                    "--out",
                    p / "verified",
                    "--gate",
                ),
                0,
            )
            self.assertEqual(
                invoke(
                    "qualify-check",
                    E,
                    p / "verified/decision.json",
                    *args,
                    "--reading",
                    new,
                    "--gate",
                ),
                0,
            )
            raw = p / "precision.csv"
            raw.write_bytes(b"\xef\xbb\xbf" + raw.read_bytes())
            self.assertEqual(
                invoke(
                    "qualify-check",
                    E,
                    p / "verified/decision.json",
                    *args,
                    "--reading",
                    new,
                    "--gate",
                ),
                2,
            )

    def test_current_knee_uses_the_original_interval(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            generate(p)
            meta = read(p / "pilot.json")
            meta.update(
                time_error_ns=0,
                voltage_error_mv="0.01",
                current_error_ma=0,
                slew_mv_per_ns=0,
                max_gap_ns=50,
            )
            del meta["columns"]
            a, m = read(p / "requirements.json"), read(p / "meters.json")
            write(p / "fixed.json", meta)
            for i, amp in enumerate(["1", "0.9999999999994", "0.9999999999996", "1.0000000000004"]):
                write(
                    p / f"current-{i}.csv",
                    (
                        f"time_ns,current_ma,drop_mv\n25,{amp},0.97\n"
                        f"75,{amp},0.97\n125,0,0.48\n175,0,0.48\n"
                    ).encode(),
                )
                row = dict(id="test", scope=f"current-{i}.csv", meter="fixed.json")
                s = read_job(
                    write(p / f"brief-{i}.json", dict(read(E / "spec.json"), history=[row]))
                )
                if i < 3:
                    z = check_qualification(s, a, qualify(s, a, menu=m), menu=m)
                    self.assertEqual(z["status"], "request")
                else:
                    with self.assertRaisesRegex(ValueError, "influenced"):
                        qualify(s, a, menu=m)
            with self.assertRaisesRegex(ValueError, "original waveform"):
                read_job(write(p / "unverified.json", s))
