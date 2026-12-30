"""One-read decisions for an unknown pulse. A prior can price informativeness.

Forecasts are not proofs. All verdicts refer only to actual observations with
bounded error. The optional empirical prior includes pulse drops, not labels.
"""

from __future__ import annotations

from dataclasses import dataclass

from .io import Q, require


@dataclass(frozen=True)
class Projection:
    lower: int
    upper_num: int
    upper_den: int

    def verdict(self, limit):
        if self.lower > limit:
            return "falsified"
        return "verified" if self.upper_num <= limit * self.upper_den else "ambiguous"

    def compact(self):
        return [self.lower, self.upper_num, self.upper_den]


def clip(projection, limit):
    return projection.verdict(limit) if projection is not None else "inconsistent"


def single_read(first, e, horizon, at=1, value=0):
    """Exact integer specialization. Units are chosen by the caller."""
    lo = max(0, first - e)
    hi = first + e
    if hi < 0:
        return None
    if at == 1:
        return Projection(lo - e, horizon * hi + e, 1)
    require(1 < at < horizon, "Outside diagnostic window")
    if value + e < lo or value - e > at * hi:
        return None
    den = at * (at - 1)
    rise = value + e
    a = horizon * hi * den
    b = horizon * rise * (at - 1)
    c = at * ((horizon - 1) * rise - (horizon - at) * lo)
    return Projection(max(lo, value - e) - e, min(a, b, c) + den * e, den)


DEFAULT_PENALTY = Q(1, 40)


def select_empirical(first, limit, e, horizon, menu, profiles, *, penalty=DEFAULT_PENALTY):
    """Predict binary certificate yield from independently supplied histories.

    Each profile is a tuple of drops in microvolts, indexed starting at one.
    The minimum denominator is a fixed 5 mV. All eight candidates are observed
    only in historical profiles. The new pulse supplies the first value alone.
    """
    require(
        all(type(v) is int for v in (first, limit, e, horizon)) and e >= 0 and 2 <= horizon <= 256,
        "Use integer microvolts and positive sample indices",
    )
    require(
        menu and all(1 < k < horizon and type(k) is int for k in menu),
        "Unsupported sample schedule",
    )
    require(
        profiles and all(len(p) >= max(menu) and all(type(v) is int for v in p) for p in profiles),
        "Incomplete development profiles",
    )
    opening = clip(single_read(first, e, horizon), limit)
    if opening != "ambiguous":
        return 0, {"0": int(opening != "inconsistent") * len(profiles)}
    pos = max(5000, first)
    hits = {"0": 0}
    for j in menu:
        yes = 0
        for profile in profiles:
            # Use exact integer rescaling for the counterfactual drop ratio.
            unit = max(profile[0], 5000)
            d = single_read(first * unit, e * unit, horizon, j, profile[j - 1] * pos)
            yes += clip(d, limit * unit) in ("verified", "falsified")
        hits[str(j)] = yes

    def merit(j):
        price = 0 if j == 0 else j - 1
        return hits[str(j)] - penalty * price * len(profiles), -price

    return max((0, *menu), key=merit), hits
