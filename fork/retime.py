"""Check charge-preserving delay schedules and certificates of minimal latency."""

from __future__ import annotations

from itertools import accumulate

from .io import Q, encode, fields, items, natural, plain, q, require, sha
from .spectral import down, up
from .trace import components, current, maximum_current, parse, unpack, voltage
from .trace_check import bound, weights
from .trace_check import check as check_trace

FORMAT = "fork.retime/1"


def hidden(ask):
    """Finite envelope max(0, slope*(current-knee)). An unbounded law
    instead restricts the feasible scheduled peak at every time."""
    if "outside" not in ask:
        return Q(0), Q(0)
    z = ask["outside"]
    fields(z, ("above_ma", "slope_ohm"))
    knee = current([z["above_ma"]])[0]
    slope = z["slope_ohm"]
    require(
        knee > 0 and (slope == "unbounded" or current([slope])[0] >= 0), "Invalid excess drop law"
    )
    return knee, None if slope == "unbounded" else q(slope)


def penalty(ask, value):
    knee, slope = hidden(ask)
    return (slope or Q(0)) * max(Q(0), value - knee)


def validate_law(spec, p, ask):
    if "outside" not in ask:
        return
    knee, _ = hidden(ask)
    for row in spec["history"]:
        require(
            maximum_current(row) <= knee,
            "Earlier measurements may already excite the hidden element",
        )
    if p.fixture.approved:
        require(
            p.fixture.peak + p.fixture.delivery <= knee,
            "Choose a knee beyond the full authorized delivery range",
        )


def release(p, ask):
    fields(ask, ("max_delay_slots", "finish_slot", "peak_ma"), ("quantum_ma", "outside"))
    if "quantum_ma" in ask:
        step = current([ask["quantum_ma"]])[0]
        require(
            step > 0 and all((v / step).denominator == 1 for v in p.load),
            "Original current is off the proposed grid",
        )
    d = natural(ask["max_delay_slots"], zero=True)
    n = natural(ask["finish_slot"])
    peak = current([ask["peak_ma"]])[0]
    require(
        p.metric == "peak_mv" and min(p.load) >= 0,
        "Use a peak limit and a nonnegative divisible load",
    )
    require(
        d < n <= len(p.load) and not any(p.load[n:]), "Invalid deadline or nonzero protected tail"
    )
    require(peak >= max(p.load), "Peak allowance must admit the original schedule")
    threshold, slope = hidden(ask)
    return d, n, min(peak, threshold) if slope is None else peak


def movement(p, n, cap, d, y):
    """Prefix inequalities are equivalent to forward-only transportation.

    Sending the earliest unassigned input to the next output attains them.
    """
    require(len(y) == len(p.load) and not any(y[n:]), "Schedule enters the observation tail")
    require(min(y) >= 0 and max(y) <= cap and sum(y) == sum(p.load), "Lost charge or invalid peak")
    available = list(accumulate(p.load))
    assigned = list(accumulate(y))
    for j in range(n):
        require(
            assigned[j] <= available[j] and (j < d or assigned[j] >= available[j - d]),
            "Early work or missed delay bound",
        )
    trips = []
    i = 0
    left = p.load[0]
    for j, used in enumerate(y):
        while used:
            if not left:
                i += 1
                left = p.load[i]
                continue
            z = min(used, left)
            require(i <= j <= i + d, "Inconsistent transport")
            if i != j:
                trips.append([i + 1, j + 1, z])
            used -= z
            left -= z
    return trips


def obstruction(p, n, cap, d, cut):
    """Dual transport potentials and a mixture of admissible port-time pairs."""
    fields(cut, ("through", "mixture", "tariff"))
    k = natural(cut["through"], zero=True)
    require(k <= d, "Unrequested delay guarantee")
    charges = weights(cut["tariff"], n)
    cost = [0] * n
    total = 0
    m = 0
    for piece in items(cut["mixture"], n + 1):
        fields(piece, ("port", "weights"))
        h = components(unpack(p, piece["port"]))
        choices = weights(piece["weights"], len(p.load))
        require(choices, "Missing active target")
        for t, w in choices:
            m += 1
            total += w
            for j in range(min(t + 1, n)):
                cost[j] += w * h[t - j]
    require(
        total == 1 and m <= 2 * n + 2, "Expected a probability distribution on physical readings"
    )
    for j, penalty in charges:
        cost[j] += penalty
    minimum = sum(x * min(cost[i : min(n, i + k + 1)]) for i, x in enumerate(p.load[:n]))
    minimum -= cap * sum(penalty for _, penalty in charges)
    require(minimum > p.limit, "This mixture cannot exclude every schedule")
    return k, dict(through=k, at_least_mv=down(minimum), ports=len(cut["mixture"]), terms=m)


def evaluate(spec, certificate, ask, proof):
    p = parse(spec)
    require("interval" in check_trace(spec, certificate), "First establish history compatibility")
    d, n, cap = release(p, ask)
    validate_law(spec, p, ask)
    if "envelope" in proof:
        from .slots import verify

        return verify(p, ask, proof)
    fields(proof, ("cut", "schedule"))
    lower = 0
    attack = None
    if proof["cut"] is not None:
        k, attack = obstruction(p, n, cap, d, proof["cut"])
        lower = k + 1
    result = dict(
        delay_lower_slots=lower,
        obstruction=attack,
        total_pc=sum(p.load) * p.period,
        deadline_slot=n,
        outside=ask.get("outside"),
        scope="Divisible current, unchanged linear dynamics, no advances, common slot duration, fixed observation tail and stated excess drop envelope. No execution or throughput guarantee.",
    )
    if proof["schedule"] is None:
        return plain(
            dict(
                **result,
                status="impossible" if lower > d else "unresolved",
                minimum_delay_slots=None,
            )
        )
    z = proof["schedule"]
    fields(z, ("delay_slots", "current_ma", "upper"))
    length = natural(z["delay_slots"], zero=True)
    require(lower <= length <= d, "Different latency budget or incompatible proofs")
    y = current(z["current_ma"])
    if "quantum_ma" in ask:
        step = current([ask["quantum_ma"]])[0]
        require(all((v / step).denominator == 1 for v in y), "Off-grid retiming")
        result["quantum_ma"] = step
    trips = movement(p, n, cap, length, y)
    rows = items(z["upper"], len(y))
    require(len(rows) == len(y), "Incomplete horizon")
    ceilings = [
        bound(p, voltage(y, j), p.history, entry) + penalty(ask, y[j])
        for j, entry in enumerate(rows)
    ]
    peak = max(ceilings)
    require(peak <= p.limit, "Revised schedule exceeds the declared droop ceiling")
    return plain(
        dict(
            **result,
            status="verified",
            minimum_delay_slots=length if length == lower else None,
            delay_slots=length,
            delay_ns=length * p.period,
            peak_bound_mv=up(peak),
            moved_pc=sum((v for _, _, v in trips), 0) * p.period,
            transfers=trips,
            per_slot_upper_mv=[up(x) for x in ceilings],
            current_ma=y,
        )
    )


def certify(spec, certificate, ask, proof):
    proof = plain(proof)
    return dict(
        format=FORMAT,
        question=sha(spec),
        parent=sha(certificate),
        requirements=plain(ask),
        proof=proof,
        result=evaluate(spec, certificate, ask, proof),
    )


def check(spec, certificate, ask, document):
    fields(document, ("format", "question", "parent", "requirements", "proof", "result"))
    require(
        document["format"] == FORMAT
        and document["question"] == sha(spec)
        and document["parent"] == sha(certificate)
        and encode(document["requirements"]) == encode(ask),
        "Different history, original decision or scheduling constraints",
    )
    expected = evaluate(spec, certificate, ask, document["proof"])
    require(encode(document["result"]) == encode(expected), "Changed design or latency conclusion")
    return expected
