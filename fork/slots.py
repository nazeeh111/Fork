"""Exact integer workload scheduling when one passive response dominates.

A nonincreasing impulse response makes each new voltage constraint an
upper bound on cumulative work with nonnegative coefficients on the
earlier cumulative values. A greedy prefix is then a valid *upper* proof
against all possible schedules. Peak minimization uses a second such proof.
"""

from __future__ import annotations

from itertools import accumulate, pairwise
from math import gcd, lcm

from .io import Q, fields, items, natural, plain, q, require
from .retime import hidden, movement, release
from .trace import components, unpack
from .trace_box import corners


def _grid(p, n, cap, step, bank, contacts, ask, *, ordered=True):
    h = components(unpack(p, bank))[: len(p.load)]
    require(
        h[0] > 0 and (not ordered or (h[-1] >= 0 and all(a >= b for a, b in pairwise(h)))),
        "Need decaying nonnegative lag ceilings",
    )
    require(len(items(contacts, len(h))) == len(h), "Missing an impulse ceiling")
    for j, k in enumerate(contacts):
        require(type(k) is int and 0 <= k < len(p.history), "Invalid measurement index")
        row = p.history[k]
        require(
            len(row.row) > j and row.row[j] > 0 and sum(t != 0 for t in row.row) == 1,
            "Observation does not bound the indicated coefficient",
        )
        require(row.upper * (2 if j else 1) == row.row[j] * h[j], "Missing tight impulse contact")
    threshold, slope = hidden(ask)
    slope = slope or Q(0)
    intercept = slope * threshold / step
    denom = lcm(*(a.denominator for a in (*h, slope, intercept)))
    require(denom.bit_length() <= 512, "Use simpler grid coefficients")
    common = Q(gcd(*(int(a * denom) for a in (*h, slope, intercept))), denom)
    units = [int(a / common) for a in h]
    require(
        step > 0 and all((a / step).denominator == 1 for a in p.load),
        "Load is off the retiming grid",
    )
    return (
        list(accumulate(int(x / step) for x in p.load[:n])),
        int(cap / step),
        units,
        common * step,
        (int(slope / common), int(intercept / common)),
    )


def maximum_prefix(arrivals, peak, h, ceiling, face=(0, 0)):
    """Return the number of grid units released through each slot."""
    done = []
    diff = [a - b for a, b in pairwise(h)]
    for j, total in enumerate(arrivals):
        previous = done[-1] if done else 0
        raw = ceiling + sum(diff[j - k - 1] * v for k, v in enumerate(done))
        slope, offset = face
        room = min(raw // h[0], (raw + offset + slope * previous) // (h[0] + slope))
        done.append(min(total, previous + peak, room))
    return done


def shortfall(available, done, delay):
    n = len(available)
    for t, needed in enumerate(available):
        j = min(n - 1, t + delay)
        if done[j] < needed:
            return j
    return None


def solve(p, ask):
    if "quantum_ma" not in ask:
        return None
    delay, n, cap = release(p, ask)
    step = q(ask["quantum_ma"])
    options = corners(p)
    if options is None:
        return None
    _, upper, models = options
    bank = models[1][0]
    contacts = [upper[i][1] for i in range(len(p.load))]
    try:
        demand, peak, h, tick, face = _grid(p, n, cap, step, bank, contacts, ask)
    except ValueError:
        return None
    top = int(p.limit / tick)
    cumulative = maximum_prefix(demand, peak, h, top, face)

    def block(prefix, d):
        j = shortfall(demand, prefix, d)
        return None if j is None else dict(slot=j + 1, upper=prefix[: j + 1])

    impossible = block(cumulative, delay)
    base = dict(envelope=bank, contacts=contacts)
    if impossible is not None:
        return dict(**base, latency=impossible, schedule=None)
    best = next(t for t in range(delay + 1) if shortfall(demand, cumulative, t) is None)
    lower = block(cumulative, best - 1) if best else None
    left, right = 0, top
    while right > left + 1:
        mid = (left + right) // 2
        if shortfall(demand, maximum_prefix(demand, peak, h, mid, face), best) is None:
            right = mid
        else:
            left = mid
    prefix = maximum_prefix(demand, peak, h, right, face)
    profile = [step * (b - a) for a, b in pairwise([0, *prefix])]
    profile.extend([Q(0)] * (len(p.load) - n))
    sharper = block(maximum_prefix(demand, peak, h, right - 1, face), best)
    return dict(
        **base,
        latency=lower,
        schedule=dict(delay_slots=best, current_ma=profile, peak_obstruction=sharper),
    )


def _obstruction(grid, charge, level, delay, data):
    """Replay inequalities on *any* claimed upper prefix. No greedy search."""
    arrivals, cap, h, step_mv, (slope, offset) = grid
    fields(data, ("slot", "upper"))
    j = natural(data["slot"]) - 1
    upper = items(data["upper"], len(arrivals))
    require(len(upper) == j + 1 and 0 <= delay < len(arrivals), "Invalid blocked prefix")
    for i, k in enumerate(upper):
        require(type(k) is int and 0 <= k <= arrivals[-1], "Invalid integer upper value")
        capacity = (upper[i - 1] if i else 0) + cap
        last = level + sum((h[i - a - 1] - h[i - a]) * upper[a] for a in range(i))
        require(
            k >= arrivals[i]
            or k >= capacity
            or (k + 1) * h[0] > last
            or (k + 1) * (h[0] + slope) > last + offset + slope * (upper[i - 1] if i else 0),
            "Cumulative proof rules out an unexamined feasible allocation",
        )
    due = arrivals[-1] if j + 1 == len(arrivals) else arrivals[j - delay] if j >= delay else 0
    require(upper[-1] < due, "The alleged bottleneck meets all deadlines")
    return dict(
        through=delay,
        slot=j + 1,
        allowed_mv=level * step_mv,
        at_least_mv=(level + 1) * step_mv,
        due_pc=due * charge,
        maximum_pc=upper[-1] * charge,
    )


def verify(p, ask, proof):
    fields(proof, ("envelope", "contacts", "latency", "schedule"))
    d, n, cap = release(p, ask)
    step = q(ask["quantum_ma"])
    grid = _grid(p, n, cap, step, proof["envelope"], proof["contacts"], ask)
    _, _, h, tick, (slope, offset) = grid
    top = int(p.limit / tick)
    z = proof["schedule"]
    delay = natural(z["delay_slots"], zero=True) if z is not None else d + 1
    require(
        0 <= delay <= d + 1 and (proof["latency"] is None) == (delay == 0),
        "Incomplete latency proof",
    )
    lower = _obstruction(grid, step * p.period, top, delay - 1, proof["latency"]) if delay else None
    info = dict(
        delay_lower_slots=delay,
        deadline_slot=n,
        total_pc=sum(p.load) * p.period,
        obstruction=lower,
        quantum_ma=step,
        outside=ask.get("outside"),
        scope="No early execution. Exact minimum delay on the current grid. At that delay the peak is minimized. Uses the stated quanta, linear port and any declared excess drop envelope.",
    )
    if z is None:
        require(delay == d + 1, "Only the entire delay allowance can be excluded")
        return plain(dict(**info, status="impossible", minimum_delay_slots=None))
    fields(z, ("delay_slots", "current_ma", "peak_obstruction"))
    require(delay <= d, "Program exceeds the requested delay")
    y = tuple(q(v) for v in items(z["current_ma"], len(p.load)))
    require(all((k / step).denominator == 1 for k in y), "Off-grid command in revision")
    trips = movement(p, n, cap, delay, y)
    x = [int(k / step) for k in y]
    bound = [
        sum(h[i - j] * x[j] for j in range(i + 1)) + max(0, slope * x[i] - offset)
        for i in range(len(y))
    ]
    value = max(bound)
    require(0 < value <= top, "The proposed integer schedule violates the bound")
    blocked = _obstruction(grid, step * p.period, value - 1, delay, z["peak_obstruction"])
    return plain(
        dict(
            **info,
            status="verified",
            minimum_delay_slots=delay,
            delay_slots=delay,
            delay_ns=delay * p.period,
            minimum_peak_mv=value * tick,
            peak_bound_mv=value * tick,
            peak_obstruction=blocked,
            moved_pc=sum(v for _, _, v in trips) * p.period,
            transfers=trips,
            per_slot_upper_mv=[a * tick for a in bound],
            current_ma=y,
        )
    )
