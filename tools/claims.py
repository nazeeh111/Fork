"""Pin paper claims to exact locations in primary records, not a substring match."""

from __future__ import annotations

import argparse
from pathlib import Path

from fork.io import encode, read, require

from .cases import ROOT

CLAIMS = [
    (
        "results/bit/scores.json",
        ["lock"],
        "e700a49fa84478d8a4d1d3b96dffc42278055f99503aea81c3538881822e70d9",
    ),
    (
        "results/boards/scores.json",
        ["lock"],
        "e62e16cb3b94bd2e6c322a97d88d165e4e6084219e8624278e36c2a86c179c83",
    ),
    ("results/bit/summary.json", ["statistics", "Fork", "all", "correct"], 57),
    ("results/bit/summary.json", ["statistics", "Learned Q", "all", "correct"], 60),
    ("results/bit/summary.json", ["statistics", "Fork", "all", "covered"], 39),
    ("results/boards/scores.json", ["aggregate", "after", "Full envelope", "cost"], 338),
    ("results/boards/scores.json", ["aggregate", "after", "Unrestricted passive", "cost"], 513),
    ("results/accounting.json", ["battery", "total_nnls"], 3312),
    ("results/accounting.json", ["boards", "total_nnls"], 1728),
    ("results/accounting.json", ["boards", "total_lp"], 4580),
    ("results/accounting.json", ["battery", "total_lp"], 3684),
    ("results/contact/frontier.json", ["stages", 0, "through"], "1/260"),
    ("results/contact/frontier.json", ["stages", 1, "through"], "24/325"),
    ("examples/octaves/order.json", ["certificate", "ratio_lower"], "961467/78422"),
    ("results/rail/hidden/pair.json", ["second_mVrms", 0], "513.07609786"),
    ("results/rail/harden.json", ["revised_ceiling_mw"], "229.96529792"),
    ("results/foster/g05-r06/ngspice.json", ["max_error_mohm"], "1.9451994859309707e-07"),
    ("results/boards/scores.json", ["aggregate", "after", "Full envelope", "false_release"], 4),
    (
        "results/boards/scores.json",
        ["aggregate", "after", "Unrestricted passive", "found_violation"],
        30,
    ),
    ("results/paired.json", ["purchased_paths", "Unrestricted passive", "sweep-b, sweep-a"], 39),
    ("results/transfer/assessment-plus-RL.json", ["summary", "contained"], 71),
    ("results/transfer/assessment-plus-RL.json", ["summary", "decisions"], 0),
    ("results/spectrum/assessment-base.json", ["counts", "excluded"], 40),
    ("results/spectrum/assessment-lead.json", ["counts", "compatible"], 71),
    ("results/scaling/summary.json", ["rows", -1, "decision"], "unresolved"),
    ("results/scaling/summary.json", ["rows", -1, "median_generation_cpu_ms"], "19688.966"),
    ("results/scaling/summary.json", ["rows", -2, "median_generation_cpu_ms"], "774.91"),
    ("results/handoff/score.json", ["strict_improvement_over_error_box"], False),
]


EXTRA = []


def more(file, fields, **values):
    for key, n in values.items():
        EXTRA.append((f"results/{file}.json", [*fields, key], n))


more(
    "pulse/score",
    ["results", "5", "methods", "Fork"],
    starts="137",
    observed="112",
    correct="79",
    actual_violations="55",
    missed_violations="13",
    cost="433",
)
more("pulse/score", ["results", "5", "methods", "Learned"], correct="82", cost="234")
more(
    "pulse/score",
    ["results", "5", "paired", "mae_mv"],
    midpoint_after="16.832403",
    single_mode="10.03143",
)
more("reprice/summary", ["methods", "Detect"], correct="64")
more("reprice/summary", ["methods", "Triage"], correct="105", missed_violations="3")
more(
    "leaf/score",
    ["results", "per_floor", "3200", "1 s"],
    correct="30",
    actual_violations="0",
    cost="24",
)
more("leaf/score", ["results", "per_floor", "3200", "Triage"], cost="256")
more(
    "stream/summary",
    ["pilot_summary"],
    brackets=55,
    median_width_ms="1125/16",
    earlier_stream=46,
    new_brackets_by_6s=8,
)
more("clock/score", ["prices"], exact_count=55, total_samples=109)
more("clock/score", ["summary"], violation=0, correct=45)
more("integer/summary", ["quantum_counts"], **{"1000": 34})
more("code-tree/summary", ["summary"], exact=55, delay_proved=11)
more("short/reading", [], measured_endpoint_mv="3272.16", score=3281)
more("short/certificate", ["result"], unique_minimum=True)
more("native", ["events", -1], vectors=25010001)
more("matched/summary", ["results", "geometric"], median_paired_time_over_workload="20.63306")
more("matched/summary", ["results", "uniform"], median_paired_time_over_workload="13.38322")
more("detune/summary", ["statistics", "shifted", "phase"], success=10)
more("detune/summary", ["statistics", "shifted", "workload"], success=5)
more("detune/summary", ["statistics", "shifted", "geometric"], success=0)


def references(spec=CLAIMS):
    claims = []
    for source, path, value in spec:
        p = ROOT / source
        require(
            p.resolve().is_relative_to(ROOT)
            and not p.is_symlink()
            and p.is_file()
            and p.suffix == ".json"
            and p.parts[len(ROOT.parts)] in ("results", "examples")
            and not any(t.startswith(".") for t in Path(source).parts),
            "Out-of-scope claim source",
        )
        x = read(p)
        for part in path:
            x = x[part]
        require(type(x) is type(value) and x == value, f"Different value at {source} {path}")
        cited = (
            encode({path[-1]: value}).decode()[1:-2]
            if isinstance(path[-1], str)
            else encode(value).decode().strip()
        )
        require(cited in p.read_text(), "Unexpected record coding")
        claims.append(dict(value=cited, source=source, path=path, expected=value))
    return claims


def verify():
    path = ROOT / "research/evidence-batch.json"
    require(read(path) == references(), "The claim ledger differs from the source")
    extra_path = ROOT / "research/additional-evidence.json"
    require(read(extra_path) == references(EXTRA), "Supplementary evidence changed")
    print("Checked", len(CLAIMS) + len(EXTRA), "typed claims")


if __name__ == "__main__":
    import json

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--export", type=Path)
    args = p.parse_args()
    if args.export:
        from fork.io import write

        write(args.export, (json.dumps(references(), ensure_ascii=False, indent=2) + "\n").encode())
    else:
        verify()
