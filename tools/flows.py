"""Reproduce complete local intervention records without operating a device."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from fork import check
from fork.io import q, read, require, sha, write
from fork.model import build
from fork.operations import check_step, request, update
from fork.runner import execute, grant_for, validate
from fork.spice import measure, number

from .cases import ROOT, archive_rows


def fixture(which):
    if which == "archive":
        meta, rows = archive_rows("development")["g00-r00"]
        # An archive custodian would expose only the purchased channels.
        keys = (5, 12, 15, 18, 22, 25, 35, 45)
        values = {f"f{i}.{axis}": rows[i][axis + "_mohm"] for i in keys for axis in ("re", "im")}
        return dict(
            format="fork.offline/1",
            backend="table",
            condition="BIT-EIS " + meta["run"],
            payload=values,
        )
    branches = [
        "R1 port p1 " + number(0.012),
        "L1 p1 " + ("0" if which == "flat" else "p2") + " " + number(0.0001 / (math.tau * 1000)),
    ]
    if which == "ring":
        omega = math.tau * 80000
        for c, v in (("R", 0.018), ("C", 22 / (omega * 0.018)), ("L", 0.018 / (omega * 22))):
            branches.append(f"{c}2 p2 0 {number(v)}")
    return dict(
        format="fork.offline/1",
        backend="ngspice",
        condition="prototype-A fixture 1",
        payload=branches,
    )


def replay(folder, which, generate=False):
    example = "cell" if which == "archive" else "rail"
    orig = read(ROOT / "results" / example / "receipt.json")
    box = fixture(which)
    target = folder / which
    name = target / "fixture.json"
    if generate:
        write(name, box)
    require(box == read(name), "Offline source changed")
    summary = {"source": box["backend"], "start": orig["certificate_sha256"], "steps": []}
    doc = orig
    for i in (1, 2):
        if not doc["result"]["plan"]["request"]:
            break
        root = target / str(i)
        ask = request(doc)
        approval = grant_for(doc, box)
        if generate:
            write(root / "request.json", ask)
            write(root / "approval.json", approval)
            obs = execute(doc, box, approval, output=root / "observation.json")
            if not (root / "receipt.json").exists():
                write(root / "receipt.json", update(doc, obs))
        validate(doc, box, read(root / "approval.json"))
        require(ask == read(root / "request.json"), "Proposal drift")
        obs = read(root / "observation.json")
        child = read(root / "receipt.json")
        state = check_step(doc, obs, child)
        require(
            obs["reference"] == f"{box['backend']} offline approval {sha(approval)}",
            "Approval identity changed",
        )
        summary["steps"].append(
            dict(
                request=ask["action"],
                cost=ask["cost"],
                outcome=state["status"],
                outer=state["claim"]["outer"],
                spent=state["plan"]["spent"],
                receipt=child["certificate_sha256"],
            )
        )
        doc = child
    m = build(**doc["inputs"])
    if which != "archive" and generate:
        # Independent simulation for audit only, after decisions.
        hz = [v for k, v in sorted(orig["inputs"]["design"]["plant"]["tones_hz"].items())]
        r = tuple(map(q, measure(box["payload"], hz)))
        require(
            all(abs(r[i] - y) <= e for i, y, e in m.evidence),
            "Fixture disagrees with pilot or paid query",
        )
        require((m.value(r) <= m.limit) == (which == "flat"), "Unexpected simulator outcome")
        write(
            target / "simulator-audit.json",
            dict(
                claim_mW=float(m.value(r)),
                frequencies_hz=hz,
                full_response_mohm=list(map(float, r)),
            ),
        )
    if which != "archive":
        require(
            check(doc)["status"] == ("verified" if which == "flat" else "falsified"),
            "Unexpected conclusion",
        )
        actual = read(target / "simulator-audit.json")
        r = tuple(map(q, actual["full_response_mohm"]))
        require(
            all(abs(r[i] - y) <= e for i, y, e in m.evidence)
            and abs(m.value(r) - q(actual["claim_mW"])) < q("1e-8"),
            "Incompatible record",
        )
    if generate:
        write(target / "summary.json", summary)
    require(summary == read(target / "summary.json"), "Transition summary drift")
    print(which, *summary["steps"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ROOT / "results/loops")
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    for key in ("ring", "flat", "archive"):
        replay(a.folder, key, a.generate)
