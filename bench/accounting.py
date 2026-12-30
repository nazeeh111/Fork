"""Count all optimized fits and LPs in both frozen comparisons, in separate units."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from fork.io import q, read, require, sha, write
from tools.cases import ROOT, archive_rows

from .analyze import LOCK
from .score_boards import PUBLISHED_LOCK


def count(*, repeat=False):
    one = ROOT / "results/bit"
    two = ROOT / "results/boards"
    battery, boards = read(one / "lock.json"), read(two / "lock.json")
    require(sha(battery) == LOCK and sha(boards) == PUBLISHED_LOCK, "Wrong frozen runs")
    cases = archive_rows("assessment")
    ambiguous = 0
    rows = {}
    for name, h in battery["cases"].items():
        d = read(one / name / "freeze.json")
        require(sha(d) == h, "Different battery forecast")
        ambiguous += d["forecasts"][0]["pilot_status"] == "ambiguous"
        rows[name] = d
    cb = Counter()
    cb["reported_solver_lp"] = sum(
        x["lp_calls"] for d in rows.values() for x in d["computations"].values()
    )
    cb["training_lp"] = battery["training_lp"]
    cb["shared_decision_slate_lp"] = sum(d["extra_grid_lp"] for d in rows.values())
    cb["slate_one_pole_nnls"] = 36 * ambiguous
    cb["single_fit_nnls"] = 36 * len(rows)
    cs = Counter()
    for name, h in boards["cases"].items():
        d = read(two / name / "case.json")
        require(sha(d) == h, "Different board path")
        cs["reported_solver_lp"] += sum(x["lp_calls"] for x in d["calls"].values())
        cs["grid_baseline_lp"] += 2
        cs["single_fit_nnls"] += 36
    if repeat:
        from scipy import optimize

        from . import choice
        from . import experiment as exp
        from .boards import exposed, point_estimates

        actual = Counter()
        nnls = optimize.nnls

        def counted_nnls(*args, **kwargs):
            actual["nnls"] += 1
            return nnls(*args, **kwargs)

        lp = optimize.linprog

        def counted_lp(*args, **kwargs):
            actual["lp"] += 1
            return lp(*args, **kwargs)

        with (
            patch.object(optimize, "nnls", counted_nnls),
            patch.object(optimize, "linprog", counted_lp),
        ):
            features, recorded = exp.training()
            require(actual["lp"] == recorded == cb["training_lp"], "Different training cost")
            for name, d in rows.items():
                r = cases[name]
                x = exp.masked(r)
                selected, _, _ = choice.choices(
                    x, read(one / name / "initial.json"), features, d["seed"]
                )
                require(
                    selected == read(one / name / "choices.json")["actions"],
                    "Different policy ranking",
                )
                single = next(v for v in d["forecasts"] if v["method"] == "Single fit")
                value = choice.guess(exp.probe(r, x, single["action"]) if single["action"] else x)
                require(abs(q(single["claim"]) - q(value)) < q("1e-8"), "Different scalar forecast")
            require(
                actual["lp"] == recorded + cb["shared_decision_slate_lp"]
                and actual["nnls"] == cb["slate_one_pole_nnls"] + cb["single_fit_nnls"],
                "Battery compute discrepancy",
            )
            print("Archive regeneration", actual, flush=True)
            actual.clear()
            for name in boards["cases"]:
                obj = read(two / name / "instrument.json")
                expected = read(two / name / "case.json")["approximations"]
                for method, current in point_estimates(exposed(obj)).items():
                    ref = expected[method]
                    require(current["status"] == ref["status"], "Different grid or fit decision")
                    if current["interval"] or ref["interval"]:
                        require(
                            all(
                                abs(q(a) - q(b)) < q("1e-7")
                                for a, b in zip(current["interval"], ref["interval"], strict=True)
                            ),
                            "Different grid or fit value",
                        )
            require(
                actual["lp"] == cs["grid_baseline_lp"] and actual["nnls"] == cs["single_fit_nnls"],
                "Board compute discrepancy",
            )
            print("Board controls", actual, flush=True)
    for c in [cb, cs]:
        c["total_lp"] = sum(v for k, v in c.items() if k.endswith("_lp"))
        c["total_nnls"] = sum(v for k, v in c.items() if k.endswith("_nnls"))
    return dict(
        format="fork.work/1",
        locks=[LOCK, PUBLISHED_LOCK],
        battery=dict(cb),
        boards=dict(cs),
        activation=dict(
            assessment_cases=len(rows),
            ambiguous_pilots=ambiguous,
            nnls_per_profile=36,
            boards=len(boards["cases"]),
        ),
        interpretation="Shared computations count once. LP and NNLS are distinct costs. Excludes matrix assembly, exact checking, condition diagnostics and simulation. This is not equality of wall time or FLOPs. Every selector had the same precomputed pilot slate within a study. Policy training and post-query work are additional.",
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--instrument", action="store_true")
    a.add_argument("--out", type=Path, default=ROOT / "results/accounting.json")
    args = a.parse_args()
    report = count(repeat=args.instrument)
    if args.instrument:
        write(args.out, report)
    require(report == read(args.out), "Recorded accounting differs")
    print(report)
