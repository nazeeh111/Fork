"""Opponents compiled for new observations, without the archive study."""

from __future__ import annotations

import unittest
from fractions import Fraction as F
from itertools import product

from extensions.order_margin.audit import reconstruct
from extensions.order_margin.test_order_margin import release
from fork import qualify, revisit
from fork.io import encode, loads, q
from fork.qualify_cli import schedule_csv
from tests.test_carryover import reply
from tests.test_revisit import inputs

from .opponent import export, predict, reader
from .panel import assess
from .returns import template, update


class Opponent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = release()
        cls.second = release("0.01")

    def compare(self, s="30", d="200", values=()):
        jobs = {"A": self.first, "B": self.second}
        kw = dict(
            basis="Two simulated assemblies",
            costs={"A": 1, "B": 2},
            slack_mohm=d,
            spread_mohm=s,
            budget=20,
        )
        old = assess(jobs, **kw)
        report = None
        if values:
            report = template(old)
            report["readings"] = report["readings"][: len(values)]
            for row, y in zip(report["readings"], values, strict=True):
                row.update(reference="Simulation only", contrast_mv=y)
        result = update(jobs, old, report, **kw) if report else None
        model = loads(encode(export(jobs, old, report, **kw)))
        return jobs, old, result, model

    def test_replays_opposite_certificates(self):
        jobs, _, _, worlds = self.compare()
        for name, r in jobs.items():
            self.assertLessEqual(max(predict(worlds, name, "meeting")), r.task.level)
            self.assertGreater(max(predict(worlds, name, "adverse")), r.task.level)
            self.assertEqual(
                predict(worlds, name, "meeting", [1, 1, 1, 1]),
                predict(worlds, name, "adverse", [1, 1, 1, 1]),
            )

    def test_changed_profiles_obey_nonnegative_resistance_and_spread(self):
        for s in ("0", "30", "100"):
            _, _, _, model = self.compare(s=s)
            for arm in ("meeting", "adverse"):
                query = reader(model[arm])
                for p in product((F(0), F("0.9"), F("2.7"), F(3)), repeat=3):
                    row = query(p)
                    self.assertLessEqual(abs(row["A"] - row["B"]), F(s) / 1000)
                    self.assertGreaterEqual(min(row.values()), 0)
                    if max(p) <= 1:
                        self.assertEqual(max(row.values()), 0)
                    self.assertEqual(row, query((F(0), *p)))

    def test_no_passing_contact_when_a_report_forces_a_breach(self):
        _, _, result, model = self.compare(values=["0.08", "0.22"])
        self.assertEqual(result["status"], "contact_failure")
        self.assertFalse(result["meeting_at_contacts"])
        self.assertIsNone(model["meeting"])
        self.assertEqual(model["meeting_conflict"]["reason"], "empty_interval")
        with self.assertRaises(ValueError):
            predict(model, "A", "meeting")
        self.assertEqual(
            max(predict(model, "A", "adverse")), q(result["by_job"]["A"]["peak_upper_mv"])
        )

    def test_finite_breach_with_no_spread_or_residual_bound(self):
        _, _, result, model = self.compare(s="unlimited", d="unlimited", values=["0.08"])
        self.assertIsNone(result["by_job"]["B"]["peak_upper_mv"])
        self.assertGreater(max(predict(model, "B", "adverse")), F(7, 2))
        self.assertLessEqual(max(predict(model, "B", "meeting")), F(7, 2))

    def test_closed_decisions_have_no_adverse_export(self):
        for values in (["0", "0"], ["0.5"], ["-0.1"]):
            with (
                self.subTest(values=values),
                self.assertRaisesRegex(ValueError, "comparison needs"),
            ):
                self.compare(values=values)

    def test_diagnostic_export_without_an_ordered_reference(self):
        job = inputs()
        job["spec"]["load_ma"] = [3, 3]
        job["spec"]["history"][0].update(current_ma=[1, 0], drop_mv=[1, 0])
        job["ask"]["finish_slot"] = 2
        cold = qualify(job["spec"], job["ask"])
        job["report"]["parent"] = cold["result"]["request"]["parent"]
        job["base"] = qualify(job["spec"], job["ask"], previous=cold, report=job["report"])
        start = revisit(**job)
        message = reply(start, contrast_mv="0.12")
        receipt = revisit(**job, previous=start, returns=message)
        rec = reconstruct(job, receipt, message, schedule_csv(receipt["result"]))
        jobs = {"short": rec, "long": self.first}
        kw = dict(
            costs=dict.fromkeys(jobs, 1),
            basis="Two synthetic profiles",
            slack_mohm=200,
            spread_mohm=0,
            budget=7,
        )
        plan = assess(jobs, **kw)
        self.assertEqual(plan["status"], "no_shared_reference")
        self.assertNotIn("minimum_cost", plan)
        pair = export(jobs, plan, **kw)
        self.assertLessEqual(max(predict(pair, "long", "meeting")), F(7, 2))
        self.assertGreater(max(predict(pair, "long", "adverse")), F(7, 2))
        for arm in ("meeting", "adverse"):
            self.assertEqual(predict(pair, "short", arm), predict(pair, "long", arm)[:2])

    def test_receipt_identity(self):
        jobs, old, _, _ = self.compare()
        with self.assertRaisesRegex(ValueError, "Different inputs"):
            export(
                jobs,
                old,
                basis="A different premise",
                costs={"A": 1, "B": 2},
                slack_mohm=200,
                spread_mohm=30,
                budget=20,
            )


if __name__ == "__main__":
    unittest.main()
