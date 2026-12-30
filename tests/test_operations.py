"""End-to-end tests at actual CLI, agent, conversion and instrument boundaries."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from fork import check
from fork.ingest import ingest, reflection, s1p
from fork.io import encode, q, read, sha, write
from fork.model import build
from fork.operations import check_step, dispatch, request, validate_observation
from fork.runner import execute, grant_for
from fork.spice import measure
from tools.cases import ROOT, rail

from .test_kernel import receipt


def local(*args, stdin=None):
    return subprocess.run(
        [sys.executable, "-B", "-m", "fork", *map(str, args)],
        input=stdin,
        cwd=ROOT,
        text=True,
        capture_output=True,
        timeout=240,
    )


class Boundary(unittest.TestCase):
    def test_import_composition(self):
        for prefix in (
            "import bench.fixtures, bench.boards, bench.analyze, fork",
            "import bench.analyze, fork.check, bench.boards, fork",
        ):
            p = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-c",
                    prefix
                    + "; assert callable(bench.boards.check) and callable(bench.analyze.check) and callable(fork.check)",
                ],
                cwd=ROOT,
                capture_output=True,
                check=False,
            )
            self.assertEqual(p.returncode, 0, p.stderr)

    def test_closed_loop_records(self):
        for lab, condition, count in [
            ("flat", "verified", 2),
            ("ring", "falsified", 1),
            ("archive", "falsified", 1),
        ]:
            d = ROOT / "results/loops" / lab
            x = receipt("cell" if lab == "archive" else "rail")
            for i in range(1, count + 1):
                root = d / str(i)
                proposed = request(x)
                self.assertEqual(read(root / "request.json"), proposed)
                obs = read(root / "observation.json")
                y = read(root / "receipt.json")
                step = check_step(x, obs, y)
                self.assertEqual(
                    step["plan"]["spent"], x["result"]["plan"]["spent"] + proposed["cost"]
                )
                with self.assertRaises(ValueError):
                    check_step(x, obs, x)
                x = y
            self.assertEqual(step["status"], condition)
            with self.assertRaises(ValueError):
                request(x)

    def test_unmodeled_guard(self):
        d = ROOT / "results/escape"
        doc = read(d / "original.json")
        self.assertEqual(check(doc)["status"], "verified")
        with self.assertRaises(ValueError):
            request(doc)
        for j in ("0", "1"):
            self.assertEqual(request(doc, passive=True), read(d / j / "request.json"))
            child = read(d / j / "child.json")
            check_step(doc, read(d / j / "observation.json"), child, passive=True)
            doc = child
        scope = dispatch({"op": "boundary", "args": {"receipt": doc, "materialize": False}})
        self.assertEqual(scope["result"]["status"], "falsified")
        self.assertEqual(check(doc)["status"], "inconsistent")

    def test_guard_exit_status(self):
        for path, flag, code in [
            ("escape/original.json", "--gate", 0),
            ("escape/original.json", "--passive-gate", 1),
            ("loops/flat/2/receipt.json", "--passive-gate", 0),
            ("rail/receipt.json", "--gate", 1),
        ]:
            process = local("check", ROOT / "results" / path, flag, "--json")
            self.assertEqual(process.returncode, code, process.stderr)
            self.assertIn("status", json.loads(process.stdout))
        bad = local(
            "check", "results/rail/receipt.json", "--claim", "examples/cell/claim.json", "--gate"
        )
        self.assertEqual(bad.returncode, 2)

    def test_roundtrip_agent(self):
        msg = [
            {"op": "check", "args": {"receipt": receipt()}},
            {"op": "request", "args": {"receipt": receipt()}},
            {"op": "execute", "args": {}},
            {"op": "revise", "args": {"receipt": receipt()}},
        ]
        s = '{"op":"request","op":"verify","args":{}}\n' + "".join(encode(x).decode() for x in msg)
        p = local("agent", stdin=s)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = [json.loads(x) for x in p.stdout.splitlines()]
        self.assertEqual([x["ok"] for x in rows], [False, True, True, False, True])
        self.assertEqual(rows[-1]["result"]["basis_points"], 7652)

    def test_raw_file_binding(self):
        for name, ext in [("rail", "s1p"), ("cell", "csv")]:
            p = ROOT / "examples/capture" / name
            spec = read(p / "capture.json")
            path = p / ("pilot." + ext)
            if name == "cell" and not path.exists():
                # Losslessly reconstruct the CSV from the example receipt.
                values = {
                    x["channel"]: x["value"]
                    for x in read(ROOT / "examples/cell/evidence.json")["observations"]
                }
                rows = [
                    "frequency_hz,re_mohm,im_mohm",
                    *(
                        f"{hz},{values[t + '.re']},{values[t + '.im']}"
                        for t, hz in (("f0", "10000.0"), ("f30", "10.0"), ("f40", "1.0"))
                    ),
                ]
                raw = ("\n".join(rows) + "\n").encode()
            else:
                raw = path.read_bytes()
            design = read(ROOT / "examples" / name / "design.json")
            self.assertEqual(ingest(design, spec, raw), read(p / "converted.json"))
            with self.assertRaises(ValueError):
                ingest(design, spec, raw + b" ")
            test = deepcopy(spec)
            test["condition"] = "other"
            with self.assertRaises(ValueError):
                ingest(design, test, raw)
            test = deepcopy(spec)
            test["source"] = "permissioned"
            with self.assertRaises((ValueError, KeyError)):
                ingest(design, test, raw)

    def test_touchstone_math(self):
        self.assertEqual(reflection(0, 0, 50, 0), (50000, 0, 0))
        self.assertEqual(reflection(0, 1, 50, 0), (0, 50000, 0))
        for gamma in ("0.95", "-0.987", "0.25"):
            a, b, e = reflection(gamma, ".001", 50, ".002")
            for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                r, i, _ = reflection(q(gamma) + dx * q(".002"), q(".001") + dy * q(".002"), 50, 0)
                self.assertLessEqual(abs(r - a), e)
                self.assertLessEqual(abs(i - b), e)
        for body in (
            b"# HZ S RI R 50\n10 1 0",
            b"# HZ S MA R 50\n10 .5 90",
            b"1 0.1 0",
            b"# HZ S RI R 50\n10 0 1\n10 0 1",
        ):
            with self.assertRaises(ValueError):
                list(s1p(body, 0))

    def test_permissioned_scope(self):
        x = rail()
        x["evidence"]["source"] = "permissioned"
        with self.assertRaises(ValueError):
            build(**x)
        # A schema-only fixture, never persisted as an observation.
        acceptance = dict(
            quality_checked=True,
            raw_sha256=sha("unit-test-fixture"),
            local_permission="test-local",
            calibration="test-device",
        )
        x["evidence"]["approval"] = acceptance
        self.assertEqual(build(**x).source, "permissioned")
        proposal = read(ROOT / "results/loops/flat/1/request.json")
        answer = read(ROOT / "results/loops/flat/1/observation.json")
        proposal["source"] = answer["source"] = "permissioned"
        with self.assertRaises(ValueError):
            validate_observation(proposal, answer)
        answer["acceptance"] = acceptance
        self.assertEqual(validate_observation(proposal, answer)["approval"], acceptance)
        acceptance["quality_checked"] = 1
        with self.assertRaises(ValueError):
            build(**x)

    def test_offline_receipt(self):
        branch = ROOT / "results/loops/flat"
        box = read(branch / "fixture.json")
        doc = receipt()
        grant = read(branch / "1/approval.json")
        self.assertEqual(grant_for(doc, box), grant)
        for wrong in [
            dict(grant, max_cost=100),
            dict(grant, request="f" * 64),
            dict(grant, action="sweep-a"),
        ]:
            with self.assertRaises(ValueError):
                execute(doc, box, wrong)
        with (
            tempfile.TemporaryDirectory() as t,
            patch("fork.spice.measure", side_effect=AssertionError("duplicate execution")),
        ):
            path = Path(t) / "obs.json"
            answer = read(branch / "1/observation.json")
            write(path, answer)
            self.assertEqual(execute(doc, box, grant, output=path), answer)
            wrong = path.with_name("tampered.json")
            changed = deepcopy(answer)
            changed["values"]["b.re"] = "123.4"
            write(wrong, changed)
            with self.assertRaises(ValueError):
                execute(doc, box, grant, output=wrong)
        with self.assertRaises(ValueError):
            measure(["R1 port 0 1e+00\n.control\nquit"], [1])

    def test_changed_channels_and_parent(self):
        d = ROOT / "results/loops/ring/1"
        proposal = read(d / "request.json")
        raw = read(d / "observation.json")
        for k, value in [
            ("source", "archive"),
            ("action", "sweep-x"),
            ("condition", "different"),
            ("parent", "f" * 64),
            ("values", {}),
            ("acceptance", {}),
        ]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                validate_observation(proposal, dict(raw, **{k: value}))


if __name__ == "__main__":
    unittest.main()
