"""Demand the actual run, even if all numerical summaries are plausible."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from bench import current_score
from fork.io import sha
from fork.trace_check import certify
from fork.trace_flow import advance, verify_update
from tests.test_review_range import full, one_slot


class RangeReceipt(TestCase):
    def test_num_range(self):
        spec = full()
        spec["fixture"].update(peak_ma=10**12, jump_ma=10**12)
        proof = one_slot(spec)["proof"]
        proof["tests"][0]["current_ma"] = [10**12]
        rule = proof["tests"][0]["rules"][0]
        for side in ("pass", "fail"):
            rule[side][0][1] = 10**12
        plan = certify(spec, proof)["result"]["plan"]
        self.assertEqual(plan["status"], "record_limit")
        self.assertEqual(plan["requests"], [])

    def test_precision_charged(self):
        s = full()
        doc = one_slot(s)
        reading = dict(
            format="fork.trace-observation/1",
            parent=sha(doc),
            reference="Synthetic precision limit",
            captures=[dict(delivered_ma=[1], drop_mv=["1.0000000000001"])],
        )
        child = advance(s, doc, reading)
        verify_update(s, doc, reading, child)
        self.assertEqual(child["spent_slots"], 1)
        self.assertEqual(child["spec"]["fixture"]["budget_slots"], 0)
        self.assertEqual(child["unobserved"][0]["test"], 1)

    def test_old_stages_cannot_satisfy_new_run(self):
        with TemporaryDirectory() as d:
            dest = Path(d) / "result.json"
            old = Path(d) / "result-stages"
            old.mkdir()
            (old / "session.json").write_text('{"program":"ngspice-99"}')
            (old / "check.json").write_text('{"time_series":"010101"}')
            with (
                patch.object(current_score, "version", return_value="ngspice-47") as version,
                patch.object(
                    current_score, "simulation_jobs", return_value=[("check", "A", [1], 0)]
                ),
                patch.object(current_score, "run", side_effect=OSError("simulator down")) as sim,
                self.assertRaisesRegex(OSError, "simulator down"),
            ):
                current_score.rerun(Path(d), dest)
            sim.assert_called_once()
            version.assert_called_once()
            self.assertFalse(dest.exists())
            with self.assertRaisesRegex(ValueError, "fresh waveform"):
                current_score.rerun(Path(d), dest)

    def test_reintegrate_requires_waveforms(self):
        with TemporaryDirectory() as d:
            root = Path(d) / "fake.json"
            row = {"time_series": "01" * 32, "points": 100, "mean_mv": [0]}
            with self.assertRaisesRegex(ValueError, "Missing local"):
                current_score.reintegrate(root, "test", row, 1)
            folder = current_score.wave_folder(root)
            folder.mkdir()
            (folder / "test.dat").write_text("plausible text")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                current_score.reintegrate(root, "test", row, 1)
