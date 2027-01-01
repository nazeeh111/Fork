"""Executable counterexample with a continuous response and finite memory."""

from __future__ import annotations

from fork.io import Q, q, require
from fork.predict import simulate, simulator
from fork.witness import bank


def pad(sequence, width):
    return (Q(0),) * max(0, width - len(sequence)) + tuple(sequence[-width:])


def distance(a, b):
    return max(abs(x - y) for x, y in zip(a, b, strict=True))


def bump(site, prefix):
    """Clipped tent in the shift register. Resting zeros preserve its value."""
    center = tuple(map(q, site["center_ma"]))
    d = distance(center, pad(prefix, len(center)))
    return q(site["height_ohm"]) * max(0, 1 - d / q(site["radius_ma"]))


def predict(models, currents=None):
    """Read a checked report's models. A changed schedule is an extrapolation."""
    t = models["common"]
    pair = dict(format="fork.history-pair/1", **t, lower=models["bank"], adverse=models["bank"])
    x, base, _ = simulate(pair, currents)
    shifted = tuple(
        y + u * bump(models["residual"], x[:i])
        for i, (u, y) in enumerate(zip(x, base, strict=True))
    )
    return x, base, shifted


def build(record, result, slip, *, law=None):
    t = record.task
    # At finite slack the most damaging site realizes the entire peak bound.
    bad = [i for i, row in enumerate(result["rows"]) if row["exposed"]]

    def rank(i):
        amount = result["rows"][i]["upper_ohm"]
        slot = t.slots[i] - 1
        return amount is None, t.cold[slot] + t.xs[slot] * (amount or 0)

    k = max(bad, key=rank)
    high = result["rows"][k]["upper_ohm"]
    target = high if high is not None else t.caps[k] + Q(1, 1000)
    height = target - record.upper[k]
    require(height > 0 and (slip is None or height <= slip), "Invalid residual height")
    width = max(map(len, t.prefixes))
    center = pad(t.prefixes[k], width)
    radii = {distance(center, pad(x, width)) for x in t.prefixes} - {0}
    radius = min([max(center) - record.band, *radii]) / 2
    require(radius > 0, "Cannot separate an inactive prefix")
    tent = dict(center_ma=center, radius_ma=radius, height_ohm=height)
    if law is None:
        law = bank(t.prefixes, record.upper, record.band, record.retention)
    run = simulator(law, record.band)
    active = []
    for i, prefix in enumerate(t.prefixes):
        value = tuple(run((*prefix, Q(0))))[-1]
        require(value == record.upper[i], "Ordered extension misses an anchor")
        active.append(value + bump(tent, prefix))
    require(all(lo <= active[i] <= hi for i, lo, hi in record.boxes), "Breach contradicts evidence")
    data = dict(
        breach_slot=t.slots[k],
        bank=law,
        residual=tent,
        common=dict(
            linear_through_ma=record.band, profile_ma=t.xs, cold=t.contact, slot_ns=t.period
        ),
    )
    x, a, b = predict(data)
    require(x == t.xs and max(a) <= t.level < b[t.slots[k] - 1], "No change of verdict")
    require(
        result["peak_upper_mv"] is None or max(b) == result["peak_upper_mv"],
        "Adverse response misses the peak",
    )
    data.update(ordered_mv=a, adverse_mv=b)
    return data
