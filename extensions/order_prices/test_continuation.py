"""Synthetic cumulative reports and independently held assessment digests."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from extensions.order_margin.test_order_margin import release, save_case
from fork.io import read, sha, write

from . import panel, returns
from .capacity import capacity


class Continuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.job = release()
        cls.jobs = {"a": cls.job, "b": cls.job}
        cls.query = dict(
            basis="Synthetic test", costs={"a": 1, "b": 2}, budget=8, slack_mohm=200, spread_mohm=50
        )
        cls.plan = panel.assess(cls.jobs, **cls.query)

    def setUp(self):
        self.sheet = returns.template(self.plan)
        self.rows = self.sheet["readings"]
        for row in self.rows:
            row.update(reference="Simulated", contrast_mv="0")

    def assess(self, count, pin=None):
        return returns.update(
            self.jobs,
            self.plan,
            dict(self.sheet, readings=self.rows[:count]),
            previous_sha256=pin,
            **self.query,
        )

    def test_one_append_binds_all_earlier_rows(self):
        first = self.assess(1, sha(self.plan))
        second = self.assess(2, sha(first))
        self.assertEqual((second["status"], second["spent"]), ("incomplete", 3))
        self.assertEqual(self.assess(3, sha(second)), self.assess(3))
        for count, pin in [(1, "bad"), (2, sha(self.plan)), (2, sha(second)), (3, sha(first))]:
            with self.subTest(count=count, pin=pin), self.assertRaisesRegex(ValueError, "pinned"):
                self.assess(count, pin)
        self.rows[0]["reference"] = "Replaced"
        with self.assertRaisesRegex(ValueError, "pinned"):
            self.assess(3, sha(second))

    def test_stops_inside_imported_prefix_and_at_previous_attempt(self):
        for value, status in [("0.21", "contact_failure"), ("-1", "inconsistent")]:
            self.rows[0]["contrast_mv"] = value
            first = self.assess(1, sha(self.plan))
            self.assertEqual(first["status"], status)
            for length in (1, 2):
                imported = self.assess(length)
                with self.assertRaisesRegex(ValueError, f"Attempt 1 .*{status}"):
                    self.assess(length + 1, sha(imported))
        self.rows[0]["contrast_mv"] = "0"
        covered = self.assess(3, sha(self.assess(2)))
        self.assertEqual(covered["status"], "covered")
        with self.assertRaisesRegex(ValueError, "covered"):
            self.assess(4, sha(covered))
        self.rows[0].pop("contrast_mv")
        self.rows[0]["abort"] = "Simulated stop"
        aborted = self.assess(1, sha(self.plan))
        self.assertEqual((aborted["status"], aborted["spent"]), ("aborted", 1))
        with self.assertRaisesRegex(ValueError, "aborted"):
            self.assess(2, sha(aborted))

    def test_exact_quotes_survive_meter_denominators(self):
        single = release(value="1/1000003", error_mv="1/1000033")
        donor = release(value="0.000000000001", error_mv="0.001", read_ma="1.25")
        other = release(value="0.01", error_mv="0.01")
        for jobs, costs, spread in [
            ({"a": single}, {"a": 1}, 30),
            ({"a": donor, "b": other}, {"a": 10, "b": 1}, 0),
        ]:
            query = dict(self.query, budget=2, costs=costs, spread_mohm=spread)
            plan = panel.assess(jobs, **query)
            sheet = returns.template(plan)
            for row, action in zip(sheet["readings"], plan["proposed"], strict=True):
                row.update(reference="Trial", contrast_mv=action["highest_ordered_report_mv"])
            self.assertEqual(returns.update(jobs, plan, sheet, **query)["status"], "covered")
        self.rows[0]["contrast_mv"] = str(10**12 + 1)
        with self.assertRaisesRegex(ValueError, "outside supported range"):
            self.assess(1)

    def test_duplicate_permissioned_job_cannot_multiply_quota(self):
        jobs = {
            k: replace(r, task=replace(r.task, origin="permissioned")) for k, r in self.jobs.items()
        }
        query = self.query.copy()
        with self.assertRaisesRegex(ValueError, "quota"):
            panel.assess(jobs, **query)
        del query["spread_mohm"]
        with self.assertRaisesRegex(ValueError, "quota"):
            capacity(jobs, **query)

    def test_cli_checks_before_writing_and_preserves_synthetic_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            step = save_case(root)
            args = [
                "panel",
                "--job",
                "a",
                root,
                step,
                1,
                "--basis",
                "Synthetic",
                "--budget",
                2,
                "--slack-mohm",
                200,
                "--spread-mohm",
                30,
            ]

            def run(*options):
                with (
                    patch.object(sys, "argv", list(map(str, [*args, *options]))),
                    redirect_stdout(io.TextIOWrapper(io.BytesIO())),
                    redirect_stderr(io.StringIO()),
                ):
                    try:
                        return panel.main()
                    except SystemExit as exc:
                        return exc.code

            plan, one, both, prev, models = (
                root / name for name in ("plan", "one", "both", "prev", "models")
            )
            pin = "--previous-sha256"
            self.assertEqual(run(pin, sha("unused")), 2)
            self.assertEqual(run("--out", plan), 0)
            quote = read(plan)
            sheet = returns.template(quote)
            rows = sheet["readings"]
            for row in rows:
                row.update(reference="Synthetic", contrast_mv="0")
            write(one, dict(sheet, readings=rows[:1]))
            write(both, sheet)
            replay = ("--using", plan, "--returns")
            self.assertEqual(run(*replay, both, pin, sha(quote), "--out", prev), 2)
            self.assertFalse(prev.exists())
            start = (*replay, one, pin, sha(quote))
            self.assertEqual(run(*start, "--out", prev, "--models", models, "--gate"), 1)
            self.assertEqual(run(*start, "--check", prev, "--check-models", models), 0)
            self.assertEqual(run(*replay, both, pin, sha(read(prev)), "--gate"), 0)
            self.assertEqual(run(*replay, both, "--gate"), 0)

            stub = replace(self.job, task=replace(self.job.task, origin="permissioned"))
            with patch.object(panel, "load_case", return_value=stub):
                stub_plan = root / "stub"
                self.assertEqual(run("--out", stub_plan), 0)
                quote = read(stub_plan)
                sheet = returns.template(quote)
                rows = sheet["readings"]
                for i, row in enumerate(rows):
                    row.update(reference="Synthetic", contrast_mv=0)
                    row["approval"] = dict(
                        local_permission="Test only",
                        calibration="Synthetic",
                        quality_checked=True,
                        raw_sha256=sha(["test", i]),
                    )
                replay = ("--using", stub_plan, "--returns")
                first = write(root / "first", dict(sheet, readings=rows[:1]))
                record = root / "assessment"
                self.assertEqual(run(*replay, first), 2)
                self.assertEqual(run(*replay, first, "--gate"), 2)
                self.assertEqual(run(*replay, first, pin, sha(quote), "--out", record), 0)
                check = (pin, sha(read(record)), "--gate")
                self.assertEqual(run(*replay, write(root / "all", sheet), *check), 0)
                rows[0]["approval"]["calibration"] = "Changed"
                self.assertEqual(run(*replay, write(root / "edited", sheet), *check), 2)
