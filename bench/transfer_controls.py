"""Post-review checks. No fitting or changes to the sealed acquisition rules."""

from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal
from math import log2
from pathlib import Path

from fork.io import Q, plain, read, require, sha, write
from tools.cases import ROOT
from tools.read_arts import rows

from .arts import ACTIONS, calibration
from .arts_source import register
from .sodium import FOLDER, opened
from .sodium_agents import CONDITIONS
from .sodium_data import frames
from .sodium_score import one

OUT = ROOT / "results" / "transfer-controls.json"


def loading():
    """Audit onsets, rest exclusions and currents directly in the source files."""
    lo, hi, starts, loaded, backgrounds = 0, -(10**12), 0, 0, 0
    trace = {}
    for name in register():
        n = 0
        gap = 0
        old = None
        age = None
        data = iter(rows(name))
        next(data)
        for fields in data:
            amp = Decimal(fields[0]) * 1000000
            if -1220000 <= amp < -750000:
                gap += 1
            else:
                backgrounds += int(gap == 541)
                gap = 0
            if old is not None and abs(old) < 200000 and amp < -1220000:
                age = 0
                n += 1
            if amp > -1220000:
                age = None
            if age is not None and age < 10:
                lo, hi = min(lo, amp), max(hi, amp)
                age += 1
                loaded += 1
            old = amp
        trace[name] = n
        starts += n
    planned = read(ROOT / "results/arts/assignments.json")["current_audit"]
    require({k: v["starts"] for k, v in planned.items()} == trace, "Onsets changed")
    require(
        sum(v["background_541"] for v in planned.values()) == backgrounds,
        "Different background count",
    )
    require(int(hi) == hi and int(lo) == lo, "Use finer current units")
    return dict(
        rows_counted=loaded,
        starts=starts,
        background_541=backgrounds,
        current_ua=[int(lo), int(hi)],
        selection="First ten available loaded rows of each onset, including short records",
    )


def determinant(records, db, floor, e, scale):
    """Score in native bits, then in twice those units at the same wait penalty."""
    key = f"{floor}-{e}"
    schedule = {}
    for k, rec in records.items():
        issued = rec["questions"][key]
        if issued["prior"] != "ambiguous":
            schedule[k] = 0
            continue
        ref, pilot = rec["pilot"]
        curves = [db[name][1] for name in rec["neighbors"]]

        dx = max(ref - pilot, 5000)

        def gain(j, curves=curves, measured=dx):
            if j == 0:
                return 0
            z = [Q(x[j - 1] * measured, max(x[0], 5000)) for x in curves]
            mean = sum(z) / len(z)
            var = sum(x * x for x in z) / len(z) - mean * mean
            return round((scale * log2(1 + 3 * float(var) / e**2) - (j - 1) / 40) * 10**12)

        schedule[k] = max((0, *ACTIONS), key=lambda j: (gain(j), -j))
    return schedule


def compare():
    summary = read(FOLDER / "summary.json")
    a = opened(FOLDER, "assignments", summary["assignments"])
    b = opened(FOLDER, "forecasts", summary["forecast"])
    db = calibration()
    require(sha(db) == a["trained"], "Different calibration")
    records = a["records"]
    # Establish the schedules on pilots and prior responses before reading labels.
    schedules = {}
    for f, e in CONDITIONS:
        tag = f"{f}-{e}"
        saved = {k: r["questions"][tag]["choice"]["D-opt"] for k, r in records.items()}
        primary = determinant(records, db, f, e, 0.5)
        require(primary == saved, "Gaussian acquisition mismatch")
        schedules[tag] = primary, determinant(records, db, f, e, 1)
    truth, _ = frames("score")
    scores = {}
    for f, e in CONDITIONS:
        tag = f"{f}-{e}"
        totals = [Counter(), Counter()]
        u, v = schedules[tag]
        for k, d in truth.items():
            z = one(records[k], b["records"][k], d, f, e)
            for c, assignment in zip(totals, (u, v), strict=True):
                c.update(z["available"][assignment[k]])
        results = [
            {
                key: int(c[key])
                for key in ("correct", "wait", "false_pass", "false_rejection", "reads")
            }
            for c in totals
        ]
        original = summary["results"][tag]
        registered = original["aggregate"]["D-opt"]["raw"]
        require(
            all(int(registered[t]) == x for t, x in results[0].items()), "Different D-opt score"
        )
        p = original["points"]["Single fit"]
        loss = Q(400 * p["false_pass"] + 200 * p["false_rejection"] + p["wait"], 40 * p["n"])
        scores[tag] = dict(
            half_log2=results[0],
            full_log2=results[1],
            changed=sum(u[k] != v[k] for k in u),
            point=dict(fits=p["reads"], pilot_only=p["n"] - p["reads"], loss=loss),
        )
    return scores


def run(destination=None):
    receipt = plain(
        dict(
            format="fork.transfer-controls/1",
            arts=loading(),
            sodium=compare(),
            scope="Post-review current audit and sensitivity only. The registered D-opt policy uses one half log2. Both use 0.025 per index.",
        )
    )
    if destination:
        write(destination, receipt)
    require(read(destination or OUT) == receipt, "Different sensitivity result")
    print("Transfer sensitivity verified", sha(receipt), flush=True)
    return receipt


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", type=Path)
    run(p.parse_args().record)
