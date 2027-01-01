"""Acceptance, forgery and edge-case tests. Standard library only."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from copy import deepcopy
from fractions import Fraction as F
from pathlib import Path

from fork import revisit
from fork.io import encode, q, read, write
from fork.qualify_cli import schedule_csv
from tests.test_carryover import reply
from tests.test_revisit import inputs

from .__main__ import decimal, main
from .audit import assess, check, load_case, reconstruct, summary
from .contrast import decide
from .witness import bump, predict


def case(value=0, **grant):
    job = inputs(**grant)
    start = revisit(**job)
    report = reply(start, contrast_mv=value)
    receipt = revisit(**job, previous=start, returns=report)
    profile = schedule_csv(receipt["result"])
    return job, receipt, report, profile


def release(value=0, **grant):
    return reconstruct(*case(value, **grant))


def save_case(root):
    job, receipt, report, profile = case()
    for k, name in (
        ("spec", "spec"),
        ("ask", "requirements"),
        ("base", "cold"),
        ("report", "cold-reading"),
        ("fixture", "revisit"),
    ):
        write(root / f"{name}.json", job[k])
    step = root / "verified"
    write(step / "decision.json", receipt)
    write(step / "returns.json", report)
    write(step / "verified.csv", profile)
    return step


class Margin(unittest.TestCase):
    def test_tight_at_rational_equality(self):
        r = release()
        tol = F(380, 3)
        z = assess(r, tol)["result"]
        self.assertEqual(
            (z["tolerance_mohm"], z["status"], z["peak_upper_mv"]), ("380/3", "retained", "7/2")
        )
        y = assess(r, tol + F(1, 10**8))
        self.assertEqual(y["result"]["exposed_slots"], [2, 3])
        self.assertEqual(y["result"]["necessary_matches"], [2, 3])
        self.assertEqual(y["result"]["minimum_reset_runs"], 6)
        self.assertGreater(q(y["result"]["peak_upper_mv"]), F(7, 2))
        self.assertEqual(q(y["result"]["peak_upper_mv"]), max(map(q, y["models"]["adverse_mv"])))

    def test_unbounded_has_finite_witness_and_direct_measurement(self):
        report = assess(release(), "unlimited")
        z = report["result"]
        self.assertIsNone(z["peak_upper_mv"])
        self.assertIsNone(z["rows"][-1]["threshold_mohm"])
        self.assertEqual(z["minimum_extra_contrasts"], 2)
        self.assertEqual(z["exposed_slots"], [2, 3])
        self.assertEqual(z["rows"][-1]["exact_upper_ohm"], "1/25")
        self.assertGreater(max(predict(report["models"])[2]), F(7, 2))

    def test_continuous_residual_and_rest_equivalence(self):
        m = assess(release(), 200)["models"]
        site = m["residual"]
        center = tuple(map(q, site["center_ma"]))
        h, radius = q(site["height_ohm"]), q(site["radius_ma"])
        self.assertEqual(bump(site, (0, 0, *center)), h)
        self.assertEqual(bump(site, (1,) * 80), 0)
        self.assertEqual(bump(site, (*center[:-1], center[-1] + radius / 2)), h / 2)
        self.assertEqual(bump(site, (*center[:-1], center[-1] + radius)), 0)
        self.assertEqual(predict(m, [1, 1, 1, 1])[1], predict(m, [1, 1, 1, 1])[2])
        self.assertEqual(predict(m, [3, 3, 3, 3])[1][-1], predict(m, [3, 3, 3, 3])[2][-1])

    def test_full_contrast_error_changes_the_decision(self):
        # Same earlier numerical reading, two alternative error specifications.
        # Three 4 microvolt per-arm errors can add to 12 microvolts.
        one = release("229/1500", error_mv="0.004")
        all_three = release("229/1500", error_mv="0.012")
        self.assertEqual(assess(one, 30)["result"]["status"], "needs_evidence")
        correct = assess(all_three, 30)
        self.assertEqual(correct["result"]["status"], "insufficient_menu")
        self.assertEqual(correct["result"]["unavailable"], [2, 3])
        self.assertEqual(correct["result"]["rows"][0]["requirement"], "insufficient_precision")
        self.assertIn("whole difference", correct["scope"])
        self.assertEqual(F("0.09") + 2 * F("0.004"), F("0.098"))
        self.assertEqual(F("0.09") + 2 * 3 * F("0.004"), F("0.114"))

    def test_single_read_precision_wall(self):
        # Bound is 1/6 ohm. At exactly twice the normalized error, direct
        # repeats serve every exact-order reference. A worse reading blocks.
        r = release("7/150")
        z = summary(r, F(1))
        self.assertEqual(z["status"], "needs_evidence")
        self.assertEqual(z["rows"][0]["maximum_error_mv"], F(1, 25))
        bad = assess(release("0.06"), 100)["result"]
        self.assertEqual(bad["status"], "insufficient_menu")
        self.assertEqual(bad["unavailable"], [2, 3])
        self.assertTrue(
            all(row["requirement"] == "insufficient_precision" for row in bad["rows"][:2])
        )
        self.assertIsNone(bad["minimum_extra_contrasts"])

    def test_denied_and_unaffordable(self):
        missing = assess(release(slots=[3, 4]), 200)["result"]
        self.assertEqual(missing["unavailable"], [2])
        self.assertEqual(missing["necessary_matches"], [3])
        self.assertEqual(missing["status"], "insufficient_menu")
        tight = assess(release(budget=2), 200)["result"]
        self.assertEqual(
            (tight["status"], tight["unused_budget"], tight["minimum_extra_contrasts"]),
            ("over_budget", 1, 2),
        )
        with self.assertRaises(ValueError):
            decide(release(budget=2), 200, {2: 0, 3: 0})

    def test_real_numbers_must_be_valid(self):
        rec = release()
        for invalid in (-1, "1e999", "-0.004", "inf", "nan", True, [], None):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                assess(rec, invalid)
        self.assertEqual(decimal(F(1, 3)), "0.333333")
        self.assertEqual(decimal(F(1, 3), up=True), "0.333334")

    def test_receipt_replay_rejects_tamper_and_different_question(self):
        r = release()
        data = assess(r, 200)
        self.assertEqual(check(r, 200, data), "needs_evidence")
        for path in [
            ("result", "status"),
            ("result", "necessary_matches"),
            ("result", "peak_upper_mv"),
            ("models", "breach_slot"),
            ("models", "ordered_mv"),
            ("models", "residual"),
            ("models", "bank"),
            ("models", "adverse_mv"),
        ]:
            changed = deepcopy(data)
            changed[path[0]][path[1]] = "forged"
            with self.assertRaises(ValueError):
                check(r, 200, changed)
        with self.assertRaises(ValueError):
            check(r, 201, data)
        with self.assertRaises(ValueError):
            check(release("0.002"), 200, data)

    def test_unauthenticated_prior_never_yields_a_price(self):
        job, receipt, report, profile = case()
        for i in ("profile", "reading", "old", "claim", "entitlement"):
            j, d, r, blob = deepcopy((job, receipt, report, profile))
            if i == "profile":
                blob += b"\n"
            elif i == "reading":
                r["readings"][0]["contrast_mv"] = "0.001"
            elif i == "old":
                d["result"]["peak_bound_mv"] = "3"
            elif i == "claim":
                j["spec"]["claim"]["limit"] = "4"
            else:
                j["fixture"]["permitted"] = False
            with self.subTest(i=i), self.assertRaises(ValueError):
                reconstruct(j, d, r, blob)
        with self.assertRaises(ValueError):
            reconstruct(job, revisit(**job), None, profile)

    def test_distinct_histories_with_equal_exposures(self):
        job = inputs("independent")
        d = revisit(**job)
        rows = []
        old = None
        for _ in range(3):
            old = reply(d, contrast_mv=0)
            rows.extend(old["readings"])
            old["readings"] = list(rows)
            d = revisit(**job, previous=d, returns=old)
        self.assertEqual(d["result"]["status"], "verified")
        with self.assertRaisesRegex(ValueError, "ordered histories"):
            reconstruct(job, d, old, schedule_csv(d["result"]))
        # Retention 0 makes all above-band terminal currents equivalent here.
        # A direct constraint at one site still cannot protect a *different*
        # exact prefix when a residual is allowed.
        equal = release(retention=[0, 0])
        self.assertEqual(assess(equal, 200)["result"]["exposed_slots"], [2, 3])

    def test_followup_rejects_missing_and_inconsistent_data(self):
        r = release()
        self.assertEqual(decide(r, 200, {2: 0, 3: 0})["status"], "covered")
        self.assertEqual(decide(r, 200, {2: 0, 3: "0.20"})["status"], "still_exposed")
        self.assertEqual(decide(r, 200, {2: 0, 3: "0.45"})["status"], "inconsistent")
        self.assertEqual(decide(r, 200, {2: "-0.05", 3: 0})["status"], "inconsistent")
        for bad in ({2: 0}, {2: 0, 3: 0, 4: 0}, {2: True, 3: 0}, {"2": 0, 3: 0}, {2.0: 0, 3: 0}):
            with self.assertRaises(ValueError):
                decide(r, 200, bad)

    def test_present_bad_input_is_never_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            step = save_case(root)
            write(root / "prior-returns.json", b"null")
            with self.assertRaisesRegex(ValueError, "Expected an object"):
                load_case(root, step)

    def test_command_and_readback(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            step = save_case(root)
            checkfile = root / "assessment.json"
            args = [str(root), str(step), "--slack-mohm", "200", "--gate"]
            self.assertEqual(main([*args, "--out", str(checkfile)]), 1)
            self.assertEqual(main([*args, "--check", str(checkfile)]), 1)
            self.assertEqual(main([*args[:2], "--slack-mohm", "110", "--gate"]), 0)
            self.assertEqual(encode(assess(load_case(root, step), 200)), checkfile.read_bytes())
            bad = read(checkfile)
            bad["result"]["status"] = "retained"
            checkfile.write_bytes(encode(bad))
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                main([*args, "--check", str(checkfile)])
            self.assertEqual(exc.exception.code, 2)
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main([*args, "--out", str(checkfile)])
            self.assertEqual(read(checkfile), bad)


if __name__ == "__main__":
    unittest.main()
