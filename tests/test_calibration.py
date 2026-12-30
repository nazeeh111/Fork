"""Adversarial checks for a single calibration and grid timing proofs."""

from __future__ import annotations

from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from unittest import TestCase

from fork import check_qualification, check_retime, qualify, retime_load, verify_trace
from fork.calendar_search import run as integer
from fork.calibration import check, observe, opponent
from fork.calibration_search import propose, run
from fork.io import read, sha
from fork.operations import dispatch
from fork.trace_files import read_job
from tools.qualification_cases import ASK, E, R


def simple(load, limit, *, step="0.1", error="0.2", decay=("1", "0.2"), delivery="0.01"):
    return dict(
        format="fork.trace/1",
        source="synthetic",
        id="grid",
        reference="Independent small grid",
        condition="Held, mean voltage",
        slot_ns=10,
        load_ma=list(load),
        claim=dict(metric="peak_mv", limit=limit, guard="0.01"),
        history=[
            dict(
                id="imp",
                reference="Constructed impulse",
                current_ma=[1] + [0] * (len(load) - 1),
                drop_mv=[*decay, *([0] * (len(load) - len(decay)))],
                error_mv=0,
            )
        ],
        fixture=dict(
            peak_ma=8,
            signed=True,
            error_mv=error,
            delivery_ma=delivery,
            quantum_ma=step,
            max_slots=1,
            reset_slots=1,
            budget_slots=2,
            reason="Tests only",
            permitted=True,
        ),
    )


def possibilities(load, d):
    # Independent brute-force model. Allocate each arriving unit separately.
    choices = [range(i, min(i + d + 1, len(load))) for i, v in enumerate(load) for _ in range(v)]
    return {
        tuple(z.count(k) for k in range(len(load)))
        for z in product(*choices)
        if max(map(z.count, set(z))) <= max(load)
    }


def oracle(job, ask):
    h = list(map(F, job["history"][0]["drop_mv"]))
    e = F(job["fixture"]["error_mv"])
    a = job["load_ma"]
    b = F(job["claim"]["limit"])
    candidates = []
    for x in possibilities(a, ask["max_delay_slots"]):
        need = F(0)
        for j, u in enumerate(x):
            y = sum(v * k for v, k in zip(h, x[j::-1], strict=False))
            if y > b or (y == b and u > 1 and e):
                break
            if u > 1:
                need = max(need, u)
                if e:
                    need = max(need, 1 + 2 * e * (u - 1) / (b - y))
        else:
            candidates.append(need)
    return min(candidates) if candidates else None


class Qualification(TestCase):
    def setUp(self):
        self.spec = read_job(E)
        self.initial = read(R / "decision.json")
        self.cert = self.initial["proof"]["trace"]
        self.plan = self.initial["proof"]["price"]

    def test_end_to_end(self):
        self.assertEqual(qualify(self.spec, ASK), self.initial)
        for branch, status in (("linear", "verified"), ("knee", "counterexample")):
            report = read(E / (branch + ".json"))
            result = qualify(self.spec, ASK, report=report, previous=self.initial)
            self.assertEqual(result, read(R / (branch + ".json")))
            verified = check_qualification(self.spec, ASK, result, report=report)
            self.assertEqual(verified["status"], status)
            if branch == "knee":
                self.assertTrue(verified["observation"]["linear_excluded"])
                self.assertEqual(verified["observation"]["recovery"]["minimum_delay_slots"], 4)
                self.assertNotIn("verified_profile_ma", verified)

    def test_exact_continuous_command(self):
        z = check(self.spec, self.cert, ASK, self.plan)
        self.assertEqual(F(z["effective_ma"]), 15)
        self.assertEqual(F(z["minimum_command_ma"]), F(151, 10))
        self.assertEqual(F(z["continuous_command_ma"]), F(1503, 100))
        d = opponent(self.spec, self.cert, ASK, self.plan, 15)
        self.assertEqual(F(d["maximum_overlap_mv"]), F(2, 5))
        with self.assertRaises(ValueError):
            opponent(self.spec, self.cert, ASK, self.plan, "15.03")

    def test_neighbors_match_separate_enumeration(self):
        cases = 0
        for a in ((3, 1, 0), (4, 0, 1), (2, 1, 2), (1, 3, 0), (1, 1, 1)):
            for b, e, d in product(("1.95", "2.8", "4.6"), ("0", "0.2"), (0, 1, 2)):
                spec = simple(a, b, error=e)
                ask = dict(
                    quantum_ma=1,
                    max_delay_slots=d,
                    finish_slot=len(a),
                    peak_ma=max(a),
                    linear_through_ma=1,
                )
                exact = oracle(spec, ask)
                doc = verify_trace(spec)
                price = run(spec, doc, ask)
                z = check(spec, doc, ask, price)
                self.assertEqual(
                    None if z["minimum_command_ma"] == "infinite" else F(z["effective_ma"]), exact
                )
                alternate = integer(spec, doc, ask)
                actual = check(spec, doc, ask, alternate)
                x = z["minimum_command_ma"]
                if x == "infinite" or F(x) > 8:
                    self.assertEqual(actual["status"], "insufficient_range")
                else:
                    self.assertEqual(F(actual["minimum_command_ma"]), F(x))
                cases += 1
        self.assertEqual(cases, 90)

    def test_grid_delay_and_peak(self):
        for load in ((3, 0, 1, 0), (2, 4, 0, 0), (1, 1, 3, 1)):
            for limit, slope in product(("1.2", "2.9", "3.7"), (0, 1, "unbounded")):
                s = simple(load, limit, delivery=0)
                s["fixture"]["peak_ma"] = 1
                doc = verify_trace(s)
                ask = dict(
                    quantum_ma=1,
                    max_delay_slots=3,
                    finish_slot=4,
                    peak_ma=max(load),
                    outside=dict(above_ma=1, slope_ohm=slope),
                )
                z = check_retime(s, doc, ask, retime_load(s, doc, ask))
                feasible = []
                for d in range(4):
                    for x in possibilities(load, d):
                        if max(x) > 1 and slope == "unbounded":
                            continue
                        k = 0 if slope == "unbounded" else slope
                        loss = max(
                            v + (F(x[j - 1], 5) if j else 0) + k * max(0, v - 1)
                            for j, v in enumerate(x)
                        )
                        if loss <= F(limit):
                            feasible.append((d, loss))
                if not feasible:
                    self.assertEqual(z["status"], "impossible")
                else:
                    self.assertEqual(
                        (z["minimum_delay_slots"], F(z["minimum_peak_mv"])), min(feasible)
                    )

    def test_report_and_budget(self):
        for change, expected in [
            ({"peak_ma": 15}, "insufficient_range"),
            ({"budget_slots": 2}, "over_budget"),
            ({"jump_ma": "2"}, "jump_limited"),
            ({"permitted": False}, "not_permitted"),
        ]:
            s = deepcopy(self.spec)
            s["fixture"].update(change)
            z = qualify(s, ASK)["result"]
            self.assertEqual(z["status"], expected)
            self.assertIsNone(z["request"])
        r = read(E / "linear.json")
        self.assertEqual(
            observe(self.spec, self.cert, ASK, self.plan, dict(r, drop_mv=0))["status"],
            "inconsistent",
        )
        for change in ({"parent": "0" * 64}, {"delivered_ma": "15.14"}, {"drop_mv": "NaN"}):
            with self.assertRaises(ValueError):
                observe(self.spec, self.cert, ASK, self.plan, dict(r, **change))
        aborted = dict(
            format=r["format"], reference="Fixture trial", parent=r["parent"], abort="External stop"
        )
        v = observe(self.spec, self.cert, ASK, self.plan, aborted)
        self.assertEqual((v["status"], v["remaining_slots"]), ("aborted", 0))

    def test_proof_is_bound_to_problem(self):
        for path, value in [
            (("proof", "predecessor", "upper", 4), 10),
            (("proof", "schedule_ma", 4), 14),
            (("proof", "contacts", 2), 0),
            (("result", "minimum_command_ma"), 0),
            (("proof", "effective_ma"), "14.99"),
            (("requirements", "finish_slot"), 9),
        ]:
            p = deepcopy(self.plan)
            z = p
            for key in path[:-1]:
                z = z[key]
            z[path[-1]] = value
            with self.assertRaises(ValueError, msg=str(path)):
                check(self.spec, self.cert, ASK, p)
        other = deepcopy(self.spec)
        other["fixture"]["error_mv"] = "0.21"
        with self.assertRaises(ValueError):
            check_qualification(other, ASK, self.initial)
        with self.assertRaises(ValueError):
            check_qualification(
                self.spec, ASK, read(R / "linear.json"), report=read(E / "knee.json")
            )

    def test_ringing_family(self):
        spec = simple([3, 2, 1, 0], "3.2", decay=("1", "-0.2", "0.1"))
        doc = verify_trace(spec)
        ask = dict(quantum_ma=1, max_delay_slots=2, finish_slot=4, peak_ma=3, linear_through_ma=1)
        self.assertEqual(run(spec, doc, ask)["result"]["status"], "unresolved")
        price = propose(spec, doc, ask)
        z = check(spec, doc, ask, price)
        self.assertEqual(z["status"], "request")
        changed = deepcopy(price)
        changed["proof"]["predecessor"]["narrow"] = []
        changed["proof"]["predecessor"]["empty"] = [[0, 1]]
        with self.assertRaises(ValueError):
            check(spec, doc, ask, changed)
        r = dict(
            format="fork.calibration-reading/1",
            reference="Artificial step",
            parent=sha(price),
            delivered_ma=z["minimum_command_ma"],
            drop_mv=100,
        )
        self.assertEqual(observe(spec, doc, ask, price, r)["status"], "counterexample")

    def test_agent_roundtrip(self):
        args = dict(spec=self.spec, ask=ASK)
        doc = dispatch(dict(op="qualify", args=args))
        checked = dispatch(dict(op="qualify-check", args=dict(args, document=doc)))
        self.assertEqual(checked["status"], "request")
        with self.assertRaises(ValueError):
            dispatch(dict(op="qualify", args=dict(args, unsafe_extra=True)))
