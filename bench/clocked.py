"""Half-second latency and sparse filter study. Retrospective on selected pilots."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median

from fork.check import check
from fork.clocked import as_monitor, check_clock, plan_clock
from fork.io import plain, q, read, require, sha, write
from fork.step import Step
from fork.stream import evaluate
from tools.cases import ROOT
from tools.read_pulses import runs

from .stream import DEST as STREAM
from .stream import questions

PLAN = ROOT / "research/clock-plan.json"
PIN = "7b4a45a160eddf7d9fc4357fc1468781f20f8a3c90b239fc5d869dae8b8554d1"
DEST = ROOT / "results/clock"


def design(folder, make=False):
    require(sha256(PLAN.read_bytes()).hexdigest() == PIN, "Clock plan changed")
    out = {}
    for key, spec, _ in questions():
        stream = read(STREAM / (key + ".json"))["document"]
        path = folder / "plans" / (key + ".json")
        if make and not path.exists():
            stats = {}
            clock = plan_clock(spec, stream, diagnostics=stats)
            write(path, dict(spec=spec, clock=clock, stats=stats))
        item = read(path)
        require(
            item["spec"] == spec
            and item["clock"]["proof"]["continuous"] == stream["proof"]["lower"],
            "Changed stream or input",
        )
        r = check_clock(spec, item["clock"])
        f = r["filter"]
        out[key] = dict(
            proof=sha(item),
            latency_lower=r["earliest_tick_lower"],
            by=r["by_tick"],
            taps=[a["tick"] for a in f["samples"]] if f else [],
            fixed_lower=r["fixed_reads_lower"],
            exact_deadline=r["exact_deadline"],
            exact_count=r["exact_fixed_count"],
            lp_calls=item["stats"]["lp_calls"],
        )
        if make:
            print(
                key,
                out[key]["latency_lower"],
                out[key]["taps"],
                out[key]["exact_count"],
                flush=True,
            )
    report = dict(format="fork.clock-assignments/1", plan=PIN, assignments=out)
    if make:
        write(folder / "assignments.json", report)
    require(report == read(folder / "assignments.json"), "Different half-second plans")
    return report


def observations(record, spec, clock, taps):
    require(
        spec["pilot_mv"] == record.pilot()["pilot_mv"]
        and spec["rest_mv"] == record.pilot()["rest_mv"],
        "Different reference",
    )
    require(taps and all(1 < j < 16 for j in taps), "No endpoint lookups")
    if record.start + 5 * max(taps) >= record.stop:
        return None, None, None
    sensor = as_monitor(spec, clock)
    volts = {str(j): str(record._mv(record.start + 5 * j)) for j in taps}
    stream = dict(artifact=sha(sensor), question=sha(spec), voltage_mv=volts)
    verdict = evaluate(spec, sensor, stream)
    clock_error = max(abs(record._elapsed_us(record.start + 5 * j) - j * 500000) for j in taps)
    return volts, verdict, clock_error


def signed_input(spec, volts):
    # The retired single-read menu is removed. The queried rows are now
    # *past evidence*, not additional authorizations to run a pulse.
    source = dict(spec, actions=[], budget=0)
    base = Step(source).inputs()
    base["design"]["plant"]["channels"] = [f"d{j}" for j in sorted({1, 16, *map(int, volts)})]
    for k, v in volts.items():
        ch = "d" + k
        base["design"]["plant"]["blocks"][0]["response"][ch] = [[1] * int(k), [1]]
        base["evidence"]["observations"].append(
            dict(channel=ch, value=str(q(spec["rest_mv"]) - q(v)), error=spec["pilot_error_mv"])
        )
    base["evidence"]["reference"] += " plus clock-selected pulse rows"
    return base


def readout(folder, ledger, make):
    digest = sha(ledger)
    rowdocs = {}
    for t in (0, -10, -20):
        for r in runs(t):
            if r.key not in ledger["assignments"]:
                continue
            assignment = ledger["assignments"][r.key]
            item = read(folder / "plans" / (r.key + ".json"))
            require(sha(item) == assignment["proof"], "Different filter")
            spec = item["spec"]
            taps = assignment["taps"]
            if not taps:
                rowdocs[r.key] = dict(status="no_filter")
                continue
            volts, val, shift = observations(r, spec, item["clock"], taps)
            if volts is None:
                rowdocs[r.key] = dict(status="no_record")
                continue
            inputs = signed_input(spec, volts)
            path = folder / "readings" / (r.key + ".json")
            if make and not path.exists():
                from fork import verify

                write(path, verify(**inputs, plan_tests=False, steps=8, grid=24))
            doc = read(path)
            result = check(doc, **inputs)
            rowdocs[r.key] = dict(
                status=result["status"],
                hash=sha(doc),
                filter=val,
                readings=volts,
                drop_mv=result["claim"]["outer"],
                max_clock_error_us=shift,
            )
        if make:
            print("Replayed samples", t, len(rowdocs), flush=True)
    require(len(rowdocs) == 55, "Incomplete clock cohort")
    obj = dict(format="fork.clock-readings/1", assignment_hash=digest, rows=rowdocs)
    if make:
        write(folder / "readings.json", obj)
    require(obj == read(folder / "readings.json"), "Clock predictions changed")
    return obj


def score(folder, ledger, records, make=False):
    rows = {}
    for t in (0, -10, -20):
        for r in runs(t):
            if r.key not in records["rows"]:
                continue
            forecast = records["rows"][r.key]
            y = r.endpoint()["mv"]
            status = forecast["status"]
            complete = "filter" in forecast and y is not None
            result = dict(mv=y, status=status, observed=y is not None, readout=complete)
            if complete:
                value = q(y)
                label = value >= 3200
                sign = forecast["filter"]
                lower, upper = forecast["drop_mv"]
                delta = q(r.pilot()["rest_mv"]) - value
                strong = value <= 3100 or value >= 3300
                result.update(
                    clear=strong,
                    disagrees=(value <= 3100 and sign["failure_margin_excluded"])
                    or (value >= 3300 and sign["pass_margin_excluded"]),
                    both_excluded=sign["failure_margin_excluded"] and sign["pass_margin_excluded"],
                    decided=status in ("verified", "falsified"),
                    correct=(status == "verified" and label)
                    or (status == "falsified" and not label),
                    violation=not label,
                    missed=not label and status != "falsified",
                    false_release=not label and status == "verified",
                    false_rejection=label and status == "falsified",
                    contains=(
                        lower is not None and upper is not None and q(lower) <= delta <= q(upper)
                    ),
                )
            rows[r.key] = result
    plans = [d for key, d in ledger["assignments"].items() if key != "model"]
    counts = {
        k: sum(int(x.get(k, False)) for x in rows.values())
        for k in (
            "observed",
            "readout",
            "clear",
            "disagrees",
            "both_excluded",
            "decided",
            "correct",
            "violation",
            "missed",
            "false_release",
            "false_rejection",
            "contains",
        )
    }
    price = dict(
        exact_deadline=sum(d["exact_deadline"] for d in plans),
        exact_count=sum(d["exact_count"] for d in plans),
        counts=dict(Counter(str(len(d["taps"])) for d in plans)),
        total_samples=sum(len(d["taps"]) for d in plans),
        median_ms=median(500 * d["by"] for d in plans if d["taps"]),
        max_clock_error_us=max(r.get("max_clock_error_us", 0) for r in records["rows"].values()),
    )
    report = plain(
        dict(
            format="fork.clock-score/1",
            readings=sha(records),
            summary=counts,
            prices=price,
            rows=rows,
        )
    )
    if make:
        write(folder / "score.json", report)
    require(read(folder / "score.json") == report, "Clocked outcomes changed")
    return report


def replay(folder):
    assignments = design(folder)
    readings = readout(folder, assignments, False)
    return score(folder, assignments, readings)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("assign", "read", "score", "check"))
    p.add_argument("--folder", type=Path, default=DEST)
    p.add_argument("--expected")
    a = p.parse_args()
    if a.stage == "assign":
        result = design(a.folder, True)
    elif a.stage == "check":
        result = replay(a.folder)
    else:
        obj = design(a.folder)
        if a.stage == "read":
            require(sha(obj) == a.expected, "Different clock lock")
            result = readout(a.folder, obj, True)
        else:
            rec = readout(a.folder, obj, False)
            require(sha(rec) == a.expected, "Different voltage table")
            result = score(a.folder, obj, rec, True)
            print(result["summary"], result["prices"])
    print(a.stage, sha(result))
