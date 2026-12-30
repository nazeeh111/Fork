"""Replay piecewise-linear witnesses, short endpoint proofs and common reports.

The verifier does not call the hull, scheduling or discrepancy search. The
single-query sufficiency bound uses one chord at a named historical sample.
"""

from __future__ import annotations

from bisect import bisect_left
from itertools import combinations

from .io import Q, encode, fields, items, plain, q, require, sha
from .shape import PROOF, parse


def inspect_curve(c, paths, end, pad=0):
    knots = {}
    last = Q(-1)
    slope = None
    prior = Q(0)
    for pair in items(paths, 260):
        t, x = map(q, items(pair, 2))
        require(t > last and x >= prior, "Non-monotone response")
        if knots:
            new = (x - prior) / (t - last)
            require(slope is None or new <= slope, "Non-concave response")
            slope = new
        else:
            require(t == x == 0, "Origin missing")
        knots[t] = x
        last, prior = t, x
    require(last == end, "Wrong path endpoint")
    times = sorted(knots)

    def at(t):
        if t in knots:
            return knots[t]
        k = bisect_left(times, t)
        require(0 < k < len(times), "Invalid response time")
        lo, hi = times[k - 1], times[k]
        return ((t - lo) * knots[hi] + (hi - t) * knots[lo]) / (hi - lo)

    for r in c.readings:
        require(abs(at(r.t) - r.v) <= r.e + pad, "Historic report outside the allowed error")
    return at, times


def reject(c, doc):
    fields(doc, ("radius", "conflict", "recovered"))
    entries = {r.t: r for r in c.readings}
    idx = tuple(map(q, items(doc["conflict"], 3)))
    require(
        len(idx) >= 2 and list(idx) == sorted(set(idx)) and set(idx) <= set(entries),
        "Invalid contradictory subset",
    )
    correction = q(doc["radius"])
    require(correction > 0, "No strict discrepancy")
    a, b = entries[idx[0]], entries[idx[1]]
    first = a.lo - (correction if a.t else 0)
    second = b.hi + correction
    if len(idx) == 2:
        require(first == second, "Non-sharp order bound")
    else:
        d = entries[idx[2]]
        require(
            first * (d.t - b.t) + (d.lo - correction) * (b.t - a.t) == second * (d.t - a.t),
            "Non-sharp chord contradiction",
        )
    inspect_curve(c, doc["recovered"], c.readings[-1].t, correction)
    return dict(
        status="inconsistent",
        minimum_additional_error=correction,
        conflicting_indices=idx,
        plan=dict(status="review_evidence"),
        scope="The relaxed curve proves the least common absolute increase in measured error. It is not an accepted correction.",
    )


def endpoint(c, doc):
    """Validate both attainable extremes and every cheaper support."""
    data = c.readings
    light, _ = inspect_curve(c, doc["light"], c.end)
    heavy, _ = inspect_curve(c, doc["heavy"], c.end)
    a, b = light(c.end), heavy(c.end)
    require(a <= b and any(r.lo == a for r in data), "Missing sharp lower witness")
    possible = []
    hi_hit = False
    for i, j in combinations(data, 2):
        d = (c.end - i.t) * j.hi - (c.end - j.t) * i.lo
        if b * (j.t - i.t) == d:
            hi_hit = True
        if d <= (c.ceiling - c.error) * (j.t - i.t):
            times = [r.t for r in (i, j) if r.t]
            possible.append((i.price + j.price, len(times), times))
    require(hi_hit, "Missing sharp upper chord")
    if b + c.error <= c.ceiling:
        status = "verified"
    elif a - c.error > c.ceiling:
        status = "falsified"
        possible = [
            (r.price, 1, [r.t]) if r.t else (0, 0, []) for r in data if r.lo > c.ceiling + c.error
        ]
    else:
        status = "ambiguous"
    subset = None
    if possible:
        price, count, indices = min(possible)
        subset = dict(cost=price, count=count, times=indices)
    require((status == "ambiguous") == (subset is None), "Missing proof subset")
    return dict(
        status=status,
        intrinsic=[a, b],
        recorded=[a - c.error, b + c.error],
        sufficient_history=subset,
        historical_cost=sum(r.price for r in data),
    )


def pricing(c, doc, extremes):
    p, f = c.limits
    lo, hi = extremes
    if lo > p or f > hi:
        fields(doc, ("light", "heavy"))
        return dict(status="no_test", minimum=0, pass_possible=lo <= p, failure_possible=f <= hi)
    fields(doc, ("light", "heavy", "lower"))
    witness = doc["lower"]
    fields(witness, ("through", "passing", "failing"))
    stop = q(witness["through"])
    start = c.readings[-1].t
    require(start <= stop < c.end, "Invalid end of ambiguous prefix")
    good, first = inspect_curve(c, witness["passing"], c.end)
    bad, second = inspect_curve(c, witness["failing"], c.end)
    require(good(c.end) <= p and bad(c.end) >= f, "Paths do not attain the stated margins")
    # Linear on cells of the union of the two knot lists, so endpoints suffice.
    for point in {start, stop, *first, *second}:
        if start <= point <= stop:
            require(abs(good(point) - bad(point)) <= 2 * c.instrument, "Missing common report")
    expressions = []
    for entry in c.readings:
        # D_t >= F - (N-t)(F-L_i)/(N-t_i) on every failing path.
        root = c.end - (c.end - entry.t) * (f - p - 2 * c.instrument) / (f - entry.lo)
        expressions.append((root, entry.t))
    cut, index = min(expressions)
    after = sorted((a.cost, a.time) for a in c.menu if a.allowed and a.time > cut)
    if not after:
        require(
            all(a.time <= stop for a in c.menu if a.allowed),
            "Missing attack on one allowed reading",
        )
        return dict(
            status="indistinguishable", minimum="infinite", strictly_after=cut, chord_origin=index
        )
    fee, when = after[0]
    require(
        all(a.time <= stop for a in c.menu if a.allowed and a.cost < fee),
        "Missing lower bound for cheaper actions",
    )
    r = next(r for r in c.readings if r.t == index)
    floor = (f * (when - index) + r.lo * (c.end - when)) / (c.end - index)
    require(floor > p + 2 * c.instrument, "Separation not strict")
    return dict(
        status="request" if fee <= c.budget else "over_budget",
        minimum=fee,
        at=when if fee <= c.budget else None,
        first_optimal_at=when,
        strictly_after=cut,
        chord_origin=index,
        pass_report_upper=p + c.instrument,
        failure_report_lower=floor - c.instrument,
        adaptive_lower=fee,
        unit="credits",
    )


def evaluate(spec, proof):
    c = parse(spec)
    if "conflict" in proof:
        return plain(reject(c, proof))
    decision = endpoint(c, proof)
    decision["plan"] = pricing(c, proof, decision["intrinsic"])
    return plain(
        dict(
            **decision,
            unit=spec["unit"],
            limit=c.ceiling,
            scope="Nondecreasing concave response starting at zero. Box errors, no prior. The price separates two clear margin classes. The recorded interval alone decides the original threshold. No actuation.",
        )
    )


def certify(spec, proof):
    d = plain(proof)
    return dict(format=PROOF, question=sha(spec), proof=d, result=evaluate(spec, d))


def check(spec, doc):
    fields(doc, ("format", "question", "proof", "result"))
    require(doc["format"] == PROOF and doc["question"] == sha(spec), "Changed history or claim")
    r = evaluate(spec, doc["proof"])
    require(encode(r) == encode(doc["result"]), "Different sharp interval or price")
    return r
