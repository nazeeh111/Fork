"""Freeze all design decisions before scoring the simulated workload responses.

The policy receives an anonymous load, one pilot and a fixture contract.
Only the scorer may load circuits or impose hidden voltages on proposals.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from fork import check_trace, verify_trace
from fork.calibration import check
from fork.calibration_search import run
from fork.io import plain, q, read, require, sha, write
from tools.cases import ROOT
from tools.current_data import PLAN_HASH, register

DEST = ROOT / "results/current"
PILOTS = "f698180d69848c5bea2f31e0a349267a2dd66263a958921d48009cda0151f825"
ASK = dict(quantum_ma=1, linear_through_ma=10, finish_slot=15, peak_ma=50, max_delay_slots=3)
FIXTURE = dict(
    peak_ma=35,
    signed=False,
    error_mv="0.2",
    delivery_ma="0.05",
    quantum_ma="0.1",
    max_slots=1,
    reset_slots=2,
    budget_slots=3,
    permitted=True,
    reason="One offline synthetic reset test only",
)


def spec_for(x, measured):
    require(len(x) == 16 and min(x) >= 0 and max(x) == 50 and len(measured) == 16, "Unknown shape")
    return dict(
        format="fork.trace/1",
        id="external-load",
        source="synthetic",
        reference="Derived integer workload and a simulated pilot",
        condition="Zero-state incremental held current. Mean slot drop includes all sixteen bins.",
        slot_ns=200000,
        load_ma=x,
        claim=dict(metric="peak_mv", limit=17, guard=2),
        fixture=FIXTURE,
        history=[
            dict(
                id="cal",
                reference="Simulated impulse rounded to microvolt resolution",
                current_ma=[10] + [0] * 15,
                drop_mv=[str(round(q(v), 3)) for v in measured],
                error_mv="0.02",
            )
        ],
    )


def questions(path=DEST):
    src = register()
    from .receipt_pins import pinned

    records = pinned("loads", read(path / "loads.json"))
    pilot = read(path / "pilots.json")
    require(
        sha(pilot) == PILOTS
        and records["plan"] == PLAN_HASH
        and set(records["records"]) == set(src["files"]) - {"LICENSE"},
        "Missing pilot or source device",
    )
    for j, (filename, file) in enumerate(sorted(records["records"].items()), 1):
        require([d["quarter"] for d in file["commands"]] == [1, 2, 3, 4], "Missing load")
        for plan in file["commands"]:
            for device, r in sorted(pilot["records"].items()):
                key = f"{device}-{j}-{plan['quarter']}"
                yield key, filename, spec_for(plan["load_ma"], r["mean_mv"])


def decision(spec):
    cert = verify_trace(spec)
    plan = run(spec, cert, ASK)
    return dict(certificate=cert, qualification=plan)


def evaluate(spec, proposal):
    t = check_trace(spec, proposal["certificate"])
    z = check(spec, proposal["certificate"], ASK, proposal["qualification"])
    return dict(
        status=t["status"],
        range=t.get("interval"),
        price_status=z["status"],
        minimum_ma=z.get("minimum_command_ma"),
        effective_ma=z.get("effective_ma"),
        proposed=z.get("schedule_ma"),
    )


def replay(path=DEST, *, generate=False):
    catalogue = {}
    groups = Counter()
    for key, _, spec in questions(path):
        f = path / "proposals" / (key + ".json")
        if generate and not f.exists():
            write(f, decision(spec))
        doc = read(f)
        r = evaluate(spec, doc)
        groups[r["price_status"]] += 1
        catalogue[key] = dict(input=sha(spec), proof=sha(doc), **r)
        if generate:
            print(key, r["status"], r["price_status"], r["minimum_ma"], flush=True)
    require(len(catalogue) == 64, "Incomplete command population")
    ledger = plain(
        dict(
            format="fork.issued-workloads/1",
            claims=ASK,
            plan=PLAN_HASH,
            loads=sha(read(path / "loads.json")),
            pilots=PILOTS,
            decisions=catalogue,
            status=dict(groups),
            scope="Simulated voltages and transformed current proposals. Local workflow hashes, no independent custody.",
        )
    )
    from .receipt_pins import pinned

    pinned("issued", ledger)
    if generate:
        write(path / "issued.json", ledger)
    require(read(path / "issued.json") == ledger, "Purchase or revision changed")
    print("Frozen transient decisions", sha(ledger), groups, flush=True)
    return ledger


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=DEST)
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    replay(a.folder, generate=a.generate)
