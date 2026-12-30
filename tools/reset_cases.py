"""Recheck the new meter menu studies in a source checkout."""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from bench import delay_compare, reset_ports, reset_score
from fork.io import q, read, require, sha, write
from fork.portfolio import check
from fork.scope import reduce_capture
from fork.trace_files import read_job
from fork.tradeoffs import check as delay_check

from .cases import ROOT
from .claims import references

BASE = ROOT / "results"
LEDGER = ROOT / "research/reset-evidence.json"
SUMMARY = "745c5639c2f873a1b004c8f47840e2b377aca022c24bf2c382ad394607a8c4bc"
LATENCY = "0386024f31902d5bbf15beec2f0f8b66db78263ec01e4658054c48138fccb8e0"


def facts():
    table = []

    def values(name, path, **kwargs):
        table.extend(("results/" + name + ".json", [*path, k], v) for k, v in kwargs.items())

    values("dual-range/decision", ["result"], minimum_credits=3, covered_subsets=3)
    values("dual-range/linear-2", ["result"], status="verified", peak_bound_mv="361/102", spent=3)
    values(
        "dual-range/loss-2", ["result", "obstruction"], at_most_pc="400", required_pc="500", slot=2
    )
    values(
        "reset/summary",
        ["checks"],
        new_designs=32,
        inside=32,
        wrong=0,
        verified=15,
        falsified=16,
        ambiguous=1,
        two_required=0,
    )
    for name, c, t, n in [
        ("Fork", "180", "61", "61"),
        ("One with feasibility table", "180", "61", "61"),
        ("Largest precision", "960", "96", "61"),
        ("Largest cheap", "288", "96", "60"),
        ("Uniform", "5568/11", "1632/11", "441/11"),
        ("D-optimal", "672", "192", "40"),
    ]:
        values("reset/summary", ["totals", "all", name], credits=c, tests=t, guaranteed=n)
    for name, released, failed in (("linear", 61, 0), ("knee", 2, 59)):
        values(
            "reset/summary",
            ["returns", "all", name],
            tested=61,
            attempts=61,
            released=released,
            release_errors=0,
            contingent_failures=failed,
        )
    values(
        "reset/latency",
        ["groups", "all"],
        feasible_three=61,
        feasible_relaxed=62,
        cheaper_if_relaxed=5,
        new_if_relaxed=1,
        proofs=321,
        jobs=96,
        **{"3_exposure": 6, "3_linear_core": 29},
    )
    values("reset/oracle", [], solves=1152)
    values("reset/latency-oracle", [], solves=17664)
    for s, amount in (("designs", 32), ("pilots", 2)):
        values("reset/" + s, [], fresh=amount, reused=0)
    return references(table)


def examples():
    path = ROOT / "examples/dual-range"
    out = BASE / "dual-range"
    spec = read_job(path)
    ask, menu = read(path / "requirements.json"), read(path / "meters.json")
    d = read(out / "decision.json")
    initial = check(spec, ask, menu, d)
    for kind in ("linear", "loss"):
        for i in (1, 2):
            obs = read(path / f"{kind}-{i}.json")
            require(obs["parent"] == initial["plan_id"], "Incorrect instrument")
            check(spec, ask, menu, read(out / f"{kind}-{i}.json"), report=obs)
    for name in ("dual-range", "accelerator"):
        p = ROOT / "examples" / name
        delay_check(
            read_job(p),
            read(p / "requirements.json"),
            read(p / "meters.json"),
            read(BASE / name / "options.json"),
        )
    from .scope_demo import generate

    with TemporaryDirectory() as d:
        local = Path(d)
        generate(local)
        reduction = reduce_capture(read(local / "pilot.json"), (local / "pilot.csv").read_bytes())
        require(q(reduction["error_mv"]) == q("0.0094025"), "Different scope calculation")
    print(
        "Checked two-instrument purchases, schedule alternatives and timestamped inputs", flush=True
    )


def verify(*, full=False, spice=False):
    examples()
    rows = facts()
    require(read(LEDGER) == rows, "Mismatch in meter claims")
    print("Checked", len(rows), "instrument facts", flush=True)
    require(sha(reset_score.run_study()) == SUMMARY, "Meter scoring changed")
    from bench.scope_replay import verify_import

    verify_import(read(BASE / "reset/imported.json"))
    expected = read(BASE / "reset/latency-oracle.json")
    latency = read(BASE / "reset/latency.json")
    require(sha(latency) == LATENCY, "Timing claims changed")
    delay_compare.compare(latency, expected)
    if full:
        require(delay_compare.replay() == latency, "Different timing proof")
    if spice:
        with TemporaryDirectory() as d:
            for case in ("pilots", "designs"):
                src = BASE / "reset/orders.json" if case == "designs" else None
                fresh = reset_ports.record(case, Path(d) / (case + ".json"), src)
                old = read(BASE / f"reset/{case}.json")
                for k, r in fresh["records"].items():
                    require(
                        all(
                            abs(q(x) - q(y)) < q("0.0003")
                            for x, y in zip(r["mean_mv"], old["records"][k]["mean_mv"], strict=True)
                        ),
                        "New circuit responses changed",
                    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--save", action="store_true")
    opt = p.parse_args()
    if opt.save:
        write(LEDGER, (json.dumps(facts(), indent=2, ensure_ascii=False) + "\n").encode())
    verify(full=True)
