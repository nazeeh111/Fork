"""Research-independent replay of modal ports, dual polynomials and experiment prices.

There are no floating point operations, grid approximations or imports of
the searcher here. See research/trace.md for the physical assumptions.
"""

from __future__ import annotations

from math import isqrt

from .io import Q, encode, fields, items, natural, plain, q, require, sha
from .spectral import ceiling, dot, down, poly_mix, up
from .trace import PROOF, components, current, parse, permitted, response, unpack, voltage


def weights(raw, n, *, signed=False):
    entries = []
    last = -1
    for pair in items(raw, n, allow_empty=True):
        j, value = items(pair, 2)
        y = q(value)
        require(
            type(j) is int
            and last < j < n
            and y
            and (signed or y > 0)
            and y.denominator.bit_length() <= 128
            and abs(y) <= 10**16,
            "Invalid sparse proof coefficient",
        )
        last = j
        entries.append((j, y))
    return entries


def bound(p, poly, rows, raw):
    """Sum valid inequalities. Bound the remainder over every frequency."""
    chosen = weights(raw, len(rows))
    budget = sum((w * rows[i].upper for i, w in chosen), Q(0))
    remainder = poly_mix([(1, poly), *((-w, rows[i].row) for i, w in chosen)])
    return budget + p.cap * max(Q(0), ceiling(remainder))


def invert(a):
    return tuple(-x for x in a)


def endpoints(p, proof):
    m = len(p.targets)
    light = unpack(p, proof["light"])
    heavy = unpack(p, proof["heavy"])
    mix = weights(proof["mix"], m)
    require(sum(v for _, v in mix) == 1, "A convex combination of protected readings is required")
    neg = poly_mix((-v, p.targets[j]) for j, v in mix)
    low = -bound(p, neg, p.history, proof["lower"])
    table = items(proof["upper"], m)
    require(len(table) == m, "Every protected slot needs an upper proof")
    each = [bound(p, row, p.history, table[j]) for j, row in enumerate(p.targets)]
    high = max(each)
    if p.metric == "work_pj":
        low = max(Q(0), low)
    require(
        low <= p.value(light) <= p.value(heavy) <= high, "Endpoint witnesses do not fit the proof"
    )
    return light, heavy, low, each


def obstruction(p, data):
    """Bound responses of a particular pair under ALL cheaper command strings."""
    f = p.fixture
    if data is None:
        return None
    fields(data, ("through", "passing", "failing"))
    k = natural(data["through"], zero=True)
    require(k <= f.length, "Claimed length exceeds fixture")
    x, y = (unpack(p, data[key]) for key in ("passing", "failing"))
    require(
        p.value(x) <= p.limit - p.guard and p.value(y) >= p.limit + p.guard,
        "Missing margin witnesses",
    )
    delta = [a - b for a, b in zip(components(x)[:k], components(y)[:k], strict=True)]
    pos = sum((max(x, Q(0)) for x in delta), Q(0))
    neg = sum((max(-x, Q(0)) for x in delta), Q(0))
    spread = f.peak * (pos + neg if f.signed else max(pos, neg))
    require(spread <= 2 * f.noise, "Proposed pair may be distinguishable by a shorter drive")
    return dict(
        through=k,
        spread_mv=up(spread),
        twice_error_mv=2 * f.noise,
        lower_slots="infinite" if (k == f.length or not f.approved) else k + 1 + f.reset,
        passing=up(p.value(x)),
        failing=down(p.value(y)),
    )


def one_separator(p, drive, i, z):
    fields(z, ("index", "score", "pass", "fail"))
    require(type(z["index"]) is int and z["index"] == i, "Wrong failure position")
    filters = weights(z["score"], len(drive), signed=True)
    require(filters, "A separating readout must use at least one observation")
    poly = poly_mix((w, voltage(drive, j)) for j, w in filters)
    error = sum(abs(w) * p.uncertainty(j + 1) for j, w in filters)
    good = bound(p, poly, p.passing, z["pass"]) + error
    bad = -bound(p, invert(poly), p.failing(i), z["fail"]) - error
    require(good < bad, "Clear classes may return a common observation")
    split = (good + bad) / 2
    return dict(
        index=i,
        pass_max=up(good),
        failure_min=down(bad),
        split=split,
        gap_mv=down(bad - good),
        score=z["score"],
    )


def price(p, proof, low, each, small, big):
    f = p.fixture
    needed = {i for i, ceiling_i in enumerate(each) if ceiling_i >= p.limit + p.guard}
    have = small <= p.limit - p.guard and big >= p.limit + p.guard
    lower = obstruction(p, proof["obstruction"])
    batch = items(proof["tests"], len(p.targets), allow_empty=True)
    if low > p.limit - p.guard or not needed:
        require(lower is None and not batch, "Unnecessary measurement or invalid pair")
        return dict(
            status="no_test",
            minimum_slots=0,
            requests=[],
            reason="At least one clear margin is already excluded.",
        )
    if not have:
        require(lower is None and not batch, "Missing compatible pair")
        return dict(
            status="unresolved",
            minimum_slots=None,
            requests=[],
            reason="The outer interval still crosses a guard without a pair witnessing both margins.",
        )
    base = lower["lower_slots"] if lower else (f.reset + 1 if f.approved else "infinite")
    seen = set()
    cost = 0
    proposals = []
    for trial in batch:
        fields(trial, ("current_ma", "rules"))
        drive = current(trial["current_ma"])
        permitted(p, drive)
        cost += f.reset + len(drive)
        rules = []
        for z in items(trial["rules"], len(p.targets)):
            i = z["index"]
            require(type(i) is int and i in needed - seen, "Repeated or irrelevant guard")
            rules.append(one_separator(p, drive, i, z))
            seen.add(i)
        proposals.append(dict(current_ma=drive, cost_slots=f.reset + len(drive), rules=rules))
    require(not batch or seen == needed, "Plan misses a possible failing time")
    require(
        not batch or (base != "infinite" and base <= cost), "Incompatible lower and upper prices"
    )
    exact = base if base == "infinite" or (batch and cost == base) else None
    if base == "infinite":
        status = "indistinguishable"
        reason = "Two physical models admit a shared transcript for every permitted probe."
    elif f.budget < base:
        status = "over_budget"
        reason = "An opposing pair defeats all acquisitions within the remaining allowance."
    elif (
        batch
        and cost <= f.budget
        and (
            len({row[0] for row in p.references}) + len(batch) > 16
            or len(p.history) // 2 + sum(len(r["current_ma"]) for r in proposals) > 256
        )
    ):
        status = "record_limit"
        reason = "The capture would exceed the supported history. Keep the existing evidence and do not issue it."
    elif (
        batch
        and cost <= f.budget
        and any(
            max(map(abs, r["current_ma"])) + f.delivery > 10**12
            or f.noise + 2 * p.cap * sum(abs(v) + f.delivery for v in r["current_ma"]) > 10**12
            for r in proposals
        )
    ):
        status = "record_limit"
        reason = (
            "A permitted return may exceed the numeric range. Rescale the job before acquiring."
        )
    elif batch and cost <= f.budget:
        status = "request"
        reason = "The proposed readouts separate every remaining clear failure from clear passage."
    else:
        status = "unresolved"
        reason = "No complete affordable proof was found. The lower price does not rule out another plan."
    return dict(
        status=status,
        reason=reason,
        minimum_slots=exact,
        adaptive_lower_slots=base,
        sufficient_slots=cost if batch else None,
        obstruction=lower,
        requests=proposals if status == "request" else [],
    )


def revision(p, high, witness):
    def grid(value):
        if value <= p.limit:
            return 10000
        v = p.limit / value
        return isqrt(int(10**8 * v)) if p.metric == "work_pj" else int(10000 * v)

    a, b = grid(high), grid(witness)
    return dict(
        certified_basis_points=a,
        witness_ceiling_basis_points=b,
        sharp=a == b,
        scope="Uniform amplitude scaling, unchanged waveform and response law. No permission to operate.",
    )


def evaluate(spec, proof):
    p = parse(spec)
    scope = "Zero-state passive stationary linear one-port, held currents and slot-mean voltage. Conditional result within this horizon. No instantaneous voltage, temperature or hardware authorization."
    base = dict(
        metric=p.metric,
        limit=p.limit,
        guard=p.guard,
        cap_ohm=p.cap,
        cap_source=p.origin,
        scope=scope,
    )
    if "conflict" in proof:
        fields(proof, ("conflict",))
        contradiction = bound(p, (), p.history, proof["conflict"])
        require(contradiction < 0, "The claimed contradiction is inconclusive")
        support = [p.references[i] for i, _ in weights(proof["conflict"], len(p.history))]
        return plain(
            dict(
                **base,
                status="inconsistent",
                conflict=support,
                contradiction=contradiction,
                plan=dict(status="review_evidence", requests=[], minimum_slots=None),
            )
        )
    if "unresolved" in proof:
        fields(proof, ("unresolved",), ("without_search",))
        require(
            proof["unresolved"] is True and proof.get("without_search", True) is True,
            "Invalid abstention",
        )
        return plain(
            dict(
                **base,
                status="unresolved",
                plan=dict(status="review_evidence", requests=[], minimum_slots=None),
                reason=(
                    "No closed-form certificate. Install Fork with NumPy and SciPy for general trace search."
                    if proof.get("without_search")
                    else "No compatible nominal-current circuit or exact contradiction was certified."
                ),
            )
        )
    fields(proof, ("lower", "mix", "upper", "light", "heavy", "tests", "obstruction"))
    light, heavy, low, each = endpoints(p, proof)
    small, big = p.value(light), p.value(heavy)
    high = max(each)
    if high <= p.limit:
        status = "verified"
    elif low > p.limit:
        status = "falsified"
    elif small <= p.limit < big:
        status = "ambiguous"
    else:
        status = "unresolved"
    a = response(p.load, light)
    b = response(p.load, heavy)
    plan = price(p, proof, low, each, small, big)
    return plain(
        dict(
            **base,
            status=status,
            interval=[down(low), up(high)],
            exact_outer=[low, high],
            witnesses=[[down(x), up(x)] for x in (small, big)],
            gaps=[up(small - low), up(high - big)],
            per_target_upper=[up(v) for v in each],
            strongest_index=max(range(len(each)), key=lambda j: dot(p.targets[j], heavy)),
            light_mv=[down(v) for v in a],
            heavy_mv=[up(v) for v in b],
            plan=plan,
            revision=revision(p, high, big),
        )
    )


def certify(spec, proof):
    obj = plain(proof)
    return dict(format=PROOF, question=sha(spec), proof=obj, result=evaluate(spec, obj))


def check(spec, certificate):
    fields(certificate, ("format", "question", "proof", "result"))
    require(
        certificate["format"] == PROOF and certificate["question"] == sha(spec),
        "The submitted trace, budget or property changed",
    )
    result = evaluate(spec, certificate["proof"])
    require(encode(certificate["result"]) == encode(result), "Trace conclusion or purchase differs")
    return result
