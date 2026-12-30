"""Counterfactual outcomes on common responses for the registered nonringing rails.

All rules face the same voltage error sign and delivery offset per episode.
A separate calculation compares the schedules given literally the same
reading. None of these controls operate a physical device.
"""

from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from time import process_time_ns

from fork.io import plain, read, require, sha, write
from tools.cases import ROOT

from .current_compare import assignment, capacity, moving
from .current_ports import kernel, response
from .current_score import load_registry
from .current_study import DEST
from .receipt_pins import pinned


def schedule(h, demand, level, extra):
    """A slow direct enumeration of the current choices at each time.

    Returns the earliest robust schedule or None. The separate voltage
    computation checks all sixteen slots against the measured envelope.
    """
    total = 0
    out = []
    while len(out) < 15:
        j = len(out)
        limit = min(int(level), sum(demand[: j + 1]) - total)
        past = sum(h[j - i] * v for i, v in enumerate(out))
        for u in range(limit, -1, -1):
            if past + h[0] * u + extra * max(0, u - 10) <= 17:
                out.append(u)
                total += u
                break
        else:
            raise ArithmeticError("Earlier prefix violates the envelope")
        if j >= 3 and sum(demand[: j - 2]) > total:
            return None
    if total != sum(demand):
        return None
    out.append(0)
    require(moving(demand, out) and max(out) <= level, "Load or deadline mismatch")
    for j, u in enumerate(out):
        drop = sum(h[j - i] * a for i, a in enumerate(out[: j + 1]))
        require(drop + extra * max(0, u - 10) <= 17, "Schedule exceeds actual ceiling")
    return out


def commands(spec, d):
    val = d["minimum_ma"]
    bounded = 0 if val == "infinite" else F(val)
    return dict(
        Fork=bounded if bounded <= 35 else 0,
        Capacity=F(capacity(spec["load_ma"]), 10),
        Largest=F(35),
        NoTest=0,
        FullReplay=F(max(spec["load_ma"])),
    )


def observe(rail, command, law, error, delta):
    if not command or command > 35:
        return None
    s = command - delta
    require(s > 10, "Probe must extend the band")
    measured = F(str(kernel(rail)[0])) * s + law * (s - 10) + error
    return s, measured


def after(h, report):
    if report is None:
        return F(10), F(0)
    s, y = report
    slope = max(F(0), y + F(1, 5) - h[0] * s) / (s - 10)
    return s, slope


def outcome(rail, law, candidate):
    if candidate is None:
        return Counter(released=0, refused=1, wrong_release=0, within_limit=0)
    peak = max(response(rail, candidate, slope=float(law)))
    return Counter(
        released=1, refused=0, wrong_release=int(peak > 17), within_limit=int(peak <= 17)
    )


def same_read(rail, h, a, law, level, slope, initial):
    planned = [int(F(v)) for v in initial["proposed"]]
    require(moving(a, planned) and max(planned) <= level, "Preplanned exposure exceeded")
    costs = [
        sum(h[j - i] * v for i, v in enumerate(planned[: j + 1])) + slope * max(0, k - 10)
        for j, k in enumerate(planned)
    ]
    return {
        "Keep conditional": planned if max(costs) <= 17 else None,
        "Assume linear": schedule(h, a, 50, F(0)),
        "Reschedule": schedule(h, a, level, slope),
    }


def run(folder=DEST, *, save=False, measure=None):
    timings = Counter()
    data = {}
    ledger = pinned("issued", read(folder / "issued.json"))
    cohort = [u for u in load_registry(folder) if u[0][0] != "D"]
    require(len(cohort) == 48, "Incorrect panel")
    for name, law in (("linear", F(0)), ("knee", F(13, 20))):
        for offset in (F(0), F(1, 20)):
            for error in (F(-1, 5), F(0), F(1, 5)):
                label = f"{name}-offset-{int(offset * 1000)}-error-{int(error * 1000)}"
                rows = {}
                methods = {}
                shared = {}
                for k, s, d, _ in cohort:
                    h, a = assignment(s)
                    rail = k[0]
                    require(
                        h[0] >= sum(h[1:]) and min(h) >= 0 and sorted(h, reverse=True) == h,
                        "Unjustified scheduling class",
                    )
                    row = {}
                    for rule, z in commands(s, d).items():
                        start = process_time_ns()
                        report = observe(rail, z, law, error, offset)
                        level, slope = after(h, report)
                        issued = schedule(h, a, level, slope)
                        timings[rule] += process_time_ns() - start
                        metrics = outcome(rail, law, issued)
                        require(metrics["wrong_release"] == 0, "Unsafe common scheduler")
                        metrics.update(
                            n=1,
                            purchases=int(bool(report)),
                            disallowed=int(z > 35),
                            paid_tenths_ma=int(10 * z) if report else 0,
                            no_guarantee_tenths=int(z * 10)
                            if report and d["price_status"] != "request"
                            else 0,
                        )
                        methods.setdefault(rule, Counter()).update(metrics)
                        row[rule] = dict(data=report, schedule=issued)
                        if rule == "Fork" and report:
                            for option, cmd in same_read(rail, h, a, law, level, slope, d).items():
                                values = outcome(rail, law, cmd)
                                values.update(n=1)
                                shared.setdefault(option, Counter()).update(values)
                                row[option] = cmd
                    rows[k] = row
                require(
                    all(m["n"] == 31 for m in shared.values()) and len(shared) == 3,
                    "Shared measurements missing",
                )
                data[label] = dict(rules=methods, identical_readout=shared, ledger=sha(rows))
    result = plain(
        dict(
            format="fork.common-scheduler/1",
            plan=sha(read(ROOT / "research/shared-control-plan.json")),
            orders=sha(ledger),
            cases=data,
            scope="Post-review simulations. Same plant, meter error sign and performance criterion. Conditional outcomes over a finite challenge grid, not independent trials.",
        )
    )
    dest = folder / "shared.json"
    if save:
        write(dest, result)
    require(read(dest) == result, "Different shared-reading controls")
    print("Shared reading ledger", sha(result))
    for key in ("linear-offset-50-error-200", "knee-offset-50-error-200", "knee-offset-0-error-0"):
        print(
            key,
            {n: (v["released"], v["wrong_release"]) for n, v in data[key]["rules"].items()},
            {
                n: (v["released"], v["wrong_release"])
                for n, v in data[key]["identical_readout"].items()
            },
        )
    if measure:
        write(
            measure,
            dict(
                samples_per_rule=576,
                local_cpu_ns=dict(timings),
                scope="One local replay of reading construction and scheduling. Excludes proposal search, scoring, I/O and simulation.",
            ),
        )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--save", action="store_true")
    p.add_argument("--timing", type=Path)
    a = p.parse_args()
    run(save=a.save, measure=a.timing)
