"""Two executable responses for a missed cross-device difference at slot 11.

Only the command history can drive a device. Jobs represent distinct replicas
fixed before the trial. Neither executable inspects the future input suffix.
"""

from __future__ import annotations

import argparse
from fractions import Fraction as F
from pathlib import Path

from extensions.order_margin.witness import bump, distance, pad
from fork.io import encode, plain, require, sha, write
from fork.predict import key, simulate, simulator
from fork.witness import bank

from .calculate import HERE, data, load, lower
from .transfer import assemble, fails, plan, quote

A = "C-3-2"
B = "C-4-2"
READ = F(10)
ERR = F(3, 1000)
BAND = F(10)
D = F(50, 1000)
S = F(2, 1000)


def pair(model, unit, currents=None):
    """Compare the two admissible laws on another sequence of held currents."""
    p = model["devices"][unit]
    raw = dict(
        format="fork.history-pair/1",
        lower=model["base"],
        adverse=model["base"],
        cold=p["cold"],
        profile_ma=p["load_ma"],
        linear_through_ma=model["band_ma"],
    )
    x, first, _ = simulate(raw, currents)
    second = tuple(
        v + u * bump(p["residual"], x[:i]) for i, (u, v) in enumerate(zip(x, first, strict=True))
    )
    return first, second


def responses(model, unit, prefix):
    g = simulator(model["base"], BAND)
    first = tuple(g((*prefix, F(0))))[-1]
    return first, first + bump(model["devices"][unit]["residual"], prefix)


def build():
    trials, _ = data()
    records = load("results/carryover/orders.json")["records"]
    groups = assemble()
    old = quote(groups, D, F(0), audit=True)
    new = quote(groups, D, S, audit=True)
    changed = set(map(tuple, new["matched_slots"])) - set(map(tuple, old["matched_slots"]))
    require(
        changed == {(B, 11)} and len(new["matched_slots"]) == len(old["matched_slots"]) + 1,
        "A different purchase has become necessary",
    )
    bad = fails(groups, D, S)
    require(
        len(bad) == 1 and bad[0]["job"] == B and bad[0]["slot"] == 11, "Different transfer failure"
    )
    target = bad[0]
    signal = target["history_ma"]
    require(signal == (F(25),) * 10, "The distinguishing prefix changed")
    members = sorted(k for k in trials if k.startswith("C-"))
    anchors = {h.prefix for h in groups if h.group == "C"}
    old_boxes = [(k, key(p), a, b) for k in members for p, a, b in trials[k].obs]
    anchors.update(p for _, p, _, _ in old_boxes)
    levels = {p: min(b for _, u, _, b in old_boxes if lower(p, u)) for p in sorted(anchors)}
    require(levels[signal] == F("0.0003"), "Different common ordered endpoint")
    common = bank(tuple(levels), tuple(levels.values()), BAND, (F(1, 10), F(9, 10)))
    horizon = max(map(len, anchors))
    center = pad(signal, horizon)
    radius = (
        min(
            [
                max(center) - BAND,
                *(distance(center, pad(p, horizon)) for p in anchors if p != signal),
            ]
        )
        / 2
    )
    require(radius > 0, "Overlap at the center")
    devices = {}
    for unit in members:
        peak = target["alternative_ohm"] - (S if unit != B else 0)
        h = peak - levels[signal]
        require(0 <= h <= D, "Excessive residual")
        devices[unit] = dict(
            cold=records[unit]["result"]["cold_contact"],
            load_ma=trials[unit].profile,
            residual=dict(center_ma=center, radius_ma=radius, height_ohm=h),
        )
    model = dict(
        format="fork.replica-pair/1",
        scope="Hypothetical final mean drops at the supplied cold contacts. Simulated replicas only.",
        band_ma=BAND,
        slot_ns=200000,
        base=common,
        devices=devices,
        d_mohm=1000 * D,
        s_mohm=1000 * S,
        preceding_profile_ma=signal,
        slack_limit_mv=17,
    )
    increments = [x["residual"]["height_ohm"] for x in devices.values()]
    require(max(increments) - min(increments) <= S, "Outside the cross-device contract")
    for k, p, a, b in old_boxes:
        require(
            all(a <= v <= b for v in responses(model, k, p)), "A paid contrast excludes an opponent"
        )
    # Network C has an explicit executable bank. On every other network,
    # use the identical pooled maximum in the two scenarios.
    readings = []
    for h in groups:
        _, choices = plan(h, D, F(0))
        for j in choices:
            info = next(x for x in h.members if x.job == j)
            if h.group == "C":
                y1, y2 = responses(model, j, h.prefix)
                require(y1 == h.common, "The bank misses a planned site")
            else:
                y1 = y2 = h.common
            observed = y1 * READ + ERR
            require(
                abs(y2 * READ - observed) <= ERR, "Old shared quote already separates the scenarios"
            )
            readings.append(
                dict(
                    job=j,
                    slot=info.slot,
                    contrast_mv=observed,
                    ordered_mv=READ * y1,
                    alternative_mv=READ * y2,
                )
            )
    require(
        sorted((r["job"], r["slot"]) for r in readings) == sorted(map(tuple, old["matched_slots"])),
        "Wrong shared transcript",
    )
    trajectories = {}
    for member in members:
        x, y = pair(model, member)
        require(max(x) <= 17 and (max(y) > 17) == (member == B), "Incorrect adverse classification")
        trajectories[member] = dict(ordered_mv=x, alternative_mv=y)
    require(
        trajectories[B]["alternative_mv"][10] == target["adverse_mean_mv"], "Cold contact mismatch"
    )
    m, n = responses(model, B, signal)
    require(READ * m + ERR < READ * n - ERR, "Probe intervals overlap")
    model.update(
        trajectories=trajectories,
        paid_boxes_c=len(old_boxes) - len(members),
        hypothetical_shared_script=readings,
        extra_match=dict(
            job=B,
            slot=11,
            current_ma=READ,
            whole_contrast_error_mv=ERR,
            ordered_interval_mv=[m * READ - ERR, m * READ + ERR],
            alternative_interval_mv=[n * READ - ERR, n * READ + ERR],
        ),
    )
    return plain(model)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    model = build()
    if args.out:
        write(args.out, model)
    else:
        require(encode(model) == (HERE / "pair.json").read_bytes(), "Changed counterexample")
    x, y = pair(model, B)
    print(len(model["hypothetical_shared_script"]), "indistinguishable proposed contrasts")
    print(model["paid_boxes_c"], "original C contrasts verified")
    print(B, "slot 11", float(x[10]), float(y[10]), "mV")
    print("Additional experiment", model["extra_match"])
    print("Digest", sha(model))
