"""Freeze contrast choices for all earlier linear-return releases.

No downstream model is simulated here. The earlier conditional decisions are
rebuilt from their independently supplied measurements and compared bytewise.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from fork import carryover, portfolio
from fork.io import plain, read, require, sha, write
from tools.cases import ROOT

from .reset_study import ASK, HERE, inputs, protocol

DEST = ROOT / "results/carryover"
PROBES = ROOT / "research/carryover-probes.json"
PLAN = ROOT / "research/carryover-transfer.json"
PRIOR = "745c5639c2f873a1b004c8f47840e2b377aca022c24bf2c382ad394607a8c4bc"


def cases(only=None):
    prior = read(HERE / "summary.json")
    require(sha(prior) == PRIOR, "Different prior results")
    menu = protocol()
    seen = set()
    for key, spec in inputs():
        require(key not in seen and spec["slot_ns"] == 200000, "Check clock and device key")
        seen.add(key)
        if only is not None and key != only:
            continue
        row = prior["records"][key]
        previous = read(HERE / "proofs" / (key + ".json"))
        if "linear" not in row:
            require(previous["result"]["status"] == "insufficient_menu", "Unexpected exclusion")
            yield key, None
            continue
        measurement = row["linear"]["returns"]
        doc = portfolio.run(spec, ASK, menu, report=measurement, previous=previous)
        require(
            sha(doc) == row["linear"]["decision"] and doc["result"]["status"] == "verified",
            "Wrong cold revision or observation",
        )
        yield (
            key,
            dict(spec=spec, ask=ASK, base=doc, menu=menu, report=measurement, probes=read(PROBES)),
        )
    require(len(seen) == 96 and seen == set(prior["records"]), "Missing trial IDs")


def verify(path, *, create=False):
    data = None if create else read(path)
    records = {}
    scores = Counter()
    for key, trial in cases():
        if trial is None:
            records[key] = None
            scores["no_cold_release"] += 1
            continue
        if create:
            from fork.carryover_search import run

            doc = run(**trial)
        else:
            doc = data["records"][key]
        z = carryover.check(**trial, document=doc)
        records[key] = doc
        scores[z["cold_contact"]["status"]] += 1
        scores[z["status"]] += 1
        if z["status"] in ("request", "verified"):
            scores["priced"] += 1
            scores["cost"] += z["minimum_cost"]
            scores["pairs"] += int(len(z["tests"]) == 2)
        if create:
            print(key, z["status"], z.get("tests"), z.get("minimum_cost"), flush=True)
    result = plain(
        dict(
            format="fork.carryover-orders/1",
            prior=PRIOR,
            probes=sha(read(PROBES)),
            plan=sha(read(PLAN)),
            records=records,
            summary=dict(scores),
        )
    )
    if create:
        write(path, result)
        data = read(path)
    require(result == data, "Different carryover orders")
    print("Orders", sha(result), dict(scores), flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    verify(args.save or DEST / "orders.json", create=args.save is not None)
