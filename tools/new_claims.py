"""Typed cross-checks for the calibration, current, shape and energy studies."""

from __future__ import annotations

import json

from fork.io import read, require, write

from .cases import ROOT
from .claims import references

LEDGER = ROOT / "research/v3-evidence.json"
TABLE = []


def entries(name, path, **pairs):
    for label, value in pairs.items():
        TABLE.append(("results/" + name + ".json", [*path, label], value))


entries(
    "accelerator/decision",
    ["result"],
    minimum_command_ma="151/10",
    charge_pc="9900",
    linear_only_delay_slots=3,
    linear_only_peak_mv="515808343/50000000",
    original="falsified",
)
entries(
    "accelerator/decision",
    ["proof", "price", "result", "obstruction"],
    slot=9,
    at_most_pc="9200",
    required_pc="9700",
)
entries(
    "accelerator/decision",
    ["proof", "price", "result"],
    continuous_command_ma="1503/100",
    effective_ma="15",
)
entries("accelerator/comparison", ["cases", "linear"], measured_mv="906/125", status="verified")
entries(
    "accelerator/comparison",
    ["cases", "knee"],
    measured_mv="10563/1000",
    status="counterexample",
    alternative_delay=4,
)
entries(
    "current/issued", ["status"], request=31, impossible=14, insufficient_range=3, unresolved=16
)
entries(
    "current/score",
    ["totals", "all"],
    n=64,
    original_covered=64,
    original_released=16,
    original_falsified=48,
    original_wrong=0,
    silent_false_pass=16,
    ordered=31,
    linear_cleared=31,
    nonlinear_violations=29,
    nonlinear_cleared=1,
    nonlinear_false_pass=0,
    nonlinear_refused_good=1,
    nonlinear_requires_delay_change=1,
    nonlinear_impossible=28,
)
entries("current/controls", ["performance", "all", "Fork"], orders=31, capable=31, charged_slots=93)
entries(
    "current/controls", ["performance", "all", "Largest"], orders=48, capable=31, charged_slots=144
)
entries("current/controls", ["performance", "all", "Capacity"], orders=42, capable=28, disallowed=6)
entries(
    "ringing/summary",
    ["ringing"],
    request=14,
    insufficient_range=2,
    linear_verified=14,
    knee_verified=0,
    linear_false_pass=0,
    knee_false_pass=0,
)
entries(
    "arts/summary",
    ["results", "floor3650-e5", "aggregate", "Transport", "raw"],
    starts="540",
    observed="538",
    violations="295",
    correct="507",
    missed="10",
    unresolved="31",
    reads="244",
    wait="423",
    contradicted_later="1",
)
entries("arts/native", ["totals"], streams=38715, updates=164156)
entries(
    "sodium/summary",
    ["results", "2500000-5000", "aggregate", "Transport", "raw"],
    observed="80",
    violations="12",
    correct="77",
    missed="2",
    wait="140",
)
entries(
    "sodium/summary",
    ["results", "2500000-5000", "aggregate", "Index 3", "raw"],
    correct="77",
    wait="98",
)
entries("sodium/summary", ["results", "2500000-5000", "points", "Single fit"], reads=49, correct=80)
entries("transfer-controls", ["sodium", "2500000-5000", "point"], pilot_only=31, loss="7/160")
entries("transfer-controls", ["arts"], background_541=517, rows_counted=5389)
entries(
    "work/summary",
    ["scenarios", "stationary"],
    minimum_slots=392,
    globally_minimum_radius=True,
    floor_pj="299/1000",
)
entries("work/summary", ["scenarios", "stationary", "estimator"], sensitivity_pj_per_ohm="9")
entries("work/summary", ["scenarios", "critical"], minimum_slots="infinite")
entries("work/summary", ["scenarios", "same-budget"], floor_pj="598/125")
entries(
    "work/controls",
    ["sector", "finite"],
    base_witness_pj="28859/125",
    expanded_witness_pj="248497/1000",
    basis_points=9932,
    work_per_ohm_pj="141/80",
    maximum_certified_slope_ohm="28256/3525",
)
for who in ("coded", "signed_replay"):
    entries("work/parity", ["schedules", who], radius_pj="598/125", duration_slots=392)
for j, amount in enumerate([26, 84, 148, 244, 276, 340, 532, "infinite"]):
    entries("work/prices", ["prices", j], exact=amount)
entries("work/prices", ["prices", 3], radius_pj="155085849782/51943504625")
entries("work/seven", [], minimum=244, simulations=30)


entries(
    "current/shared",
    ["cases", "linear-offset-50-error-200", "rules", "Largest"],
    released=31,
    no_guarantee_tenths=5950,
)
entries(
    "current/shared",
    ["cases", "linear-offset-50-error-200", "rules", "Capacity"],
    released=28,
    no_guarantee_tenths=3341,
)
entries(
    "current/shared",
    ["cases", "knee-offset-50-error-200", "identical_readout", "Reschedule"],
    released=2,
    wrong_release=0,
)
entries(
    "current/shared",
    ["cases", "knee-offset-50-error-200", "identical_readout", "Keep conditional"],
    released=1,
    wrong_release=0,
)


def verify(*, save=False):
    rows = references(TABLE)
    if save:
        write(LEDGER, (json.dumps(rows, ensure_ascii=False, indent=2) + "\n").encode())
    require(read(LEDGER) == rows, "Third claim ledger changed")
    print("Replayed", len(rows), "additional typed claims", flush=True)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--save", action="store_true")
    verify(save=p.parse_args().save)
