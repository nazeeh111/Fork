"""Bind a concrete, disclosed workload to its complete paid export."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from fork.io import q, read
from tests.test_manifest_gate import invoke
from tools.history_case import inspect


class ArchivedCase(TestCase):
    def test_replay_and_profile(self):
        with TemporaryDirectory() as folder:
            root = Path(folder) / "checked"
            summary = inspect(out=root, verbose=False)
            self.assertEqual(summary, dict(terminal="verified", measurements=6, has_pair=True))

            def replay(index, *options):
                dest = root / f"step-{index:02}"
                return invoke(
                    "revisit-check",
                    root,
                    dest / "decision.json",
                    "--menu",
                    root / "menu.json",
                    "--prior",
                    root / "prior.json",
                    "--prior-returns",
                    root / "prior-returns.json",
                    "--returns",
                    dest / "returns.json",
                    *options,
                )

            self.assertEqual(replay(4, "--check-models", root / "step-04/pair", "--gate"), 1)
            self.assertEqual(replay(6, "--profile", root / "step-06/verified.csv", "--gate"), 0)
            self.assertTrue(read(root / "step-04/pair/models.json")["disagree_on_claim"])
            self.assertLessEqual(
                q(read(root / "step-06/decision.json")["result"]["peak_bound_mv"]), q("16.756322")
            )
            with self.assertRaises(ValueError):
                inspect(out=root, verbose=False)

    def test_no_workload_invention(self):
        with self.assertRaises(ValueError):
            inspect("absent", verbose=False)
        with self.assertRaises(ValueError):
            inspect("A-1-1", verbose=False)
