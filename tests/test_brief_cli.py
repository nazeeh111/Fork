"""Source checkout to command-line handoff, including a deliberately failed gate."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from fork.io import read
from tools.cases import ROOT
from tools.qualification_cases import E


class Handoff(TestCase):
    def call(self, exit_code, *args):
        z = subprocess.run(
            [sys.executable, "-B", "-S", "-m", "fork", *args],
            cwd=ROOT,
            capture_output=True,
            check=False,
            timeout=120,
            text=True,
        )
        self.assertEqual(z.returncode, exit_code, (z.stdout, z.stderr))
        return z.stdout

    def test_active_proposal_and_stale_data(self):
        with TemporaryDirectory() as folder:
            first = Path(folder) / "pilot"
            proof = first / "decision.json"
            self.call(1, "qualify", E, "--gate", "--out", first)
            self.assertTrue((first / "request.json").is_file())
            self.assertFalse((first / "verified.csv").exists())
            self.call(0, "qualify-check", E, proof)
            for branch, code in (("linear", 0), ("knee", 1)):
                dest = Path(folder) / branch
                report = E / (branch + ".json")
                self.call(
                    code,
                    "qualify",
                    E,
                    "--using",
                    proof,
                    "--reading",
                    report,
                    "--out",
                    dest,
                    "--gate",
                )
                self.assertEqual((dest / "verified.csv").exists(), code == 0)
                self.call(
                    code, "qualify-check", E, dest / "decision.json", "--reading", report, "--gate"
                )
                self.call(2, "qualify-check", E, dest / "decision.json")
            original = proof.read_bytes()
            self.call(
                2, "qualify", E, "--using", proof, "--reading", E / "linear.json", "--out", first
            )
            self.assertEqual(proof.read_bytes(), original)
            self.assertNotIn("verified_profile_ma", read(proof)["result"])

    def test_no_execution_when_only_confirming(self):
        message = self.call(0, "qualify", E, "--json")
        self.assertIn('"status":"request"', message)
        self.assertNotIn("argv", message)
        self.assertNotIn("shell", message)
