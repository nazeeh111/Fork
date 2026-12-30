"""Core workflows and honest fallback with site packages disabled."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from fork.io import read, write
from tools.cases import ROOT


class Portable(TestCase):
    def cli(self, *args, code=0):
        p = subprocess.run(
            [sys.executable, "-B", "-S", "-m", "fork", *map(str, args)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(p.returncode, code, p.stderr)
        return p.stdout

    def test_honest_abstention(self):
        with TemporaryDirectory() as d:
            brief = Path(d) / "job"
            base = ROOT / "examples/dual-range"
            s = read(base / "spec.json")
            s.update(history=[], mass_cap_ohm=1)
            write(brief / "spec.json", s)
            write(brief / "requirements.json", read(base / "requirements.json"))
            out = Path(d) / "record"
            text = self.cli("qualify", brief, "--out", out, "--gate", code=1)
            self.assertIn("UNRESOLVED", text)
            self.assertIn("SciPy", text)
            self.cli("qualify-check", brief, out / "decision.json", "--gate", code=1)
            self.assertFalse((out / "verified.csv").exists())

    def test_check_the_export(self):
        with TemporaryDirectory() as d:
            root = ROOT / "examples/accelerator"
            result = Path(d) / "ok"
            signed = result / "decision.json"
            self.cli("qualify", root, "--reading", root / "linear.json", "--out", result, "--gate")
            args = (
                "qualify-check",
                root,
                signed,
                "--reading",
                root / "linear.json",
                "--profile",
                result / "verified.csv",
                "--gate",
            )
            self.cli(*args)
            (result / "verified.csv").write_text("slot,current_ma\n1,54\n")
            self.cli(*args, code=2)
            self.cli("qualify", root, "--out", result, code=2)
            self.assertEqual((result / "verified.csv").read_text(), "slot,current_ma\n1,54\n")

    def test_price_line(self):
        folder = ROOT / "examples/dual-range"
        quote = self.cli("qualify", folder, "--menu", folder / "meters.json")
        self.assertIn("1 credit, 3 slots including reset", quote)
        self.assertIn("3 credits", quote)

    def test_file_errors_are_short(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            write(p / "spec.json", [])
            self.cli("qualify", p, code=2)
