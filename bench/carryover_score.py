"""Apply the frozen contrast plans to two explicit simulated response laws.

The scorer evaluates the arms individually and propagates two scalar states
in time. It never calls the planner's equivalent polynomial or fit routines.
"""

from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from fork.carryover import RETURNS, check
from fork.io import plain, read, require, sha, write

from .carryover_compare import ORDERS
from .carryover_orders import DEST, cases
from .reset_ports import evolution


def simulate(rail, drive, memory):
    """Slot means from a cold state. The excess law reads the pre-slot state."""
    cold = evolution(rail, drive)
    fast = slow = 0.0
    out = []
    for u, baseline in zip(drive, cold, strict=True):
        x = float(F(u))
        rise = min(0.25, max(0, ((fast + slow) / 2 - 2200) / 10000)) if memory else 0.0
        out.append(baseline + x * rise)
        heating = max(x * x - 100, 0)
        fast = 0.1 * fast + heating
        slow = 0.9 * slow + heating
    return out


def entry(key, trial, initial, which, record=None):
    generate = record is None
    if generate:
        from fork.carryover_search import run
    memory = which == "delayed"
    rail = key[0]
    doc = initial
    rows = []
    returns = None
    acquisitions = []
    r = doc["result"]
    while r["status"] == "request":
        request = r["request"]
        raw = next(t for t in trial["probes"]["offers"] if t["id"] == request["id"])
        require(raw["permitted"] and raw["cost"] == request["cost"], "Unlisted measurement")
        prefix = raw["prefix_ma"]
        readout = raw["read_ma"]
        arms = [[*prefix, readout], [*prefix, 0], [*([0] * len(prefix)), readout]]
        require(
            [[F(v) for v in d] for d in request["arms_ma"]] == arms,
            "The simulated fixture and requested arms differ",
        )
        volts = [simulate(rail, drive, memory)[-1] for drive in arms]
        contrast = volts[0] - volts[1] - volts[2]
        y = str(round(contrast, 9))
        require(abs(float(y) - contrast) < float(F(raw["error_mv"])), "Numerical contrast error")
        if not memory:
            require(abs(contrast) < 1e-11, "The cold cancellation failed")
        rows.append(
            dict(id=request["id"], reference="Numerical differential fixture", contrast_mv=y)
        )
        returns = dict(format=RETURNS, parent=r["plan_id"], readings=rows.copy())
        if generate:
            doc = run(**trial, previous=doc, returns=returns)
        else:
            doc = record["acquisitions"][len(rows) - 1]["decision"]
        r = check(**trial, document=doc, returns=returns)
        acquisitions.append(
            dict(final_arm_mv=[str(round(v, 9)) for v in volts], returns=returns, decision=doc)
        )
    profile = trial["base"]["result"]["verified_profile_ma"]
    require(profile == initial["result"]["profile_ma"], "Different revision")
    limit = float(F(trial["spec"]["claim"]["limit"]))
    peak = max(simulate(rail, profile, memory))
    unsafe = peak > limit
    verified = r["status"] == "verified"
    if verified:
        require(r["verified_profile_ma"] == profile, "The checked schedule must remain fixed")
        require(
            peak <= float(F(r["peak_bound_mv"])) + 1e-8, "Admitted device exceeds the voltage bound"
        )
    if not memory:
        require(
            not unsafe and (verified or initial["result"]["status"] == "insufficient_menu"),
            "The reference was not served",
        )
    stats = dict(
        schedules=1,
        contrasts=len(rows),
        arms=3 * len(rows),
        credits=r["spent"],
        unsafe=int(unsafe),
        verified=int(verified),
        false_release=int(verified and unsafe),
        withheld_good=int(not verified and not unsafe),
    )
    stats["terminal_" + r["status"]] = 1
    return stats, dict(
        acquisitions=acquisitions,
        terminal=r["status"],
        peak_mv=str(round(peak, 9)),
        above_limit=unsafe,
    )


def score(orders, path, *, create=False):
    data = read(orders)
    require(sha(data) == ORDERS, "The plan must be fixed before simulating a response")
    saved = None if create else read(path)
    totals = {k: Counter() for k in ("cold", "delayed")}
    records = {}
    for key, trial in cases():
        initial = data["records"][key]
        if trial is None:
            require(initial is None, "Unexpected cold qualification")
            continue
        check(**trial, document=initial)
        pair = {}
        for name, stats in totals.items():
            counts, row = entry(
                key, trial, initial, name, None if create else saved["records"][key][name]
            )
            pair[name] = row
            stats.update(counts)
        records[key] = pair
        if create:
            print(key, *(z["terminal"] for z in pair.values()), flush=True)
    require(len(records) == 61 and sha(read(orders)) == ORDERS, "Incomplete run or changed orders")
    result = plain(
        dict(
            format="fork.carryover-score/1",
            orders=ORDERS,
            totals={name: dict(counts) for name, counts in totals.items()},
            records=records,
        )
    )
    if create:
        write(path, result)
    require(read(path) == result, "Reconstructed responses, costs or verdicts differ")
    print("Simulated responses", sha(result), result["totals"], flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orders", type=Path, default=DEST / "orders.json")
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    score(args.orders, args.save or DEST / "score.json", create=args.save is not None)
