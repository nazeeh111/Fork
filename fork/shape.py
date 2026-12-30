"""Sharp prefix decisions and prices for increasing concave response histories.

Units are carried by the signed contract. The model includes every continuous
piecewise-linear saturating process, and every positive relaxation. A result
about this class does not identify an RC realization or prove hardware safety.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, pairwise

from .io import Q, fields, items, natural, q, require, words

FORMAT = "fork.shape/1"
PROOF = "fork.shape-certificate/1"


@dataclass(frozen=True)
class Reading:
    t: Q
    v: Q
    e: Q
    price: int = 0

    @property
    def lo(self):
        return self.v - self.e

    @property
    def hi(self):
        return self.v + self.e


ORIGIN = Reading(Q(0), Q(0), Q(0))


@dataclass(frozen=True)
class Request:
    time: Q
    cost: int
    allowed: bool


@dataclass(frozen=True)
class State:
    readings: tuple[Reading, ...]
    end: Q
    ceiling: Q
    error: Q
    guard: Q
    instrument: Q
    menu: tuple[Request, ...]
    budget: int

    @property
    def limits(self):
        return self.ceiling - self.guard + self.error, self.ceiling + self.guard - self.error


def parse(doc):
    fields(
        doc,
        (
            "format",
            "reference",
            "source",
            "unit",
            "condition",
            "history",
            "horizon",
            "limit",
            "target_error",
            "guard",
            "instrument_error",
            "actions",
            "budget",
        ),
        ("approval",),
    )
    require(doc["format"] == FORMAT, "Unknown shape specification")
    for k in ("reference", "unit", "condition"):
        words(doc[k])
    if doc["source"] == "permissioned":
        from .ingest import attestation

        require("approval" in doc, "Need recorded permission and calibration")
        attestation(doc["approval"])
    else:
        require(
            doc["source"] in ("synthetic", "archive") and "approval" not in doc,
            "Missing provenance",
        )
    r = [ORIGIN]
    for row in items(doc["history"], 256):
        fields(row, ("at", "value", "error", "cost"))
        t, v, e = q(row["at"]), q(row["value"]), q(row["error"])
        require(t > r[-1].t and e >= 0, "Expected increasing sample indices and nonnegative errors")
        r.append(Reading(t, v, e, natural(row["cost"], zero=True)))
    end = q(doc["horizon"])
    eps, guard, instrument = map(q, (doc["target_error"], doc["guard"], doc["instrument_error"]))
    require(
        end > r[-1].t and guard > eps >= 0 and instrument >= r[-1].e,
        "Check horizon, guard and uniform future radius",
    )
    menu = []
    for raw in items(doc["actions"], 256, allow_empty=True):
        fields(raw, ("at", "permitted", "cost", "reason"))
        words(raw["reason"])
        t = q(raw["at"])
        require(
            type(raw["permitted"]) is bool and r[-1].t < t < end,
            "Use future observations before the target",
        )
        menu.append(Request(t, natural(raw["cost"]), raw["permitted"]))
    require(len({a.time for a in menu}) == len(menu), "Duplicate future sample index")
    return State(
        tuple(r),
        end,
        q(doc["limit"]),
        eps,
        guard,
        instrument,
        tuple(sorted(menu, key=lambda a: a.time)),
        natural(doc["budget"], zero=True),
    )


def chord(a, b, t):
    return a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0])


def hull(data, extra=()):
    """Least increasing concave majorant of lower observations and required knots."""
    stack = []
    for t, x in [*((r.t, r.lo) for r in data), *extra]:
        level = max(x, stack[-1][1]) if stack else x
        while len(stack) >= 2:
            a, b = stack[-2:]
            if (b[1] - a[1]) * (t - b[0]) > (level - b[1]) * (b[0] - a[0]):
                break
            stack.pop()
        stack.append((t, level))
    return stack


def sample(poly, t):
    if t == 0:
        return Q(0)
    for a, b in pairwise(poly):
        if a[0] < t <= b[0]:
            return chord(a, b, t)
    raise ValueError("Outside represented domain")


def incompatible(data):
    shape = hull(data)
    return any(sample(shape, r.t) > r.hi for r in data)


def extrapolate(a, b, end):
    return a.lo + (end - a.t) * (b.hi - a.lo) / (b.t - a.t)


def extremes(data, end):
    lower = max(r.lo for r in data)
    upper = min(extrapolate(a, b, end) for a, b in combinations(data, 2))
    return lower, upper


def threshold(lower, upper, limit, error):
    if lower - error > limit:
        return "falsified"
    if upper + error <= limit:
        return "verified"
    return "ambiguous"


def best_support(c, status):
    """Minimum summed historic price of a sufficient subset. No future discount."""
    r = c.readings
    candidates = []
    if status == "verified":
        for a, b in combinations(r, 2):
            if extrapolate(a, b, c.end) + c.error <= c.ceiling:
                candidates.append(tuple(i for i in (a, b) if i.t))
    elif status == "falsified":
        candidates = [(a,) if a.t else () for a in r if a.lo - c.error > c.ceiling]
    if not candidates:
        return None
    cost, _, out = min((sum(i.price for i in t), len(t), [i.t for i in t]) for t in candidates)
    return dict(count=len(out), cost=cost, times=out)


def correction(data):
    """Exact smallest common absolute expansion of all historical error bars."""
    best = Q(0)
    cause = []
    for i, j in combinations(data, 2):
        v = (i.lo - j.hi) / (1 + int(bool(i.t)))
        if v > best:
            best, cause = v, [i.t, j.t]
    # Each lower chord must fit beneath its intermediate upper bound.
    # A zero-time reference cannot move. Coefficients are nonnegative.
    for i, j, k in combinations(data, 3):
        nom = (k.t - j.t) * i.lo + (j.t - i.t) * k.lo - (k.t - i.t) * j.hi
        den = (k.t - i.t) + (j.t - i.t) + (k.t - j.t) * int(bool(i.t))
        v = nom / den
        if v > best:
            best, cause = v, [i.t, j.t, k.t]
    return best, cause


def failure_curve(c):
    """Earliest time after which a single report excludes simultaneous margins."""
    p, f = c.limits
    return min(
        (r.t + (p + 2 * c.instrument - r.lo) * (c.end - r.t) / (f - r.lo), r.t) for r in c.readings
    )


def opposition(c, last):
    """One shared continuous transcript against all cheaper observation times."""
    p, f = c.limits
    history = c.readings
    bad = hull(history, ((c.end, f),))
    if last == history[-1].t:
        good = hull(history, ((c.end, p),))
    else:
        hit = min(p, sample(bad, last))
        good = hull(history, ((last, hit), (c.end, hit)))
    return dict(through=last, passing=good, failing=bad)


def propose(c):
    if incompatible(c.readings):
        radius, cause = correction(c.readings)
        corrected = tuple(Reading(r.t, r.v, r.e + (radius if r.t else 0)) for r in c.readings)
        return dict(conflict=cause, radius=radius, recovered=hull(corrected))
    lo, hi = extremes(c.readings, c.end)
    proof = dict(light=hull(c.readings, ((c.end, lo),)), heavy=hull(c.readings, ((c.end, hi),)))
    p, f = c.limits
    if lo <= p and f <= hi:
        turn, _ = failure_curve(c)
        affordable = [a for a in c.menu if a.allowed]
        cost = min((a.cost for a in affordable if a.time > turn), default=None)
        before = max(
            (a.time for a in affordable if cost is None or a.cost < cost), default=c.readings[-1].t
        )
        proof["lower"] = opposition(c, before)
    return proof


def solve(spec):
    from .shape_check import certify

    return certify(spec, propose(parse(spec)))
