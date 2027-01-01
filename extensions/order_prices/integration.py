"""Assemble the archived job set from independently checked Fork receipts."""

from __future__ import annotations

from collections import defaultdict

from extensions.order_margin.study import records
from fork.io import read, require

from .calculate import HERE
from .panel import assess


def run():
    pool = defaultdict(dict)
    for k, _, record in records():
        if record is not None:
            pool[k[0]][k] = record
    require(len(pool) == 6 and sum(map(len, pool.values())) == 29, "Wrong pool")
    fixed = read(HERE / "transfers.json")["counts"]
    for d in ("10", "50", "unlimited"):
        for s in ("0", "1", "2", "10", "unlimited"):
            total = 0
            for k, group in pool.items():
                z = assess(
                    group,
                    basis="Simulated network " + k,
                    costs=dict.fromkeys(group, 1),
                    slack_mohm=d,
                    spread_mohm=s,
                    budget=1000,
                )
                require(
                    z["required_reference_spread_mohm"] == 0
                    and z["status"] in ("retained", "needs_evidence"),
                    "Unexpected service result",
                )
                require(z["contrasts"] == z["minimum_cost"], "Wrong units")
                total += z["minimum_cost"]
            require(total == fixed[d]["bills"][s], "Portfolio API and archive calculation differ")
            print("Residual", d, "spread", s, "contrasts", total, flush=True)


if __name__ == "__main__":
    run()
