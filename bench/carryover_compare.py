"""Compare frozen carryover prices with a separate interval calculation."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from fork.io import read, require, sha, write

from .carryover_controls import reference
from .carryover_orders import DEST, PROBES

ORDERS = "1f07fceaadf0ccfc076e064053bcaeb577adc412bb0e372de3a43dc3f3dfe741"


def compare(data, save=None):
    probes = read(PROBES)
    require(
        sha(data) == ORDERS and sha(probes) == data["probes"], "Check the recorded contrast inputs"
    )
    records = {}
    counts = Counter()
    stats = {}
    for key, doc in data["records"].items():
        if doc is None:
            continue
        z = doc["result"]
        controls = reference(probes, z)
        records[key] = controls
        other = controls["mixtures"]
        counts["sets"] += controls["sets"]
        counts["undetermined"] += controls["undetermined"]
        if other["status"] == "unresolved":
            counts["unresolved"] += 1
        else:
            status = {
                "insufficient_menu": "insufficient_menu",
                "over_budget": "over_budget",
                "request": "available",
                "verified": "available",
            }.get(z["status"])
            require(
                other["status"] == status and z["minimum_cost"] == other.get("cost"),
                "Different price on " + key,
            )
            counts["agreed"] += 1
        for name in ("midpoint", "one_mode", "single", "mixtures"):
            v = controls[name]
            stats.setdefault(name, Counter())[v["status"]] += 1
            if v["status"] == "available":
                stats[name]["cost"] += v["cost"]
                stats[name]["sufficient"] += int(v["covers_mixtures"] is True)
                stats[name]["insufficient"] += int(v["covers_mixtures"] is False)
                stats[name]["undetermined"] += int(v["covers_mixtures"] is None)
        if save:
            print(key, z["minimum_cost"], other, flush=True)
    result = dict(
        format="fork.carryover-controls/1",
        orders=ORDERS,
        records=records,
        crosscheck=dict(counts),
        totals={k: dict(v) for k, v in stats.items()},
    )
    if save:
        write(save, result)
    require(read(save or DEST / "controls.json") == result, "Independent controls changed")
    print("Controls", sha(result), dict(counts), result["totals"], flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orders", type=Path, default=DEST / "orders.json")
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    compare(read(args.orders), args.save)
