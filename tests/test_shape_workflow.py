"""Receipt misuse, permissions, CLI status and complete local agent transactions."""

from __future__ import annotations

import json
import subprocess
import sys
from copy import deepcopy
from shutil import which
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from fork.instrument_check import check
from fork.instruments import interpret, plan
from fork.io import encode, read, sha
from fork.observation import advance, advise, verify_update
from fork.operations import dispatch
from fork.shape import solve
from tools.cases import ROOT
from tools.shape_cases import START, synthetic


class Workflow(TestCase):
    def setUp(self):
        self.x = synthetic()
        self.s = self.x["spec"]
        self.z = self.x["certificate"]
        self.d = self.x["sample"]

    def test_full_roundtrip(self):
        x = self.x
        for key, value in x.items():
            self.assertEqual(value, read(START / (key + ".json")))
        with patch("fork.observation.solve", side_effect=AssertionError):
            verified = verify_update(self.s, self.z, self.d, x["update"])
        self.assertEqual(verified["status"], "verified")
        self.assertEqual(verified["sufficient_history"]["cost"], 7)
        self.assertEqual(x["update"]["spec"]["budget"], 25)
        self.assertEqual([d["at"] for d in x["update"]["spec"]["actions"]], [9])
        for a, b in (("spent", 0), ("parent", "f"), ("observation", "f")):
            with self.assertRaises(ValueError):
                verify_update(self.s, self.z, self.d, dict(x["update"], **{a: b}))
        other = deepcopy(x["update"])
        other["spec"]["history"][1]["value"] = 0
        with self.assertRaises(ValueError):
            verify_update(self.s, self.z, self.d, other)

    def test_permission_and_tampering(self):
        for e in [
            dict(self.d, parent="deadbeef"),
            dict(self.d, at=6),
            dict(self.d, at=10),
            dict(self.d, approval={}),
            dict(self.d, value=True),
        ]:
            with self.assertRaises(ValueError):
                advance(self.s, self.z, e)
        a = dict(
            local_permission="fixture scope",
            calibration="fixture code",
            raw_sha256="ab" * 32,
            quality_checked=True,
        )
        w = dict(self.s, source="permissioned", approval=a)
        z = solve(w)
        d = dict(self.d, parent=sha(z))
        with self.assertRaises(ValueError):
            advance(w, z, d)
        self.assertEqual(advance(w, z, dict(d, approval=a))["spent"], 7)
        table = self.x["menu"]
        bill = plan(w, table)
        result = dict(self.x["reports"], certificate=sha(bill))
        with self.assertRaises(ValueError):
            interpret(w, table, bill, result)
        self.assertEqual(
            interpret(w, table, bill, dict(result, approval=a))["status"], "clear_failure_excluded"
        )
        with self.assertRaises(ValueError):
            check(w, dict(table, faults=0), bill)
        blocked = dict(self.s, budget=1)
        with self.assertRaises(ValueError):
            advance(blocked, solve(blocked), dict(self.d, parent=sha(solve(blocked))))

    def test_prior_is_not_a_verdict(self):
        a = advise(self.s, self.x["prior"])
        self.assertEqual((a["at"], a["cost"], a["forecast_yield"]), (9, 8, "11/12"))
        self.assertEqual(a["status"], "ambiguous")
        different = advise(self.s, dict(self.x["prior"], penalty=10))
        self.assertIsNone(different["at"])
        self.assertEqual(different["checked_plan"], a["checked_plan"])
        self.assertEqual(different["question"], a["question"])
        self.assertIsNone(advise(dict(self.s, budget=0), self.x["prior"])["at"])
        for bad in [dict(self.x["prior"], penalty=-1), dict(self.x["prior"], profiles=[])]:
            with self.assertRaises(ValueError):
                advise(self.s, bad)

    def test_agent_and_gate(self):
        cmds = {
            "shape": ("spec",),
            "shape-check": ("spec", "certificate"),
            "shape-update": ("spec", "certificate", "sample"),
            "shape-update-check": ("spec", "certificate", "sample", "child"),
            "instruments": ("spec", "menu"),
            "instruments-check": ("spec", "menu", "certificate"),
            "instruments-read": ("spec", "menu", "certificate", "reports"),
            "shape-advice": ("spec", "prior"),
        }
        requests = []
        for op, argv in cmds.items():
            loc = dict(self.x, child=self.x["update"])
            if op.startswith("instruments"):
                loc["certificate"] = loc["instruments"]
            requests.append(dict(op=op, args={k: loc[k] for k in argv}))
        proc = subprocess.run(
            [sys.executable, "-S", "-B", "-m", "fork", "agent"],
            cwd=ROOT,
            input=b"".join(map(encode, requests)),
            check=True,
            capture_output=True,
            timeout=90,
        )
        responses = list(map(json.loads, proc.stdout.splitlines()))
        for req, r in zip(requests, responses, strict=True):
            self.assertEqual(r, dict(ok=True, result=dispatch(req)))
        for flags in ([], ["--json"]):
            test = subprocess.run(
                [
                    sys.executable,
                    "-S",
                    "-B",
                    "-m",
                    "fork",
                    "shape-check",
                    START / "spec.json",
                    START / "certificate.json",
                    "--gate",
                    *flags,
                ],
                cwd=ROOT,
                capture_output=True,
                timeout=90,
            )
            self.assertEqual(test.returncode, 1, test.stderr)

    @skipUnless(which("cc"), "Optional C99 compiler")
    def test_controller(self):
        from tools.shape_native import launch

        docs = b"3 10 200 5\n1 50 5\n8 85 5\n10 106 5\n"
        with TemporaryDirectory() as scratch:
            rows = launch("cc", "-O2", docs, scratch).decode().splitlines()
        self.assertEqual([int(row.split()[0]) for row in rows], [3, 1, 1])
        self.assertEqual(rows[1], "1 75 755 7 8 1 8 0")
