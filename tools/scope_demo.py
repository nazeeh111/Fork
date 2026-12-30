"""Write an entirely synthetic set of irregular scope exports for the CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from fork.io import q, read, require, write
from fork.portfolio import run
from fork.scope import read_returns
from fork.trace_files import csv_data, decimal, read_job

from .cases import ROOT

TICKS = (0, 5, 14, 29, 48, 57, 76, 95)


def capture(path, name, values, current):
    role = "impulse" if name == "pilot" else "reset"
    setup = dict(
        format="fork.scope/1",
        kind=role,
        reference="Synthetic calibrated channels",
        source="synthetic",
        slot_ns=100,
        slots=len(values),
        start_ns=0,
        max_gap_ns=20,
        time_error_ns="0.1",
        slew_mv_per_ns="0.0001",
        voltage_error_mv="0.009",
        current_error_ma="0.01",
        columns={
            "time_ns": dict(name="Seconds", scale=10**9, offset=0),
            "current_ma": dict(name="Current (A)", scale=1000, offset=0),
            "drop_mv": dict(name="Supply (V)", scale=-1000, offset=1200),
        },
    )
    # The sample exactly at a boundary is deliberately unusable.
    rows = [
        [
            decimal(q(100 * i + t) / 10**9),
            decimal(q(current) / 1000) if i == 0 else 0,
            decimal((1200 - q(v)) / 1000) if t else 1,
        ]
        for i, v in enumerate(values)
        for t in TICKS
    ]
    write(path / f"{name}.json", setup)
    write(path / f"{name}.csv", csv_data(("Seconds", "Current (A)", "Supply (V)"), rows))
    return dict(id=name, scope=name + ".csv", meter=name + ".json")


def generate(out):
    source = ROOT / "examples/dual-range"
    ask = read(source / "requirements.json")
    menu = read(source / "meters.json")
    spec = read(source / "spec.json")
    row = spec["history"][0]
    descriptor = capture(out, "pilot", row["drop_mv"], row["current_ma"][0])
    write(out / "spec.json", dict(spec, history=[descriptor]))
    write(out / "meters.json", menu)
    write(out / "requirements.json", ask)
    spec = read_job(out)
    plan = run(spec, ask, menu)
    require(plan["result"]["tests"] == ["precision", "wide"], "Check meter selection")
    for branch in ("linear", "loss"):
        rows = []
        returned = read(source / f"{branch}-2.json")
        d = plan
        for j, entry in enumerate(returned["readings"], 1):
            name = f"{branch}-{entry['id']}"
            raw = capture(out, name, [entry["drop_mv"]], entry["readback_ma"])
            rows.append(dict(raw, id=entry["id"]))
            path = out / f"{branch}-{j}.json"
            write(
                path,
                dict(
                    format="fork.scope-returns/1", parent=plan["result"]["plan_id"], readings=rows
                ),
            )
            acquisition = read_returns(path, spec, menu)
            d = run(spec, ask, menu, previous=d, report=acquisition)
        require(
            d["result"]["status"] == ("verified" if branch == "linear" else "counterexample"),
            "Unexpected decision from synthetic samples",
        )
    return plan


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    print("Generated synthetic scope job", generate(args.folder)["result"]["plan_id"])
