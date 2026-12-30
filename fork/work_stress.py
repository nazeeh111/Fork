"""Which out-of-range nonlinearity could reverse a finite-work verdict?

The additional series voltage is passive, zero over the entire admissible
test amplitude band, and slope limited outside it. A positive-part law
attains the exact upper contribution. No extra samples in the band can
detect this law, even with access to the complete terminal waveform.
"""

from __future__ import annotations

from .io import Q, encode, fields, plain, q, require, sha
from .work import coefficients, dot, matches, work
from .work_check import check_readout, reports

FORMAT = "fork.work-stress/1"


def response(p, scale=1):
    """pJ per ohm of excess slope for the extremal odd dead zone."""
    total = Q(0)
    for a in p.target:
        x = scale * abs(a)
        if x > 1:
            total += ((x - 1) ** 2) * (2 * x + 1) / (2 * x)
    return total * p.calibration


def allowance(slope):
    if slope == "unbounded":
        return None
    v = q(slope)
    require(v >= 0, "Negative slope allowance")
    return v


def decision(p, low, high, slope, witness):
    ceiling = allowance(slope)
    influence = response(p)

    def upper(bp):
        factor = Q(bp, 10000)
        extra = response(p, factor)
        if ceiling is None and extra:
            return None
        return high * factor**2 + (ceiling or 0) * extra

    def ok(bp):
        out = upper(bp)
        return out is not None and out <= p.limit

    a, b = 0, 10001
    while b - a > 1:
        mid = (a + b) // 2
        if ok(mid):
            a = mid
        else:
            b = mid
    require(ok(a) and (a == 10000 or not ok(a + 1)), "Scaling error")
    hi = upper(10000)
    base = work(p, coefficients(p, witness), p.desired)
    k = None
    if influence:
        k = ceiling if ceiling is not None else max(Q(1), 1 + (p.limit - base) / influence)
    after = base + (k or 0) * influence
    flip = base <= p.limit < after
    label = (
        "verified"
        if hi is not None and hi <= p.limit
        else "falsified"
        if low > p.limit
        else "ambiguous"
        if flip
        else "unresolved"
    )
    return dict(
        status=label,
        interval_pj=[low, hi],
        base_witness_pj=base,
        expanded_witness_pj=after,
        opposition=flip,
        identical_for_all_admitted_drives=flip,
        extra_law_ohm=k,
        work_per_ohm_pj=influence,
        maximum_certified_slope_ohm=(p.limit - high) / influence
        if influence and high <= p.limit
        else None,
        basis_points=a,
        upper_at_setting_pj=upper(a),
        upper_next_pj=None if a == 10000 else upper(a + 1),
        scope="Added series voltage vanishes up to the fixture peak. It opposes current with incremental resistance in the stated range above that band. Operating permission and hardware feasibility are separate.",
    )


def evaluate(spec, certificate, record, answer, slope, proof):
    fields(proof, ("low", "high"))
    r = check_readout(spec, certificate, record, answer)
    require("interval_pj" in r, "No consistent linear readout")
    p, probes = reports(spec, certificate, record)
    obs = (*p.history, *probes)
    lo, hi = map(q, r["interval_pj"])
    w = answer["port"]
    for side, limit in (("low", lo), ("high", hi)):
        if (source := proof[side]) is not None:
            moments = coefficients(p, source)
            require(
                matches(p, moments, obs) and work(p, moments, p.desired) == limit,
                "Endpoint circuit is not admissible or fails to attain the bound",
            )
            if side == "high" and limit <= p.limit:
                w = source
            if side == "low" and hi > p.limit >= lo:
                w = source
    out = decision(p, lo, hi, slope, w)
    if hi > p.limit >= lo and proof["low"] is not None and proof["high"] is not None:
        out["status"] = "ambiguous"
    return plain(
        dict(
            **out,
            sharp_base=[proof["low"] is not None, proof["high"] is not None],
            maximum_slope_sharp=out["maximum_certified_slope_ohm"] is not None
            and proof["high"] is not None,
            setting_sharp=out["basis_points"] == 10000
            or proof["high"] is not None
            or (slope == "unbounded" and response(p, Q(out["basis_points"] + 1, 10000)) > 0),
            port=w,
        )
    )


def sharp(p, probes, answer, certificate, orient):
    """Set independent errors on active constraints to their extremal signs."""
    from dataclasses import replace

    from .work_design import fit

    weights = {k: q(v) for k, v in certificate["proof"]["weights"].items()}
    data = (*p.history, *probes)
    _, squares = p.desired.features(p.slots)
    diff = list(squares)
    for row in data:
        if row.key in weights:
            for i, v in enumerate(row.drive):
                diff[i] -= weights[row.key] * v * v
    delta = [orient * p.drift * ((v > 0) - (v < 0)) for v in diff]
    equations = []
    for row in data:
        if row.key not in weights:
            continue
        mag = dot(delta, row.features(p.slots)[1]) * p.calibration
        sgn = 1 if weights[row.key] > 0 else -1
        value = row.observed + orient * sgn * row.noise - mag
        equations.append(replace(row, observed=value, noise=Q(0)))
    z = fit(p, equations)
    if z is None or min(delta) + q(z["series_ohm"]) < 0:
        return None
    z["drift_ohm"] = delta if any(delta) else []
    m = coefficients(p, z)
    target = q(answer["result"]["interval_pj"][int(orient > 0)])
    if matches(p, m, data) and work(p, m, p.desired) == target:
        return z
    return None


def stress(spec, certificate, record, answer, *, slope):
    check_readout(spec, certificate, record, answer)
    require("interval_pj" in answer["result"], "Missing verified base interval")
    p, probes = reports(spec, certificate, record)
    proof = plain(
        {k: sharp(p, probes, answer, certificate, o) for k, o in (("low", -1), ("high", 1))}
    )
    return plain(
        dict(
            format=FORMAT,
            base=sha(answer),
            slope_ohm=slope,
            proof=proof,
            result=evaluate(spec, certificate, record, answer, slope, proof),
        )
    )


def check(spec, certificate, record, answer, document, *, slope):
    fields(document, ("format", "base", "slope_ohm", "proof", "result"))
    require(
        document["format"] == FORMAT
        and document["base"] == sha(answer)
        and allowance(document["slope_ohm"]) == allowance(slope),
        "Different stress scenario",
    )
    result = evaluate(spec, certificate, record, answer, slope, document["proof"])
    require(encode(document["result"]) == encode(result), "Altered stress result")
    return result
