"""Counterexamples from the range review and additional independent logic tests."""

from __future__ import annotations

from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from bench.current_score import simulation_check
from bench.current_study import DEST
from bench.receipt_pins import pinned
from fork.calendar import System, verify_empty
from fork.io import q, read, sha
from fork.trace_check import certify, check
from fork.trace_flow import advance, verify_update
from tools.cases import ROOT


def full(count=1, length=1):
    return dict(
        format="fork.trace/1",
        id="limit",
        condition="At rest",
        source="synthetic",
        reference="Boundary",
        load_ma=[1],
        slot_ns=1,
        claim=dict(metric="peak_mv", limit=1, guard="0.25"),
        history=[
            dict(
                id=f"test{i}",
                reference="Prior range",
                current_ma=[1] + [0] * (length - 1),
                drop_mv=[1] + [0] * (length - 1),
                error_mv=1,
            )
            for i in range(count)
        ],
        fixture=dict(
            signed=False,
            delivery_ma=0,
            error_mv="0.1",
            budget_slots=1,
            peak_ma=1,
            reset_slots=0,
            max_slots=1,
            permitted=True,
            reason="Replay only",
        ),
    )


def one_slot(s):
    light = dict(fir_ohm=[0])
    heavy = dict(fir_ohm=[2])
    offset = 2 * sum(len(row["current_ma"]) for row in s["history"])
    rule = {"index": 0, "score": [[0, 1]], "pass": [[offset, 1]], "fail": [[offset, 1]]}
    return certify(
        s,
        dict(
            light=light,
            heavy=heavy,
            mix=[[0, 1]],
            lower=[],
            upper=[[[0, 1]]],
            obstruction=dict(through=0, passing=light, failing=heavy),
            tests=[dict(current_ma=[1], rules=[rule])],
        ),
    )


class ReviewConditions(TestCase):
    def test_budget_reserves_space(self):
        for count, k in ((16, 1), (2, 128)):
            spec = full(count, k)
            doc = one_slot(spec)
            r = check(spec, doc)
            self.assertEqual(r["plan"]["status"], "record_limit")
            self.assertEqual(r["plan"]["requests"], [])
        s = full(15)
        initial = one_slot(s)
        self.assertEqual(initial["result"]["plan"]["status"], "request")
        for bad in (
            dict(abort="Power source tripped"),
            dict(delivered_ma=[1], drop_mv=[None]),
            dict(delivered_ma=[1], drop_mv=["0.2"]),
        ):
            report = dict(
                format="fork.trace-observation/1",
                parent=sha(initial),
                reference="Synthetic attempt",
                captures=[bad],
            )
            event = advance(s, initial, report)
            verify_update(s, initial, report, event)
            self.assertEqual(event["spent_slots"], 1)
            self.assertEqual(event["spec"]["fixture"]["budget_slots"], 0)
            self.assertEqual(len(event["spec"]["history"]), 15 if "unobserved" in event else 16)
            if "abort" in bad or bad.get("drop_mv") == [None]:
                self.assertEqual(len(event["unobserved"]), 1)
                self.assertEqual(event["spec"]["history"], s["history"])
            else:
                self.assertNotIn("unobserved", event)

    def test_joint_contradiction(self):
        # x<=y and x>=y+1. Neither row individually excludes the entire box.
        m = System((0, 0), (2, 2), (((1, -1), 0), ((-1, 1), -1)))
        verify_empty(m, dict(narrow=[], empty=[[0, 1], [1, 1]]))
        for k in (0, 1):
            with self.assertRaises(ValueError):
                verify_empty(m, dict(narrow=[], empty=[[k, 1]]))

    def test_two_disjoint_children(self):
        # x=y, x+y=1 admits the fractional point (1/2,1/2). It needs
        # discrete reasoning. A weighted sum alone cannot give a contradiction.
        m = System((0, 0), (1, 1), (((1, 1), 1), ((-1, -1), -1), ((1, -1), 0), ((-1, 1), 0)))
        d = dict(
            narrow=[],
            split=[0, 0],
            left=dict(narrow=[[1, 1]], empty=[[3, 1]]),
            right=dict(narrow=[[0, 1]], empty=[[2, 1]]),
        )
        self.assertEqual(verify_empty(m, d), dict(nodes=3, contractions=2))
        for altered in (dict(d, split=[0, 1]), dict(d, left=d["right"]), dict(d, right=d["left"])):
            with self.assertRaises(ValueError):
                verify_empty(m, altered)

    def test_simulation_receipt_is_not_a_shape_check(self):
        p = DEST / "simulations.json"
        raw = read(p)
        edited = deepcopy(raw)
        edited["program"] = "replacement"
        for trial in edited["trials"].values():
            trial["time_series"] = "0" * 64
        with patch("bench.current_score.read", return_value=edited), self.assertRaises(ValueError):
            simulation_check(DEST, p)
        x = deepcopy(raw)
        v = next(iter(x["trials"].values()))["mean_mv"]
        v[0] = str(q(v[0]) + q("0.0002"))
        with patch("bench.current_score.read", return_value=x), self.assertRaises(ValueError):
            simulation_check(DEST, p)

    def test_solver_identity(self):
        for path, key in (("current/oracle", "solver"), ("ringing/oracle", "signed_solver")):
            receipt = read(ROOT / ("results/" + path + ".json"))
            pinned(key, receipt)
            receipt["cases"]["extra"] = dict(solves=0)
            with self.assertRaises(ValueError):
                pinned(key, receipt)
