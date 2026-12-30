"""Synthesize pulse experiments and find adversarial passive delay lines."""

from __future__ import annotations

from .cover import minimum
from .io import Q, plain, require, sha
from .openport import solve as linear_system
from .work import baseline, coefficients, dot, matches, materialize, parse, rows
from .work_check import ACK, certify, check_readout, covered, estimate, replay, reports, survive
from .work_codes import designs
from .work_linear import independent, solve


def fit(p, history):
    """Try a resistor first, then an exact lag fit with terminated lines.

    A failed search is not a proof of inconsistency.
    """
    lo = Q(0)
    hi = None
    for a in history:
        scale = dot(a.drive, a.drive)
        lo = max(lo, (a.observed - a.noise) / scale)
        bound = (a.observed + a.noise) / scale
        hi = bound if hi is None else min(hi, bound)
    if hi is None or lo <= hi:
        r = max(lo, p.center) if hi is None else min(hi, max(lo, p.center))
        return baseline(r / p.calibration)
    matrix = [r.features(p.slots)[0] for r in history]
    indices = independent(zip(*matrix, strict=True))
    vectors = [[row[i] for row in matrix] for i in indices]
    gram = [[dot(x, y) for x in vectors] for y in vectors]
    target = [a.observed for a in history]
    sol = linear_system(gram, [dot(v, target) for v in vectors])
    if sol is None:
        return None
    h = [Q(0)] * p.slots
    for i, v in zip(indices, sol, strict=True):
        h[i] = v
    port = materialize(p, h, [Q(0)] * p.slots)
    if port is not None and matches(p, coefficients(p, port), history):
        return port
    return None


def rivals(p, answer, half):
    """Turn a dual direction into two passive circuits at the claim threshold."""
    gain, price, dx, delta = answer
    if gain <= 0 or (price is not None and gain < half):
        return None
    pair = {}
    for sign, key in ((1, "failing"), (-1, "passing")):
        factor = sign * half / gain
        v = [factor * t for t in dx]
        v[0] += p.center
        port = materialize(p, v, [factor * t for t in delta])
        if port is None or not matches(p, coefficients(p, port), p.history):
            return None
        pair[key] = port
    return pair


def piece(p, probes, answer):
    radius, lam, _, _ = answer
    if lam is None:
        return None
    used = tuple(a for a in probes if a.key in lam)
    info = estimate(p, used, lam)
    require(info["radius_pj"] == radius, "The proposed experiment does not attain the LP bound")
    price = sum(r.cost for r in used)
    # For sufficient designs minimize price first. Otherwise keep the
    # tightest interval available as evidence of what still fails.
    ready = radius < p.guard
    if not used:
        value = sum(lam.get(a.key, 0) * a.observed for a in p.history)
        ready = ready or value + radius < p.limit + p.guard or value - radius > p.limit - p.guard
    rank = (not ready, price if ready else radius, radius if ready else price, len(used))
    return rank, dict(batch=rows(used), weights=lam, radius_pair=rivals(p, answer, radius))


def plan(spec, *, example=None, refine=True):
    """Issue a checked sufficient batch and the best proven price obstruction."""
    p = parse(spec)
    if example is None:
        example = fit(p, p.history)
    available = {a.key: a for a in p.catalogue if a.allowed}
    cuts = []
    attacks = []
    candidates = []
    if p.family == "listed":
        # Common-center counterexample-guided search. Each surviving pair
        # excludes every action set for which no measurement challenges it.
        for _ in range(128):
            cheapest = minimum(cuts, tuple(available.values()))
            if cheapest is None:
                break
            probe = tuple(available[k] for k in cheapest[1])
            solution = solve(p, probe)
            item = piece(p, probe, solution)
            if item is not None:
                candidates.append(item)
                if not item[0][0]:
                    break
            pair = rivals(p, solution, p.guard)
            if pair is None:
                break
            worlds = survive(p, pair, p.guard)
            edge = frozenset(a.key for a in available.values() if not covered(p, worlds, a))
            require(
                not edge.intersection(cheapest[1]) and edge not in cuts,
                "An attack did not remove this plan",
            )
            cuts.append(edge)
            attacks.append(pair)
            if not edge:
                break
        if not candidates or min(z[0] for z in candidates)[0]:
            # Numerical strength can exceed physical reach of the lower
            # construction. Retain an upper proof even when cost is open.
            all_tests = tuple(available.values())
            if all_tests and (item := piece(p, all_tests, solve(p, all_tests))) is not None:
                candidates.append(item)
    else:
        for batch in [(), *designs(p, refine=refine)]:
            solution = solve(p, batch)
            if (item := piece(p, batch, solution)) is not None:
                candidates.append(item)
    candidate = (
        min(candidates, key=lambda z: z[0])[1]
        if candidates
        else dict(batch=[], weights=None, radius_pair=None)
    )
    if refine and p.family == "polarity":
        from .work import abstract_replay
        from .work_check import fundamental
        from .work_six import applies

        if applies(abstract_replay(p), len(p.target), p.reset):
            cost = fundamental(p)["cost_lower_slots"]
            if cost != "infinite" and cost < 2 * (7 * len(p.target) + p.reset):
                candidate["six_block"] = True
    return certify(spec, dict(**candidate, example=example, attacks=attacks))


def readout(spec, certificate, record, *, port=None):
    p, obs = reports(spec, certificate, record)
    if port is None:
        port = fit(p, (*obs, *p.history))
    doc = plain(
        dict(
            format=ACK,
            question=sha(spec),
            certificate=sha(certificate),
            record=sha(record),
            port=port,
            result=replay(spec, certificate, record, port),
        )
    )
    check_readout(spec, certificate, record, doc)
    return doc
