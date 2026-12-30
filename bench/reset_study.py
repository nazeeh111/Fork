"""Fix the reset-menu decisions from pilot data alone. No withheld voltages."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from fork.io import read, require, sha, write
from fork.portfolio import check, run

from .current_study import ASK, questions, spec_for
from .reset_ports import HERE, MENU, NETS, PLAN, protocol, verify

PILOTS = "fbf53d998beeb091fa7c3edbbd0e0e1fc46ad288d43dac6c08d1bfff26d860c0"


def inputs():
    records = verify("pilots", HERE / "pilots.json")
    require(sha(records) == PILOTS, "Different reset pilot")
    for key, _, spec in questions():
        group = [(key, spec)]
        if key.startswith("A-"):
            for rail in NETS:
                variant = spec_for(spec["load_ma"], records["records"][rail]["mean_mv"])
                group.append((rail + key[1:], variant))
        for name, raw in group:
            yield (
                name,
                dict(
                    raw,
                    fixture=dict(
                        raw["fixture"],
                        budget_slots=6,
                        reason="Up to two simulated single-slot reset measurements from the listed menu.",
                    ),
                ),
            )


def archive(folder=HERE, *, generate=False):
    menu = protocol()
    rows = {}
    for key, spec in inputs():
        path = folder / "proofs" / (key + ".json")
        if generate and not path.exists():
            write(path, run(spec, ASK, menu))
        doc = read(path)
        z = check(spec, ASK, menu, doc)
        core = doc["proof"]["core"]
        kind = next(iter(core["envelope"])) if core else None
        rows[key] = dict(
            job=sha(spec),
            proof=sha(doc),
            representation=kind,
            original=z.get("original_linear"),
            status=z["status"],
            price=z.get("minimum_credits"),
            tests=z.get("tests"),
            exclusions=z.get("covered_subsets"),
        )
        if generate:
            print(key, z["status"], kind, z.get("tests"), flush=True)
    require(
        len(rows) == 96
        and set(rows)
        == {f"{k}-{j}-{v}" for k in "ABCDEF" for j in range(1, 5) for v in range(1, 5)},
        "Missing device or quarter",
    )
    record = dict(
        format="fork.reset-orders/1",
        plan=PLAN,
        menu=MENU,
        pilots=PILOTS,
        requirements=sha(ASK),
        records=rows,
        scope="All exposed workloads. Additional synthetic circuit pilots only. Separate original design and response scoring.",
    )
    if generate:
        write(folder / "orders.json", record)
    require(read(folder / "orders.json") == record, "Changed reset menu commitments")
    print("Locked", sha(record), Counter(r["status"] for r in rows.values()), flush=True)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", type=Path)
    arg = parser.parse_args()
    archive(arg.generate or HERE, generate=bool(arg.generate))
