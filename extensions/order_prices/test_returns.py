"""Three-arm transfer decisions, gate, price, policy and provenance checks."""

from __future__ import annotations

import unittest
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction as F

from extensions.order_margin.audit import reconstruct
from extensions.order_margin.test_order_margin import release
from fork import qualify, revisit
from fork.io import q, sha
from fork.qualify_cli import schedule_csv
from tests.test_carryover import reply
from tests.test_revisit import inputs

from .panel import assess
from .returns import template, update


class PanelReturns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = release()
        cls.jobs = {"a": r, "b": r}
        cls.kw = dict(
            basis="Two simulated labels",
            costs={"a": 1, "b": 2},
            slack_mohm="200",
            spread_mohm="30",
            budget=8,
        )

    def setUp(self):
        self.old = assess(self.jobs, **self.kw)
        self.assertEqual(self.old["minimum_cost"], 2)
        self.reply = template(self.old)
        for r in self.reply["readings"]:
            r.update(reference="Simulated difference", contrast_mv="0.08")

    def play(self, report=None):
        return update(self.jobs, self.old, self.reply if report is None else report, **self.kw)

    def test_maximum_report_and_reference(self):
        partial = dict(self.reply, readings=self.reply["readings"][:1])
        z = self.play(partial)
        self.assertEqual((z["status"], z["attempts"], z["spent"]), ("incomplete", 1, 1))
        self.assertTrue(z["ordered_reference_possible"])
        y = self.play()
        self.assertEqual((y["status"], y["spent"], y["remaining"]), ("covered", 2, 6))
        self.assertEqual(q(y["by_job"]["a"]["peak_upper_mv"]), F("3.36"))
        self.assertEqual(q(y["by_job"]["b"]["peak_upper_mv"]), F("3.45"))

    def test_residual_breaks_order_and_disallows_release(self):
        self.reply["readings"][1]["contrast_mv"] = "0.15"
        y = self.play()
        self.assertEqual(y["status"], "still_exposed")
        self.assertFalse(y["ordered_reference_possible"])
        self.assertEqual(q(y["by_job"]["b"]["peak_upper_mv"]), F("3.66"))
        self.assertEqual(y["by_job"]["b"]["uncovered_slots"], [3])
        self.reply["readings"][1]["contrast_mv"] = "0.29"
        z = self.play()
        self.assertEqual(z["status"], "inconsistent")
        self.assertNotIn("by_job", z)
        self.assertEqual(z["spent"], 2)
        self.assertEqual(z["conflict"]["reason"], "empty_interval")
        self.reply["readings"][1]["contrast_mv"] = "-0.06"
        self.assertEqual(self.play()["conflict"]["reason"], "negative_upper")

    def test_forced_before_the_final_measurement(self):
        first = self.reply["readings"][0]
        equal = F(1, 6) + F(1, 25)

        # At exact equality the original cap is still attainable.
        def first_report(value):
            return self.play(dict(self.reply, readings=[dict(first, contrast_mv=value)]))

        below = first_report(equal)
        self.assertEqual(below["status"], "incomplete")
        self.assertTrue(below["meeting_at_contacts"])
        high = first_report(equal + F(1, 1000000))
        self.assertEqual(high["status"], "contact_failure")
        self.assertEqual(high["attempts"], 1)
        self.assertFalse(high["meeting_at_contacts"])
        self.assertEqual(high["by_job"]["a"]["forced_at_contact_slots"], [2])
        conflict = high["forced_at_contacts"][0]
        self.assertGreater(q(conflict["min_mean_at_contact_mv"]), q(conflict["limit_mv"]))
        self.assertEqual(q(conflict["resistance_floor_ohm"]), F(1, 6) + F(1, 1000000))

    def test_cross_device_incompatibility(self):
        kw = dict(self.kw, spread_mohm=50)
        old = assess(self.jobs, **kw)
        doc = template(old)
        self.assertEqual(len(doc["readings"]), 4)
        for report in doc["readings"]:
            report.update(
                reference="Simulated", contrast_mv="0.18" if report["job"] == "a" else "0"
            )
        result = update(self.jobs, old, doc, **kw)
        self.assertEqual(result["status"], "inconsistent")
        self.assertEqual(result["conflict"]["job"], "a")
        self.assertEqual(result["spent"], 6)
        self.assertEqual(q(result["conflict"]["upper_ohm"]), F(".09"))

    def test_wrong_plan_broken_order_and_replay(self):
        first = self.reply["readings"][0]
        for change in [
            {"job": "b"},
            {"slot": True},
            {"reference": ""},
            {"contrast_mv": None},
            {"approval": {}},
            {"hidden": "missing"},
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.play(dict(self.reply, readings=[dict(first, **change)]))
        for mod in [
            dict(parent="stale"),
            dict(source="permissioned"),
            dict(format="older"),
            dict(readings=[]),
            dict(readings=self.reply["readings"][::-1]),
        ]:
            with self.assertRaises(ValueError):
                self.play(dict(self.reply, **mod))
        modified = deepcopy(self.old)
        modified["minimum_cost"] = 0
        with self.assertRaisesRegex(ValueError, "earlier"):
            update(self.jobs, modified, self.reply, **self.kw)

    def test_denied_or_aborted_is_never_free(self):
        abort = deepcopy(self.reply["readings"][0])
        del abort["contrast_mv"]
        abort["abort"] = "Simulation rejected measurement"
        result = self.play(dict(self.reply, readings=[abort]))
        self.assertEqual((result["spent"], result["status"]), (1, "aborted"))
        with self.assertRaises(ValueError):
            self.play(dict(self.reply, readings=[abort, self.reply["readings"][1]]))
        quote = assess(self.jobs, **dict(self.kw, budget=1))
        self.assertEqual(quote["status"], "over_budget")
        with self.assertRaises(ValueError):
            template(quote)
        with self.assertRaises(ValueError):
            update(self.jobs, quote, dict(self.reply, parent=sha(quote)), **dict(self.kw, budget=1))

    def test_replay_prior_acquisition_with_new_label_is_blocked(self):
        # Exercise the complete permissioned parser on synthetic unit-test
        # values held only in memory. No laboratory data or real grants.
        def stub(k):
            return dict(
                local_permission="Parser test only",
                quality_checked=True,
                calibration="Synthetic fixture",
                raw_sha256=sha(["parser-test", k]),
            )

        job = inputs()
        job["spec"]["source"] = "permissioned"
        job["spec"]["history"][0]["approval"] = stub(0)
        cold = qualify(job["spec"], job["ask"])
        job["report"].update(parent=cold["result"]["request"]["parent"], approval=stub(1))
        job["base"] = qualify(job["spec"], job["ask"], previous=cold, report=job["report"])
        first = revisit(**job)
        report = reply(first, contrast_mv="0")
        report["readings"][0]["approval"] = stub(2)
        receipt = revisit(**job, previous=first, returns=report)
        r = reconstruct(job, receipt, report, schedule_csv(receipt["result"]))
        self.assertEqual(r.prior_raw, {stub(i)["raw_sha256"] for i in range(3)})
        records = {"trial": r}
        kw = dict(self.kw, costs={"trial": 1})
        plan = assess(records, **kw)
        original = template(plan)
        row = original["readings"][0]
        row.update(reference="Synthetic", contrast_mv=0)
        for i in range(3):
            row["approval"] = stub(i)
            with self.subTest(old=i), self.assertRaisesRegex(ValueError, "distinct raw digest"):
                update(records, plan, dict(original, readings=[row]), **kw)
        row["approval"] = stub(3)
        verified = update(records, plan, dict(original, readings=[row]), **kw)
        self.assertEqual(verified["spent"], 1)
        self.assertEqual(verified["status"], "incomplete")

    def test_separate_real_attestations_required_for_each_attempt(self):
        # A type-level fixture tests the reader contract. No real acquisition.
        jobs = {
            k: replace(
                r, task=replace(r.task, origin="permissioned", identity=sha([r.task.identity, k]))
            )
            for k, r in self.jobs.items()
        }
        quote = assess(jobs, **self.kw)
        reply = dict(deepcopy(self.reply), parent=sha(quote), source="permissioned")
        with self.assertRaisesRegex(ValueError, "attestation"):
            update(jobs, quote, reply, **self.kw)
        for item in reply["readings"]:
            item["approval"] = dict(
                quality_checked=True,
                raw_sha256="1f" * 32,
                local_permission="Internal test fixture",
                calibration="Test standard",
            )
        with self.assertRaisesRegex(ValueError, "distinct raw"):
            update(jobs, quote, reply, **self.kw)
        reply["readings"][1]["approval"]["quality_checked"] = False
        with self.assertRaises(ValueError):
            update(jobs, quote, reply, **self.kw)

    def test_unbounded_residual_and_distinct_devices(self):
        kw = dict(self.kw, slack_mohm="unlimited", spread_mohm="unlimited")
        quote = assess(self.jobs, **kw)
        rows = template(quote)
        for r in rows["readings"]:
            r.update(reference="Synthetic", contrast_mv="0")
        partial = update(self.jobs, quote, dict(rows, readings=rows["readings"][:1]), **kw)
        self.assertEqual(partial["status"], "incomplete")
        self.assertIsNone(partial["by_job"]["b"]["peak_upper_mv"])
        self.assertEqual(update(self.jobs, quote, rows, **kw)["status"], "covered")


if __name__ == "__main__":
    unittest.main()
