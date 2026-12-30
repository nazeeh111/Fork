"""Replan when a coarse ADC defeats a previously certified margin filter.

A failed compilation says nothing about other readouts. Accept a later minimum
only with two opposing, explicit networks that share *integer* codes throughout
the previous clock prefix. The search cap can leave an honest latency bracket.
"""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

from .clocked import FORMAT as CLOCK
from .clocked import check_clock, replay
from .fixed import check_fixed, compile_clock
from .io import Q, encode, fields, items, natural, plain, q, require, sha
from .model import dot, response
from .proof import point
from .step import Step
from .stream import UNIT, enclose, problem

FORMAT = "fork.digital/1"


def quantized(c, stop, quantum, ranges=None):
    """Eliminate a real-valued code in each box. Branch on integer support later."""
    ticks = list(range(2, stop + 1))
    p = problem(c, 1, ticks)
    tol = q(c.spec["pilot_error_mv"]) + quantum / 2
    rows = list(p.rows)
    rhs = list(p.rhs[:6]) + [2 * tol] * (2 * len(ticks))
    for j, (a, b) in (ranges or {}).items():
        for k in (j - 1, j - 1 + p.n):
            for sign, edge in ((1, a), (-1, b)):
                rows.append(tuple(Q(sign if i == k else 0) for i in range(2 * p.n)))
                rhs.append(sign * (c.rest - quantum * edge) + tol)
    return replace(p, rows=tuple(rows), rhs=tuple(rhs))


def feasible_codes(c, quantum, top, knots):
    err = q(c.spec["pilot_error_mv"]) + quantum / 2
    return [
        (
            max(0, ((c.rest - low - err) / quantum).__ceil__()),
            min(top, ((c.rest - high + err) / quantum).__floor__()),
        )
        for low, high in knots
    ]


def from_continuous(c, lower, stop):
    n = lower["scale"]
    require(n * stop <= lower["through"], "Outside the proved continuous interval")
    u, v = enclose(lower["passing"], stop * n)
    x, y = enclose(lower["failing"], stop * n)
    return [
        (Q(min(u[j * n], x[j * n]), UNIT), Q(max(v[j * n], y[j * n]), UNIT))
        for j in range(2, stop + 1)
    ]


def from_pair(p, w):
    point(p, w)
    a, b = (response(p.groups, p.n, network) for network in w)
    return [(min(x, y), max(x, y)) for x, y in zip(a[1:-1], b[1:-1], strict=True)]


def check_digital(spec, source, doc, raw, *, quantum_uv, full_scale_uv):
    """No optimizer, lattice search or interpolation routine on the checking path."""
    fields(doc, ("format", "source", "clock", "integer", "lower", "result"))
    require(doc["format"] == FORMAT and doc["source"] == sha(source), "Different parent")
    parent = check_clock(spec, source)
    c = Step(spec)
    identity = check_fixed(spec, doc["clock"], doc["integer"], raw)
    k = identity["kernel"]
    require(
        natural(quantum_uv) == k["quantum_uv"]
        and natural(full_scale_uv) == identity["full_scale_uv"],
        "Wrong ADC pin",
    )
    quantum = Q(quantum_uv, 1000)
    lower = doc["lower"]
    fields(lower, ("codes", "witness"))
    codes = items(lower["codes"], 32, allow_empty=True)
    stop = len(codes) + 1
    require(stop < c.n, "Endpoint inside monitoring schedule")
    if lower["witness"] is None:
        knots = from_continuous(c, source["proof"]["continuous"], stop)
    else:
        require(stop >= 2, "No paired samples")
        knots = from_pair(quantized(c, stop, quantum), lower["witness"])
    intervals = feasible_codes(c, quantum, k["max_code"], knots)
    require(
        len(codes) == len(intervals)
        and all(
            type(v) is int and lo <= v <= hi for v, (lo, hi) in zip(codes, intervals, strict=True)
        ),
        "No common integer transcript",
    )
    tick = max(identity["signals"]["ticks"])
    require(tick > stop, "Conflicting clock and code certificates")
    result = dict(
        earliest_tick_lower=stop + 1,
        by_tick=tick,
        exact=stop + 1 == tick,
        nominal_tick=parent["by_tick"],
        ticks=identity["signals"]["ticks"],
        quantum_uv=quantum_uv,
        scope="Fixed pilot and reference. Integer reports may have half a step of additional error and must stay in range. Only separation of the stated margin classes is priced.",
    )
    require(encode(doc["result"]) == encode(result), "Digital claim changed")
    return result


def integers(choices):
    return [(a + b) // 2 for a, b in choices]


def search(spec, source, *, quantum_uv=1000, full_scale_uv=5_000_000, branches=36):
    """Seek a robust linear readout, then a discrete ambiguity certificate."""
    from .search import Oracle

    c = Step(spec)
    parent = check_clock(spec, source)
    require(
        parent["exact_deadline"] and natural(branches) <= 512,
        "Need a proved original deadline and bounded branching",
    )
    require(
        natural(full_scale_uv) < (1 << 31)
        and natural(quantum_uv) <= full_scale_uv
        and full_scale_uv % quantum_uv == 0,
        "Use integer ADC steps through the full range",
    )
    quantum = Q(quantum_uv, 1000)
    top = full_scale_uv // quantum_uv

    def oracle(p):
        return Oracle(SimpleNamespace(groups=p.groups), grid=42, steps=16).solve(
            p, feasibility=True
        )

    def conflict(stop):
        queue = [{}]
        for _ in range(branches):
            if not queue:
                return None
            ranges = queue.pop()
            p = quantized(c, stop, quantum, ranges)
            w = oracle(p).get("witness")
            if not w:
                continue
            choices = feasible_codes(c, quantum, top, from_pair(p, w))
            split = next(((i, b) for i, (a, b) in enumerate(choices, 2) if a > b), None)
            if not split:
                return dict(codes=integers(choices), witness=w)
            j, right = split
            a, b = ranges.get(j, (0, top))
            cut = max(a, min(right, b - 1))
            if a < b:
                queue.extend(({**ranges, j: (a, cut)}, {**ranges, j: (cut + 1, b)}))
        return None

    def strengthen(stop):
        ticks = list(range(2, stop + 1))
        p = quantized(c, stop, quantum)
        r = oracle(p)
        if "empty" not in r:
            return None
        # Decrease the added report radius. Reuse the proof multipliers on
        # the original clock and update its dual value by exact arithmetic.
        d = r["empty"]
        w = tuple(map(q, d["prices"]))
        active = [
            (j, left, h) for j, left, h in zip(ticks, w[6::2], w[7::2], strict=True) if left or h
        ]
        prices = [*w[:6], *(v for j, left, h in active for v in (left, h))]
        subset = [j for j, _, _ in active]
        nominal = problem(c, 1, subset)
        new_bound = dot(prices, nominal.rhs) + c.h * sum(map(q, d["caps"]))
        certificate = dict(prices=prices, caps=d["caps"], upper=new_bound)
        proof = plain(
            dict(
                continuous=source["proof"]["continuous"],
                prefix=None,
                defeats=[],
                upper=dict(scale=1, ticks=subset, certificate=certificate),
            )
        )
        return dict(format=CLOCK, proof=proof, result=replay(spec, proof))

    ordered = range(parent["by_tick"], c.n)

    def options():
        yield source
        for t in ordered:
            yield strengthen(t)

    for clock in options():
        if clock is None:
            continue
        try:
            artifact, raw = compile_clock(
                spec, clock, quantum_uv=quantum_uv, full_scale_uv=full_scale_uv
            )
        except ValueError as ex:
            if "Unresolved at this quantization" not in str(ex):
                raise
            continue
        break
    else:
        raise ValueError("No certified integer readout before the target. Unresolved.")
    stop = clock["result"]["by_tick"] - 1
    lower = None
    while stop >= 2:
        if (
            stop * source["proof"]["continuous"]["scale"]
            <= source["proof"]["continuous"]["through"]
        ):
            choices = feasible_codes(
                c, quantum, top, from_continuous(c, source["proof"]["continuous"], stop)
            )
            if all(a <= b for a, b in choices):
                lower = dict(codes=integers(choices), witness=None)
        if lower is None:
            lower = conflict(stop)
        if lower is not None:
            break
        stop -= 1
    if lower is None:
        lower = dict(codes=[], witness=None)
    result = dict(
        earliest_tick_lower=stop + 1,
        by_tick=stop + 1,
        exact=True,
        nominal_tick=parent["by_tick"],
        ticks=artifact["contract"]["signals"]["ticks"],
        quantum_uv=quantum_uv,
        scope="Fixed pilot and reference. Integer reports may have half a step of additional error and must stay in range. Only separation of the stated margin classes is priced.",
    )
    result.update(by_tick=clock["result"]["by_tick"], exact=stop + 1 == clock["result"]["by_tick"])
    doc = dict(
        format=FORMAT, source=sha(source), clock=clock, integer=artifact, lower=lower, result=result
    )
    check_digital(spec, source, doc, raw, quantum_uv=quantum_uv, full_scale_uv=full_scale_uv)
    return doc, raw
