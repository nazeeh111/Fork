"""Check finite-energy experiments with exact fractions, without the planner.

No optimization over analogue components is trusted. All upper bounds are
identities of complete lag vectors. Lower bounds use explicit passive
transmission lines, including a closed-form attack against arbitrary drives.
"""

from __future__ import annotations

from .cover import minimum
from .io import Q, encode, fields, items, plain, q, require, sha, words
from .work import (
    PROOF,
    abstract_replay,
    approval,
    baseline,
    coefficients,
    dot,
    from_rows,
    line,
    matches,
    parse,
    work,
)

ACK = "fork.work-readout/1"


def estimate(p, queries, weights):
    """Check equality at all lags. Allow a bounded synchronized resistance change."""
    obs = (*p.history, *queries)
    ids = {a.key for a in obs}
    require(
        type(weights) is dict
        and weights
        and set(weights) <= ids
        and all(r.key in weights for r in queries),
        "Unknown or unused measurement",
    )
    lam = {k: q(v) for k, v in weights.items()}
    require(all(lam.values()), "Zero coefficient")
    corr, energy = map(list, p.desired.features(p.slots))
    noise = Q(0)
    for r in obs:
        if r.key not in lam:
            continue
        v = lam[r.key]
        a, b = r.features(p.slots)
        noise += abs(v) * r.noise
        for i in range(p.slots):
            corr[i] -= a[i] * v
            energy[i] -= b[i] * v
    require(not any(corr), "The experiment leaves at least one uncontrolled lag")
    sensitivity = p.calibration * sum(map(abs, energy))
    return dict(
        weights=lam,
        noise_pj=noise,
        sensitivity_pj_per_ohm=sensitivity,
        radius_pj=noise + sensitivity * p.drift,
    )


def midpoint(p, row):
    return p.center * dot(row.drive, row.drive)


def survive(p, pair, gap):
    """Replay a pair at the common stationary-resistor report."""
    fields(pair, ("passing", "failing"))
    worlds = [coefficients(p, pair[k]) for k in ("passing", "failing")]
    require(
        work(p, worlds[0], p.desired) <= p.limit - gap
        and work(p, worlds[1], p.desired) >= p.limit + gap,
        "The proposed ports do not reach opposite margins",
    )
    require(
        all(matches(p, z, p.history) for z in worlds), "Counterexample contradicts earlier evidence"
    )
    return worlds


def covered(p, worlds, r):
    return all(abs(work(p, z, r) - midpoint(p, r)) <= r.noise for z in worlds)


def white(p, half):
    loc = p.center / p.calibration
    d = half / (p.calibration * p.energy)
    if loc < d:
        return None
    answer = dict(passing=baseline(loc - d), failing=baseline(loc + d))
    if not all(matches(p, coefficients(p, x), p.history) for x in answer.values()):
        return None
    return answer


def aligned(p, denominator, extra, *, echo=0, shrink=None):
    """A bulk shift, two resistance levels and optionally one last echo.

    h_i = beta + c + 2 delta * 1_high(i)
    c   = (alpha - 2 delta * count(high)) / denominator
    At denominator n every legal drive lies in the error budget. At n-1
    all shorter drives and one of the two signs on any full drive do.
    """
    n = p.slots
    _, power = p.desired.features(n)
    hot = [i for i in range(n) if power[i] * n > p.energy]
    require(
        0 <= extra <= p.calibration * p.drift and 2 * extra * len(hot) <= p.fixed,
        "Unfunded perturbation",
    )
    c = (p.fixed - 2 * extra * len(hot)) / denominator
    half = p.energy * (p.linear + c) + 2 * extra * sum(power[i] for i in hot)
    scale = Q(1) if shrink is None else min(Q(1), shrink / half)
    base = p.center / p.calibration
    qlevel = (p.linear + c + extra) * scale / p.calibration
    variation = extra * scale / p.calibration
    # A matched constant plus a first reflection. At length n no second
    # echo enters the work integral, since 2(n-1) is at least n.
    length_branch = c * scale / p.calibration if echo else Q(0)
    pair = {}
    for orientation, key in ((-1, "passing"), (1, "failing")):
        r = base + orientation * qlevel - length_branch
        offsets = (
            [orientation * variation * (1 if j in hot else -1) for j in range(n)]
            if variation
            else []
        )
        if r + min([Q(0), *offsets]) < 0:
            return None
        item = dict(series_ohm=r, drift_ohm=offsets, lines=[])
        if length_branch:
            item["lines"] = [line(length_branch, Q(orientation * echo, 2), n - 1)]
        z = coefficients(p, item)
        require(
            z[0][0] == p.center + orientation * scale * (p.linear + c + extra)
            and not any(z[0][1:-1])
            and (n == 1 or z[0][-1] == orientation * echo * c * scale),
            "Different port dynamics",
        )
        require(
            work(p, z, p.desired) == p.limit + orientation * half * scale, "Unexpected work gap"
        )
        if not matches(p, z, p.history):
            return None
        pair[key] = item
    return pair, half * scale


def slot_bounds(p):
    """Lower bounds applying even to all real signed unit drives."""
    n = p.slots
    _, power = p.desired.features(n)
    count = sum(v * n > p.energy for v in power)
    cap = p.fixed / (2 * count) if count else Q(0)
    delta = min(p.drift * p.calibration, cap)
    levels = (delta, Q(0)) if delta else (Q(0),)
    result = dict(
        uniform_radius_lower_pj=None,
        uniform_witness=None,
        drift_saturation_ohm=cap / p.calibration if count else None,
        cost_lower_slots=0,
        kind="no_common_center",
        pairs=[],
    )
    for step in levels:
        full = aligned(p, n, step)
        if full is not None and result["uniform_witness"] is None:
            result.update(uniform_radius_lower_pj=full[1], uniform_witness=full[0])
        limited = aligned(p, n, step, shrink=p.guard)
        if limited is not None and limited[1] >= p.guard:
            result.update(cost_lower_slots="infinite", kind="noise_or_drift", pairs=[limited[0]])
            return result
    if len(p.target) < n:
        for step in levels:
            rivals = [aligned(p, n - 1, step, echo=o, shrink=p.guard) for o in (-1, 1)]
            if all(r is not None and r[1] >= p.guard for r in rivals):
                result.update(
                    cost_lower_slots=2 * (n + p.reset),
                    kind="last_echo",
                    pairs=[r[0] for r in rivals],
                )
                return result
    pair = white(p, p.guard)
    if pair is None:
        return result
    survive(p, pair, p.guard)
    if p.guard <= p.energy * p.error(n) / n:
        result.update(cost_lower_slots="infinite", kind="noise_or_drift", pairs=[pair])
    else:
        least = int(p.fixed * p.energy // (p.guard - p.energy * p.linear)) + 1
        require(
            1 <= least <= n and p.guard * least > p.energy * p.error(least), "Bad short-drive cut"
        )
        result.update(cost_lower_slots=least + p.reset, kind="white", pairs=[pair])
    return result


def limits(p):
    result = slot_bounds(p)
    if p.exposure is None:
        return result
    candidates = [(p.energy * p.error(i) / min(p.exposure, Q(i)), i) for i in range(1, p.slots + 1)]
    low, window = min(candidates)
    pair = white(p, low)
    if pair is not None and low > (result["uniform_radius_lower_pj"] or 0):
        result.update(uniform_radius_lower_pj=low, uniform_witness=pair)
    threshold = white(p, p.guard)
    if threshold is not None and result["cost_lower_slots"] != "infinite":
        eligible = [t for radius, t in candidates if radius < p.guard]
        if not eligible:
            result.update(cost_lower_slots="infinite", kind="exposure", pairs=[threshold])
        elif min(eligible) + p.reset > result["cost_lower_slots"]:
            result.update(
                cost_lower_slots=min(eligible) + p.reset, kind="exposure", pairs=[threshold]
            )
    result["best_white_length"] = window
    return result


def extent(drive):
    run = [i for i, x in enumerate(drive) if x]
    return run[-1] - run[0] + 1, drive[run[0]] * drive[run[-1]]


def hard_window(p, need, delta, longest):
    """A programmable single-echo obstruction for each possible cheap batch.

    Two template circuits show that the complete reflection range is
    affordable inside a positive driving-point impedance. Only lag and
    the reflection magnitude are varied when a real attack is requested.
    """
    require(len(p.target) == 1 and need >= 2 and p.gain is not None, "Invalid replay reduction")
    k = need - 1
    if any(extent(a.drive)[0] > k for a in p.history):
        return None
    c = (p.fixed - 2 * delta) / k
    scale = p.guard / (p.energy * (p.linear + c + 2 * delta))
    require(
        0 < scale <= 1
        and c >= 0
        and 0 <= delta <= p.drift * p.calibration
        and k < longest <= p.slots,
        "Bad cutoff on the coded replay",
    )
    # An active amplitude has magnitude at least g. An end-to-end
    # product thus has magnitude >= g^2, even in a sparse record.
    reserve = c * scale * (longest - k) / (p.gain * p.gain)
    if not reserve:
        return None
    pair = {}
    for sign, side in ((-1, "passing"), (1, "failing")):
        offset = sign * scale * delta
        diagonal = p.center + sign * scale * (p.linear + c + delta)
        if diagonal - reserve < abs(offset):
            return None
        port = baseline((diagonal - reserve) / p.calibration)
        if offset:
            port["drift_ohm"] = [offset / p.calibration] + [-offset / p.calibration] * (p.slots - 1)
        port["lines"] = [line(reserve / p.calibration, Q(sign, 2), k)]
        coeff, drift = coefficients(p, port)
        require(
            coeff[0] == diagonal
            and coeff[k] == sign * reserve
            and not any(coeff[1:k])
            and drift[0] == offset
            and all(v == -offset for v in drift[1:]),
            "Different echo weights",
        )
        if not matches(p, (coeff, drift), p.history):
            return None
        pair[side] = port
    survive(p, pair, p.guard)
    return pair


def polarity_bound(p, block_length, reset):
    normal = slot_bounds(p)
    if normal["cost_lower_slots"] == "infinite":
        return normal
    delta = min(p.fixed / 2, p.drift * p.calibration)
    for i in range(p.slots, 1, -1):
        if p.energy * (p.linear + 2 * delta + (p.fixed - 2 * delta) / (i - 1)) < p.guard:
            continue
        if 2 * i <= normal["cost_lower_slots"]:
            break
        longest = min(p.slots, (2 * i * block_length + reset - 1) // block_length)
        family = hard_window(p, i, delta, longest)
        if family:
            normal.update(
                cost_lower_slots=2 * i,
                kind="polarity_echo",
                pairs=[family],
                minimum_essential_span=i,
                maximum_cheap_length=longest,
                reflection_rule="Shape the template echo at the extreme lag of the only long word. Use work-attack to instantiate it.",
            )
            break
    return normal


def fundamental(p, *, six=False):
    if p.family not in ("polarity", "replay"):
        return limits(p)
    virtual = abstract_replay(p)
    n = len(p.target)
    result = polarity_bound(virtual, n, p.reset) if p.family == "polarity" else limits(virtual)

    if six:
        from .work_six import applies, lemma

        require(
            p.family == "polarity" and applies(virtual, n, p.reset),
            "Six-block lemma does not apply",
        )
        require(
            result["cost_lower_slots"] != "infinite" and result["cost_lower_slots"] < 14,
            "Lemma is redundant",
        )
        result.update(cost_lower_slots=14, kind="six_block", pairs=[], six_block=lemma())
        for key in ("reflection_rule", "maximum_cheap_length", "minimum_essential_span"):
            result.pop(key, None)

    def port(item):
        return dict(
            series_ohm=item["series_ohm"],
            lines=[dict(t, round_trip=n * t["round_trip"]) for t in item["lines"]],
            drift_ohm=[v for v in item["drift_ohm"] for _ in range(n)],
        )

    def lift(pair, radius):
        translated = {k: port(v) for k, v in pair.items()}
        survive(p, translated, radius)
        return translated

    result["pairs"] = [lift(pair, p.guard) for pair in result["pairs"]]
    if result["uniform_witness"] is not None:
        result["uniform_witness"] = lift(
            result["uniform_witness"], result["uniform_radius_lower_pj"]
        )
    slots = result["cost_lower_slots"]
    if slots and slots != "infinite":
        result["cost_lower_slots"] = (
            n * slots
            + (2 if result["kind"] in ("last_echo", "polarity_echo", "six_block") else 1) * p.reset
        )
    result["block_slots"] = n
    return result


def classify(p, readings, weights, rad):
    value = sum(weights[r.key] * r.observed for r in readings if r.key in weights)
    lo = max(Q(0), value - rad)
    hi = value + rad
    require(hi >= lo, "Negative work contradicts a passive witness")
    return dict(
        estimate_pj=value,
        interval_pj=[lo, hi],
        status="verified" if hi <= p.limit else "falsified" if lo > p.limit else "ambiguous",
        clear_pass_excluded=lo > p.limit - p.guard,
        clear_failure_excluded=hi < p.limit + p.guard,
    )


def evaluate(spec, proof):
    p = parse(spec)
    fields(proof, ("batch", "weights", "example", "attacks", "radius_pair"), ("six_block",))
    require("six_block" not in proof or proof["six_block"] is True, "Expected explicit refinement")
    queries = from_rows(p, proof["batch"])
    universal = fundamental(p, six=proof.get("six_block", False))
    lower = universal["cost_lower_slots"]
    candidates = [a for a in p.catalogue if a.allowed]
    pairs = items(proof["attacks"], 128, allow_empty=True)
    edges = []
    require(not pairs or p.family == "listed", "Finite cuts do not cover arbitrary drives")
    for pair in pairs:
        rivals = survive(p, pair, p.guard)
        edges.append(frozenset(r.key for r in candidates if not covered(p, rivals, r)))
    if p.family == "listed":
        chosen = minimum(edges, candidates)
        if chosen is None:
            lower = "infinite"
        elif lower != "infinite":
            lower = max(lower, chosen[0])
    viable = proof["example"] is not None
    if viable:
        m = coefficients(p, proof["example"])
        require(matches(p, m, p.history), "Unrealizable pilot witness")
    info = None
    state = None
    upper = None
    tight = False
    optimal_radius = False
    if proof["weights"] is not None:
        info = estimate(p, queries, proof["weights"])
        radius = info["radius_pj"]
        if proof["radius_pair"] is not None:
            rivals = survive(p, proof["radius_pair"], radius)
            require(
                all(covered(p, rivals, a) for a in queries), "No common report at claimed radius"
            )
            tight = True
        optimal_radius = radius == universal["uniform_radius_lower_pj"]
        if viable and not queries:
            state = classify(p, p.history, info["weights"], radius)
        if viable and (
            radius < p.guard
            or (state and (state["clear_pass_excluded"] or state["clear_failure_excluded"]))
        ):
            upper = sum(r.cost for r in queries)
    else:
        require(not queries and proof["radius_pair"] is None, "Missing estimator proof")
    require(upper is None or (lower != "infinite" and lower <= upper), "Conflicting price proofs")
    if not viable:
        status = "unresolved"
    elif lower == "infinite":
        status = "indistinguishable"
    elif upper == 0:
        status = "no_test"
    elif lower > p.budget:
        status = "over_budget"
    elif upper is not None and upper <= p.budget:
        status = "request"
    else:
        status = "unresolved"
    return plain(
        dict(
            status=status,
            interval=state,
            estimator=info,
            adaptive_lower_slots=lower,
            sufficient_slots=upper,
            minimum_slots=lower if viable and (lower == upper or lower == "infinite") else None,
            buy=[a.key for a in queries] if status == "request" else [],
            cost_unit="charged slots including declared reset",
            limit_pj=p.limit,
            guard_pj=p.guard,
            calibration_pj_per_ohm=p.calibration,
            feasible_pilot=viable,
            fixed_batch_radius_sharp=tight or optimal_radius,
            globally_minimum_radius=optimal_radius,
            cuts=[sorted(c) for c in edges],
            fundamental=universal,
            target_peak_ma=q(spec["peak_ma"]) * max(map(abs, p.target)),
            scope="Net work at a zero-state passive linear port with a repeatable bounded series variation. A plan separates two clear margins. Only a compatible readout can decide the original threshold. No hardware authorization.",
        )
    )


def certify(spec, proof):
    proof = plain(proof)
    return dict(format=PROOF, question=sha(spec), proof=proof, result=evaluate(spec, proof))


def check(spec, certificate):
    fields(certificate, ("format", "question", "proof", "result"))
    require(
        certificate["format"] == PROOF and certificate["question"] == sha(spec),
        "Different finite-work experiment",
    )
    result = evaluate(spec, certificate["proof"])
    require(encode(result) == encode(certificate["result"]), "Wrong bound or cost")
    return result


def reports(spec, certificate, record):
    z = check(spec, certificate)
    require(z["status"] == "request", "No planned measurement within the budget")
    fields(record, ("format", "certificate", "work_pj", "reference"), ("approval",))
    require(
        record["format"] == "fork.work-reports/1" and record["certificate"] == sha(certificate),
        "Different requested measurement",
    )
    approval(spec, record)
    words(record["reference"])
    from dataclasses import replace

    values = record["work_pj"]
    require(type(values) is dict and set(values) == set(z["buy"]), "Missing or additional readings")
    p = parse(spec)
    queries = from_rows(p, certificate["proof"]["batch"])
    return p, tuple(replace(a, observed=q(values[a.key])) for a in queries)


def replay(spec, certificate, record, port):
    p, table = reports(spec, certificate, record)
    if port is None:
        return dict(
            status="unresolved", reason="No compatible physical port witness was supplied or found."
        )
    m = coefficients(p, port)
    require(matches(p, m, (*p.history, *table)), "Proposed port does not match all reports")
    profile = certificate["result"]["estimator"]
    weights = {key: q(v) for key, v in profile["weights"].items()}
    result = classify(p, (*p.history, *table), weights, q(profile["radius_pj"]))
    value = work(p, m, p.desired)
    require(
        result["interval_pj"][0] <= value <= result["interval_pj"][1], "Feasible port escaped bound"
    )
    return plain(
        dict(
            **result,
            compatible_work_pj=value,
            spent_slots=sum(a.cost for a in table),
            scope="Conditional net input work. Includes stored energy. No conclusion about peak voltage, heat, hardware operation or mechanism identity.",
        )
    )


def check_readout(spec, certificate, record, answer):
    fields(answer, ("format", "question", "certificate", "record", "port", "result"))
    require(
        answer["format"] == ACK
        and answer["question"] == sha(spec)
        and answer["certificate"] == sha(certificate)
        and answer["record"] == sha(record),
        "Different energy readout",
    )
    expected = replay(spec, certificate, record, answer["port"])
    require(encode(expected) == encode(answer["result"]), "Changed work readout")
    return expected
