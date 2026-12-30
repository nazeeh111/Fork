"""Independent continuous-monitor bounds and checked linear readout.

This counterfactual replaces the one-reading menu with uniform, bounded-error
telemetry throughout the interval starting at the pilot. Waiting time is the
only cost. No equipment permission or prediction of pulse duration is implied.
"""

from __future__ import annotations

from .check import display
from .io import Q, encode, fields, items, natural, plain, q, require, sha
from .model import Group, Program, dot
from .proof import bound
from .step import Step

UNIT = 10**13
FORMAT = "fork.stream/1"


def problem(c, scale, ticks):
    """Guard rows in each world and shared-report inequalities across worlds."""
    require(not c.trivial and natural(scale) * c.n <= 64, "Check horizon and live guard classes")
    require(
        ticks
        and list(ticks) == sorted(set(ticks))
        and all(scale < natural(k) <= c.n * scale for k in ticks),
        "Use sorted post-pilot ticks",
    )
    keys = sorted({scale, *ticks, scale * c.n})
    # Normalize the unknown measure at one *subinterval*. Its mass is at
    # most the pilot upper bound, because h_scale is at least one.
    group = Group("stream", 0, c.h, Q(0), Q(1), tuple(((1,) * k, (1,)) for k in keys))
    n = len(keys)
    rows = []
    b = []

    def add(k, p, f, v):
        rows.append(tuple(Q(x if i == k else 0) for x in (p, f) for i in keys))
        b.append(v)

    add(scale, -1, 0, -c.l)
    add(scale, 1, 0, c.h)
    add(c.n * scale, 1, 0, c.p)
    add(scale, 0, -1, -c.l)
    add(scale, 0, 1, c.h)
    add(c.n * scale, 0, -1, -c.f)
    for k in ticks:
        add(k, -1, 1, 2 * q(c.spec["pilot_error_mv"]))
        add(k, 1, -1, 2 * q(c.spec["pilot_error_mv"]))
    return Program((group,), tuple(rows), tuple(b), (Q(0),) * (2 * n), Q(0), n, 2)


def filter_from_dual(c, doc):
    """Extract a separating linear functional of actual reported *drops*."""
    fields(doc, ("scale", "ticks", "certificate"))
    ticks = items(doc["ticks"], 64)
    scale = doc["scale"]
    p = problem(c, scale, ticks)
    cert = doc["certificate"]
    bound(p, cert, empty=True)
    prices = tuple(map(q, cert["prices"]))
    coeff = tuple(a - b for a, b in zip(prices[6::2], prices[7::2], strict=True))
    magnitude = sum(map(abs, coeff))
    require(magnitude > 0, "Missing report separator")
    err = q(c.spec["pilot_error_mv"])
    v, w = map(q, cert["caps"])
    upper = (dot(prices[:3], p.rhs[:3]) + v * c.h) / magnitude + err
    lower = -(dot(prices[3:6], p.rhs[3:6]) + w * c.h) / magnitude - err
    require(upper < lower, "No physical readout gap")
    sensors = [
        dict(tick=k, time_ms=Q(k * c.period, scale), weight=a / magnitude)
        for k, a in zip(ticks, coeff, strict=True)
        if a
    ]
    return plain(
        dict(
            scale=scale,
            samples=sensors,
            pass_upper_mv=upper,
            fail_lower_mv=lower,
            gap_lower_mv=display(lower - upper),
            deadline_ms=sensors[-1]["time_ms"],
        )
    )


def enclose(network, stop):
    """Directed fixed point recurrence at grid knots only, no floating point."""
    lo = [0] * (stop + 1)
    hi = [0] * (stop + 1)
    for row in items(network, 40, allow_empty=True):
        x, mass = map(q, items(row, 2))
        require(0 <= x <= 1 and mass > 0, "Invalid retention or step mass")
        p, d = x.numerator, x.denominator
        low = (mass * UNIT).__floor__()
        high = (mass * UNIT).__ceil__()
        a = b = 0
        for k in range(1, stop + 1):
            a = low + (p * a) // d
            b = high + (p * b + d - 1) // d
            lo[k] += a
            hi[k] += b
    return lo, hi


def upper_gap(pass_low, fail_high, fail_low, start, stop):
    """Every instant between knots, including both ends.

    A concave increasing curve is below the backward extension of its next
    secant. A competing curve is above its current chord. Their difference
    is bounded above by the larger endpoint of that affine envelope.
    """
    value = fail_high[stop] - pass_low[stop]
    for i in range(start, stop):
        value = max(
            value,
            fail_high[i + 1] - pass_low[i + 1],
            2 * fail_high[i + 1] - fail_low[i + 2] - pass_low[i],
        )
    return value


def obstruction(c, doc):
    fields(doc, ("scale", "through", "passing", "failing"))
    scale = natural(doc["scale"])
    stop = natural(doc["through"])
    end = scale * c.n
    require(scale <= 512 and scale <= stop <= end, "Use a valid monitor prefix")
    lo, hi = enclose(doc["passing"], max(stop + 2, end))
    a, b = enclose(doc["failing"], max(stop + 2, end))
    require(
        min(lo[scale], a[scale]) >= c.l * UNIT and max(hi[scale], b[scale]) <= c.h * UNIT,
        "Networks do not fit the observed pilot",
    )
    require(
        hi[end] <= c.p * UNIT and a[end] >= c.f * UNIT, "Networks do not attain opposing margins"
    )
    peak = max(upper_gap(lo, b, a, scale, stop), upper_gap(a, hi, lo, scale, stop))
    require(peak <= 2 * q(c.spec["pilot_error_mv"]) * UNIT, "Unproved agreement between samples")
    return plain(
        dict(
            through_ms=Q(stop * c.period, scale),
            maximum_difference_upper_mv=display(Q(peak, UNIT), up=True),
            pass_voltage_lower_mv=display(c.rest - Q(hi[end], UNIT) + c.error),
            fail_voltage_upper_mv=display(c.rest - Q(a[end], UNIT) - c.error, up=True),
        )
    )


def replay(spec, proof):
    fields(proof, ("lower", "upper"))
    c = Step(spec)
    require(not c.trivial, "Both margin classes must be possible at the pilot")
    low = obstruction(c, proof["lower"]) if proof["lower"] is not None else None
    high = filter_from_dual(c, proof["upper"]) if proof["upper"] is not None else None
    bracket = None
    if low and high:
        require(q(low["through_ms"]) < q(high["deadline_ms"]), "Contradictory timing bounds")
        bracket = [low["through_ms"], high["deadline_ms"]]
    return plain(
        dict(
            status="bracket" if bracket else "incomplete",
            question=sha(spec),
            bracket_ms=bracket,
            continuous_obstruction=low,
            filter=high,
            error_mv=q(spec["pilot_error_mv"]),
            scope="Counterfactual monitoring after the pilot at arbitrary times with the pilot error. Earliest separation is strictly later than the lower time and no later than the upper time. Both margins only. No hardware authorization.",
        )
    )


def check_stream(spec, doc):
    fields(doc, ("format", "proof", "result"))
    require(doc["format"] == FORMAT, "Unknown monitor format")
    result = replay(spec, doc["proof"])
    require(encode(doc["result"]) == encode(result), "Latency or filter changed")
    return result


def evaluate(spec, doc, stream):
    """Use the checked separator in a simulation or a permissioned offline log."""
    from .ingest import attestation

    result = check_stream(spec, doc)
    filt = result["filter"]
    require(filt is not None, "No upper certificate")
    fields(stream, ("question", "artifact", "voltage_mv"), ("approval",))
    require(
        stream["question"] == sha(spec) and stream["artifact"] == sha(doc), "Wrong monitor input"
    )
    if spec["source"] == "permissioned":
        require("approval" in stream, "Missing permission for voltage samples")
        attestation(stream["approval"])
    else:
        require("approval" not in stream, "Unnecessary attestation")
    samples = filt["samples"]
    voltage = stream["voltage_mv"]
    require(
        type(voltage) is dict and set(voltage) == {str(a["tick"]) for a in samples},
        "Missing or unexpected clock ticks",
    )
    score = sum(q(a["weight"]) * (q(spec["rest_mv"]) - q(voltage[str(a["tick"])])) for a in samples)
    return plain(
        dict(
            score_mv=score,
            pass_margin_excluded=score > q(filt["pass_upper_mv"]),
            failure_margin_excluded=score < q(filt["fail_lower_mv"]),
            scope="Margin exclusions only. Neither class is guaranteed to describe the unit.",
        )
    )
