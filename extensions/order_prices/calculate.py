"""Quote a portfolio of fixed cold headroom specifications on simulated networks.

Every input is a public derived file in the project or an audit digest.
No instrument connection. The prices are conditional on the declared
sharing contract, which needs evidence before use on real devices.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from bench.history_reference import Replay, dominates
from fork.io import encode, loads, plain, q, require, sha, write
from fork.predict import key as canonical
from fork.retention import difference, exposure, positive_point

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PINS = {
    "extensions/order_prices/transfers.json": "c9211b406c59176dc0ac0ed19b77203f2e448e9b3acc035e033e66183a520560",
    "extensions/order_prices/spread.json": "0c19557dff34c24f0407670dacb39352d301ec110390ad850b9b07e2fe68247b",
    "extensions/order_prices/scope.json": "9e99d468357e3d86060fe984483804c2e424a8499b87842b6a1d40620808768b",
    "extensions/order_prices/prices.json": "ff988815e84ef23cf44f3c9dbca1624b5e8e057d13258ab72270fb3d3c9be23f",
    "extensions/order_prices/pair.json": "e2fe786eb25a9dcb8b699ed29940f01839ccd271c06f09c769c4cfd45132a586",
    "results/carryover/opportunity.json": "78e23aaced20d705031fe2c6502f37d5cb79468b5ffd619cde5f6bb082850398",
    "results/carryover/orders.json": "1f07fceaadf0ccfc076e064053bcaeb577adc412bb0e372de3a43dc3f3dfe741",
    "results/carryover/score.json": "ed9795274098ee7267fc640b0ecac8e2c0f7d32a58e7b49412c0b713598b42e3",
    "research/carryover-probes.json": "0972c996257dcbe78989b214963dce51b637b0be75630099b4929e353d0aa6a9",
    "research/revisit-fixture.json": "5d94b9d359ff69ebd12cb95bf53cdc909b6339d1c1b5cab8ef51c4dc13675a70",
    "extensions/order_margin/study.json": "8b2ea5d04144045dd74bdb907ddfd10f937ab0b864a21d5161a7487595c2095e",
    "extensions/order_margin/replay.json": "fdb0488f26347c68abc9fc601e0b6b1bd7f94e059e84eedfe34db0a35f438d92",
}


def load(name):
    require(name in PINS, "Unlisted input")
    archive = getattr(__loader__, "archive", None)
    if archive:
        with ZipFile(archive) as z:
            raw = z.read(name)
    else:
        path = ROOT / name
        require(path.is_file() and not path.is_symlink(), "Missing pinned study file")
        raw = path.read_bytes()
    require(
        sha256(raw).hexdigest() == PINS[name], "Check the original study and order audit: " + name
    )
    return loads(raw)


def saved(name):
    return load("extensions/order_prices/" + name + ".json")


@lru_cache(maxsize=65536)
def lower(x, y):
    # Check the whole interval by two different polynomial algorithms.
    expected = (
        positive_point(difference(exposure(x, F(10)), exposure(y, F(10))), F(1, 10), F(9, 10))
        is None
    )
    require(expected == dominates(y, x, True), "Order disagreement")
    return expected


def data():
    def rows(name):
        return load("results/carryover/" + name + ".json")["records"]

    orders, results, follow = (rows(k) for k in ("orders", "score", "opportunity"))
    probes = {p["id"]: p for p in load("research/carryover-probes.json")["offers"]}
    fixture = load("research/revisit-fixture.json")
    require(
        fixture["permitted"]
        and fixture["slot_ns"] == 200000
        and fixture["read_ma"] == 10
        and q(fixture["error_mv"]) == F(3, 1000)
        and fixture["budget"] == 15
        and fixture["retention"] == ["0.1", "0.9"],
        "Unexpected fixture",
    )
    study = load("extensions/order_margin/study.json")["cases"]
    require(
        set(study) == {k for k, v in follow.items() if v["ordered"]["terminal"] == "verified"}
        and len(study) == 29,
        "Incomplete cohort",
    )
    trials = {}
    for k in sorted(study):
        t = Replay(orders[k]["result"], results[k]["delayed"], probes, "ordered")
        for row in follow[k]["ordered"]["readings"]:
            t.measured(row)
        require(
            not t.missing() and len(t.seen) == study[k]["matched_spent"], "Original release missing"
        )
        require(
            all(len(p) <= 15 and max(p) <= 35 for p, _ in t.active.values()), "Fixture exceeded"
        )
        trials[k] = t
    return trials, study


def threshold(group, keys, trials):
    """Coalesce exact repeats, then recompute imported bounds and all obligations."""
    require(
        keys and len({k[0] for k in keys}) == 1 and keys[0][0] == group, "One network per group"
    )
    boxes = defaultdict(list)
    sites = defaultdict(list)
    for k in keys:
        t = trials[k]
        for p, lo, hi in t.obs:
            boxes[canonical(p)].append((lo, hi, k))
        for s, (p, b) in t.active.items():
            sites[canonical(p)].append((b, k, int(s[5:])))
    direct = {p: min((hi, k) for _, hi, k in r) for p, r in boxes.items()}
    # Every observed prefix and every target has a finite upper endpoint.
    top = {}
    for p in sorted(set(sites) | set(boxes)):
        anchors = [(hi, k, u) for u, (hi, k) in direct.items() if lower(p, u)]
        require(anchors, "An old order proof cannot be recovered")
        top[p] = min(anchors)
        require(
            top[p][0] >= 0 and all(lo <= top[p][0] <= hi for lo, hi, _ in boxes.get(p, ())),
            "No shared response fits all old readings",
        )
    rows = []
    for p, targets in sites.items():
        cap, job, slot = min(targets)
        high, donor, anchor = top[p]
        require(high <= cap, "An earlier pass failed")
        d = direct[p][0] if p in direct else None
        wall = None if d is not None and d <= cap else 1000 * (cap - high)
        if wall is not None:
            require(wall >= F(3, 5), "A direct repeat cannot guarantee the bound at this precision")
            require("slot-" + str(slot) not in trials[job].seen, "No remaining direct match")
        rows.append(
            dict(
                network=group,
                prefix_ma=p,
                targets=[[k, j] for _, k, j in sorted(targets)],
                binding_job=job,
                slot=slot,
                ordered_upper_ohm=high,
                direct_upper_ohm=d,
                cap_ohm=cap,
                source_job=donor,
                source_prefix_ma=anchor,
                threshold_mohm=wall,
            )
        )
    for k in keys:
        extra = sum(x["threshold_mohm"] is not None and x["binding_job"] == k for x in rows)
        require(extra + len(trials[k].seen) <= 15, "Original per-job unused budget exceeded")
    return rows


def prices(trials):
    isolated = []
    pooled = []
    for k in trials:
        isolated.extend(threshold(k[0], [k], trials))
    for group in "ABCDEF":
        pooled.extend(threshold(group, [k for k in trials if k[0] == group], trials))
    combined = {}
    for row in isolated:
        h = row["threshold_mohm"]
        if h is None:
            continue
        k = (row["network"], row["prefix_ma"])
        combined[k] = min(combined.get(k, h), h)
    merged = sorted(combined.values())
    separate = sorted(r["threshold_mohm"] for r in isolated if r["threshold_mohm"] is not None)
    shared = sorted(r["threshold_mohm"] for r in pooled if r["threshold_mohm"] is not None)
    for r in pooled:
        threshold_value = r["threshold_mohm"]
        if threshold_value is not None:
            require(
                combined[(r["network"], r["prefix_ma"])] <= threshold_value,
                "Merging worsened coverage",
            )
    return isolated, pooled, dict(isolated=separate, merged=merged, pooled=shared)


def price(curve, delta):
    return sum(delta is None or d < delta for d in curve)


def inverse(curve, budget):
    require(type(budget) is int and budget >= 0, "Use a nonnegative integer budget")
    return curve[budget] if budget < len(curve) else None


def replay(rows, trials):
    # Called only AFTER fixing all joint costs. One cached comparison
    # reading per network and history, even when several jobs need it.
    extra = load("extensions/order_margin/replay.json")["data"]
    cases = defaultdict(list)
    for row in rows:
        if row["threshold_mohm"] is None:
            continue
        p = row["prefix_ma"]
        k = row["binding_job"]
        s = "slot-" + str(row["slot"])
        require(canonical(trials[k].active[s][0]) == p, "Wrong comparison history")
        y = q(extra[k]["reused_mv"][s])
        for job, j in row["targets"]:
            tag = "slot-" + str(j)
            if tag in extra[job]["reused_mv"]:
                require(
                    q(extra[job]["reused_mv"][tag]) == y, "Different outcomes on a common prefix"
                )
        require((y + F(3, 1000)) / 10 <= row["cap_ohm"], "Archived extra measurement insufficient")
        cases[row["network"]].append([k, s, y])
    return dict(cases)


def run():
    scope = saved("scope")
    trials, earlier = data()
    individual, pooled, curves = prices(trials)
    rows = {}
    for z in scope["levels_mohm"]:
        delta = None if z == "unlimited" else q(z)
        for k in trials:
            selected = [
                x["slot"]
                for x in individual
                if x["binding_job"] == k
                and x["threshold_mohm"] is not None
                and (delta is None or x["threshold_mohm"] < delta)
            ]
            require(
                sorted(selected) == earlier[k]["scenarios"][z]["necessary_matches"],
                "The isolated price failed to reproduce",
            )
        rows[z] = {m: price(c, delta) for m, c in curves.items()}
    for c in curves.values():
        for d in set(c):
            bigger = min((v for v in c if v > d), default=d + 1)
            require(
                price(c, d) == sum(p < d for p in c)
                and price(c, (d + bigger) / 2) == sum(p <= d for p in c),
                "Breakpoint equality lost",
            )
        for i, d in enumerate(c):
            require(
                inverse(c, i) == d and price(c, d) <= i and sum(p <= d for p in c) > i,
                "Bad inverse budget",
            )
    thresholds = {
        str(n): {m: inverse(c, n) for m, c in curves.items()} for n in scope["budget_examples"]
    }
    purchases = replay(pooled, trials)
    require(sum(map(len, purchases.values())) == len(curves["pooled"]), "Unmatched reading count")
    return plain(
        dict(
            format="fork.workload-prices/1",
            scope=sha(scope),
            original_jobs=len(trials),
            original_matched=sum(len(t.seen) for t in trials.values()),
            costs=rows,
            capacities_mohm=thresholds,
            curves_mohm=curves,
            pooled=pooled,
            archived=purchases,
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    result = run()
    if a.out:
        write(a.out, result)
    else:
        require(encode(result) == (HERE / "prices.json").read_bytes(), "Recomputed prices differ")
    print("Cost by mΩ", result["costs"])
    print("Capacity by budget", result["capacities_mohm"])
    print("Order evaluations", lower.cache_info(), "digest", sha(result))
