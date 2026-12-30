"""Post-study extension to signed impulse responses on the same instrument grid."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from fork.calibration import check, observe
from fork.io import plain, q, read, require, sha, write
from tools.cases import ROOT

from .current_ports import response
from .current_score import ISSUED, load_registry
from .current_study import ASK, DEST

OUTPUT = ROOT / "results/ringing"
PLAN = ROOT / "research/ringing-plan.json"


def execute(path=DEST, out=OUTPUT, *, generate=False, compare=False):
    from .calendar_oracle import grid_check
    from .current_compare import allowed, assignment, moving

    counters = Counter()
    records = {}
    for key, s, original, doc in load_registry(path):
        artifact = out / "certificates" / (key + ".json")
        if generate and not artifact.exists():
            from fork.calendar_search import run

            price = run(s, doc["certificate"], ASK)
            write(artifact, price)
        d = read(artifact)
        z = check(s, doc["certificate"], ASK, d)
        compare_to = original["minimum_ma"]
        command = z.get("minimum_command_ma")
        if key[0] != "D":
            expected = None if compare_to == "infinite" or q(compare_to) > 35 else q(compare_to)
            require(
                (None if command is None else q(command)) == expected,
                "New method changed a prior range",
            )
        else:
            require(original["price_status"] == "unresolved", "Wrong family for retrospective test")
            counters[z["status"]] += 1
        h, load = assignment(s)
        summary = dict(
            proof=sha(d),
            command_ma=command,
            price_status=z["status"],
            original=original["price_status"],
            nodes=z.get("obstruction", {}).get("nodes", 0),
        )
        if z["status"] in ("request", "no_test"):
            profile = list(map(q, z["schedule_ma"]))
            require(
                moving(load, profile) and allowed(q(command), profile, h), "Nonmatching assignment"
            )
            if z["status"] == "request" and key[0] == "D":
                outcomes = {}
                for k, slope in (("linear", 0), ("knee", 0.65)):
                    value = round(response("D", [command], slope=slope)[0], 3)
                    report = dict(
                        format="fork.calibration-reading/1",
                        reference="Generated ringing " + k,
                        parent=sha(d),
                        delivered_ma=command,
                        drop_mv=str(value),
                    )
                    outcome = observe(s, doc["certificate"], ASK, d, report)
                    goal = max(response("D", profile, slope=slope))
                    outcomes[k] = dict(status=outcome["status"], simulated_mv=f"{goal:.8f}")
                    counters[k + "_verified"] += int(outcome["status"] == "verified")
                    counters[k + "_false_pass"] += int(
                        outcome["status"] == "verified" and goal > 17
                    )
                summary["responses"] = outcomes
        records[key] = summary
        if generate:
            print(key, z["status"], command, flush=True)
    result = plain(
        dict(
            format="fork.ringing/1",
            original=ISSUED,
            plan=sha(read(PLAN)),
            outcomes=records,
            ringing=dict(counters),
            scope="Post hoc. Conditional command-grid prices and analytic voltage simulations, no device measurement.",
        )
    )
    from .receipt_pins import pinned

    pinned("signed", result)
    if generate:
        write(out / "summary.json", result)
    require(read(out / "summary.json") == result, "Ringing replay differs")
    print("Discrete price replay", sha(result), counters, flush=True)
    grid_check(result, path, out, compare)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=OUTPUT)
    p.add_argument("--save", action="store_true")
    p.add_argument("--oracle", action="store_true")
    opt = p.parse_args()
    execute(out=opt.out, generate=opt.save, compare=opt.oracle)
