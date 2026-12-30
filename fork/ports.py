"""One-port adapter. Real and imaginary channels in milliohms, time via f in Hz."""

from __future__ import annotations

from .io import Q, fields, items, label, q, require
from .model import Group, linear
from .poly import ratio


def atom(mode, f, quality):
    """Return (real, imaginary). A basis element has unit weight in mΩ."""
    z = ratio([0])
    if mode == "R":
        return ratio([1]), z
    if mode == "L":
        return z, ratio([f / 1000])
    if mode == "C":
        return z, ratio([-1 / f])
    if mode in ("RC", "RL"):
        d = [f * f, 0, 1]
        if mode == "RC":
            return ratio([0, 0, 1], d), ratio([0, -f], d)
        return ratio([f * f], d), ratio([0, f], d)
    # Z/R=1/(1+jQ(f/u-u/f)) for a parallel RLC mode with frequency u.
    require(mode == "RLC" and quality > 0, "Use R, L, C, RC, RL or RLC")
    s = quality * quality
    d = [s * f**4, 0, (1 - 2 * s) * f * f, 0, s]
    return ratio([0, 0, f * f], d), ratio([0, -quality * f**3, 0, quality * f], d)


def impedance(plant, claim):
    fields(plant, ("kind", "tones_hz", "blocks", "load_rms_A"), ("series_mohm",))
    tones = plant["tones_hz"]
    require(type(tones) is dict and 1 <= len(tones) <= 50, "Expected named positive frequencies")
    hz = {label(k): q(v) for k, v in sorted(tones.items())}
    require(
        min(hz.values()) > 0 and len(set(hz.values())) == len(hz),
        "Frequencies must be positive and distinct",
    )
    ch = tuple(k + "." + p for k in hz for p in ("re", "im"))
    groups = []
    for raw in items(plant["blocks"], 24):
        mode = raw["mode"]
        fields(
            raw,
            ("id", "mode", "cap", "stage")
            + (("pole_hz",) if mode in ("RC", "RL", "RLC") else ())
            + (("Q",) if mode == "RLC" else ()),
        )
        lo, hi = map(q, items(raw.get("pole_hz", [1, 1]), 2))
        require(0 < lo <= hi and mode in ("R", "C", "L", "RC", "RL", "RLC"), "Invalid passive mode")
        quality = q(raw.get("Q", 0))
        kernels = tuple(a for freq in hz.values() for a in atom(mode, freq, quality))
        require(type(raw["stage"]) is int and 0 <= raw["stage"] <= 20, "Use stage numbers 0 to 20")
        groups.append(
            Group(label(raw["id"]), raw["stage"], q(raw["cap"]), lo, hi, kernels, mode, quality)
        )
    load = plant["load_rms_A"]
    require(
        type(load) is dict and load.keys() <= hz.keys() and all(q(x) >= 0 for x in load.values()),
        "Invalid RMS load",
    )
    series = q(plant.get("series_mohm", 0))
    require(series >= 0, "Series resistance cannot be negative")
    if claim["kind"] == "loss":
        fields(claim, ("format", "kind", "limit", "resolution"))
        # Orthogonal rms currents. No phase averaging or cross-term for equal frequencies.
        powers = {k + ".re": q(a) ** 2 for k, a in load.items()}
        weights = tuple(powers.get(k, Q(0)) for k in ch)
        obj = weights, sum(weights) * series, "mW"
    else:
        require(
            series == 0 and not load, "Linear port claims must specify their own weights and offset"
        )
        obj = linear(ch, claim)
    return ch, tuple(groups), obj
