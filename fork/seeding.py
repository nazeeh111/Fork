"""Equal-size starting supports for resonator search. No proof depends on the choice."""

from __future__ import annotations

from math import isqrt
from random import Random

from .io import Q, q, require


def estimate(model, group, frequencies):
    """Isolated parallel-resonator identity. Nearby modes can bias it."""
    # Take the narrowest interval on each channel. The proof sees every one.
    obs = {}
    for i, y, e in model.evidence:
        if i not in obs or e < obs[i][1]:
            obs[i] = (y, e)
    out = {}
    for i, (f, _) in enumerate(frequencies):
        re, _ = obs.get(2 * i, (0, 0))
        im, err = obs.get(2 * i + 1, (0, 0))
        if re > 0 and abs(im) > err:
            t = im / (group.quality * re)
            root = Q(isqrt(int((t * t + 4) * 10**24)), 10**12)
            value = f * (t + root) / 2
            if group.lo < value < group.hi:
                out[f] = Q(format(float(value), ".12g"))
    return out


def seed(oracle, model, plant, rule, random_state):
    require(
        rule in ("geometric", "workload", "uniform", "phase"),
        "Use geometric, workload, phase or uniform",
    )
    require(
        type(random_state) is int and 0 <= random_state <= 2**32 - 1,
        "Expected a 32-bit nonnegative seed",
    )
    if rule == "geometric" or plant["kind"] != "impedance":
        return
    rng = Random(random_state)
    tones = [
        (q(f), abs(model.claim[2 * i]) + abs(model.claim[2 * i + 1]))
        for i, (_, f) in enumerate(sorted(plant["tones_hz"].items()))
    ]
    for g, base in oracle.sites.items():
        if g.mode != "RLC" or len(base) < 3:
            continue
        sites = {g.lo, g.hi}
        if rule == "uniform":
            for _ in range(2 * len(base)):
                if len(sites) == len(base):
                    break
                sites.add(g.lo + (g.hi - g.lo) * Q(rng.randrange(1, 10**12), 10**12))
        else:
            offsets = estimate(model, g, tones) if rule == "phase" else {}
            for freq, weight in sorted(tones, key=lambda row: (-row[1], row[0])):
                if len(sites) == len(base):
                    break
                if weight and g.lo < freq < g.hi:
                    proposal = offsets.get(freq, freq)
                    sites.add(proposal if g.lo < proposal < g.hi else freq)
        if sites == {g.lo, g.hi}:
            continue
        # Retain the original columns farthest from the proposed frequencies
        # in log distance. Use ratios for reproducible comparisons.
        while len(sites) < len(base):

            def score(t, chosen=sites):
                return min(max(t / z, z / t) for z in chosen), -t

            sites.add(max(base - sites, key=score))
        require(len(sites) == len(base), "Initial grid changed size")
        oracle.sites[g] = sites
