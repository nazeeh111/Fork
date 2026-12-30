"""Post-outcome policy analysis of existing outcomes, preserving the primary score.

Re-use the complete historic schedule table. The analysis is deliberately
reported separately from choosing any new measurements or evaluating a new unit.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from fork.io import read, require, sha, write
from fork.obligations import choose, triage, verify

from .pulse import COLD, DEFAULT
from .pulse_score import aggregate, rates

PIN = "0a07c6578d8ec954a6c8481aa751ae7b7f0f0da52fd17144d7ace11955edf509"
DEST = DEFAULT.parent / "reprice"


def run(folder, generate=False):
    original = read(DEFAULT / "score.json")
    require(sha(original) == PIN, "Changed HPPC score")
    allcases = original["results"]["5"]["cases"]
    records = {}
    choices = Counter()
    for row in allcases:
        key = row["run"]
        old = row["predictions"]["0"]["status"]
        bundle = row["weights"]
        bundle["Guard"] = bundle["Fork"]
        if old not in ("verified", "falsified", "inconsistent", "unavailable"):
            spec = read(DEFAULT / "plans" / "5" / (key + ".json"))["spec"]
            file = folder / (key + ".json")
            if generate and not file.exists():
                write(file, choose(spec))
            doc = read(file)
            status = verify(spec, doc)
            j, why = triage(spec, status)
            records[key] = dict(sha256=sha(doc), reason=why, step=j)
            choices[why] += 1
            bundle["Detect"] = {str(status["detect"]["step"] or 0): "1"}
            bundle["Decide"] = {str(status["both"]["step"] or 0): "1"}
            bundle["Triage"] = {str(j): "1"}
        else:
            for m in ("Triage", "Detect", "Decide"):
                bundle[m] = {"0": "1"}
    for t in COLD:
        sample = [r for r in allcases if r["temperature"] == t]
        dist = rates(next(iter(r["weights"]["Triage"])) for r in sample if r["run"] in records)
        for r in sample:
            r["weights"]["Triage matched"] = dist if r["run"] in records else {"0": "1"}
    methods = {
        m: aggregate(allcases, m)
        for m in ("Guard", "Detect", "Decide", "Triage", "Triage matched", "Learned", "6 s")
    }
    require(
        methods["Guard"] == original["results"]["5"]["methods"]["Fork"],
        "Inconsistent score under prior rules",
    )
    for k in ("cost", "attempts"):
        require(methods["Triage"][k] == methods["Triage matched"][k], "Different price counts")
    doc = dict(
        format="fork.pulse-reanalysis/1",
        original=PIN,
        methods=methods,
        records=records,
        triage=dict(choices),
    )
    if generate:
        write(folder / "summary.json", doc)
    require(sha(read(folder / "summary.json")) == sha(doc), "Reanalysis changed")
    return doc


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=DEST)
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    result = run(a.folder, a.generate)
    for name, row in result["methods"].items():
        print(
            name,
            *[
                row[k]
                for k in (
                    "correct",
                    "false_release",
                    "false_rejection",
                    "missed_violations",
                    "cost",
                )
            ],
        )
    print(result["triage"])
