"""Exact decision versus finite-resolution experiment design.

For a strict crossing over a convex prior, the worst-case cost of an exact
binary answer is the minimum price of recovering the numerical functional on
the affine hull. See research/decision.md. The certificate uses two subspaces
that bracket the true space, and weighted cuts with rational null directions.
"""

from __future__ import annotations

from . import cover
from .check import check
from .io import Q, encode, plain, require, sha
from .model import build, dot, values
from .poly import ONE, mul

FORMAT = "fork.identification/1"


def independent(cols):
    """Column basis, kept in row-echelon form to control subsequent expression size."""
    basis = {}
    for col in cols:
        v = list(map(Q, col))
        for k, b in sorted(basis.items()):
            if v[k]:
                a = v[k]
                v = [x - a * y for x, y in zip(v, b, strict=True)]
        index = next((j for j, x in enumerate(v) if x), None)
        if index is not None:
            basis[index] = tuple(x / v[index] for x in v)
        if len(basis) == len(col):
            break
    return tuple(basis[k] for k in sorted(basis))


def structural(m):
    """Columns of the vector polynomial after multiplying by a common denominator.

    Its span is exactly the span of responses on a nontrivial interval. At a
    singleton support the lone generator is enough. No frequency grid appears.
    """
    for g in m.groups:
        if g.lo == g.hi:
            yield values(g, g.lo)
            continue
        dens = tuple(dict.fromkeys(d for _, d in g.kernels))
        require(sum(len(d) - 1 for d in dens) <= 512, "Polynomial hull work limit")
        factors = {}
        for d in dens:
            p = ONE
            for di in dens:
                if d != di:
                    p = mul(p, di)
            factors[d] = p
        cleared = [mul(num, factors[den]) for num, den in g.kernels]
        for i in range(max(map(len, cleared))):
            yield tuple(Q(c[i]) if i < len(c) else Q(0) for c in cleared)


def reduce_task(m, basis, observed):
    """Either express task on observed coordinates or find an invisible change."""
    rows = {}
    for i in sorted(observed):
        v = [z[i] for z in basis]
        coeff = [Q(int(j == i)) for j in range(len(m.channels))]
        for k, (row, rep) in sorted(rows.items()):
            if not v[k]:
                continue
            c = v[k]
            v = [x - c * y for x, y in zip(v, row, strict=True)]
            coeff = [x - c * y for x, y in zip(coeff, rep, strict=True)]
        pivot = next((j for j, x in enumerate(v) if x), None)
        if pivot is None:
            continue
        denom = v[pivot]
        rows[pivot] = tuple(x / denom for x in v), tuple(x / denom for x in coeff)
    target = [dot(m.claim, z) for z in basis]
    result = [Q(0)] * len(m.channels)
    for k, (row, rep) in sorted(rows.items()):
        if not target[k]:
            continue
        c = target[k]
        target = [x - c * y for x, y in zip(target, row, strict=True)]
        result = [x + c * y for x, y in zip(result, rep, strict=True)]
    free = next((j for j, x in enumerate(target) if x), None)
    if free is None:
        require(all(dot(result, z) == dot(m.claim, z) for z in basis), "Incorrect representation")
        return tuple(result), None
    v = [Q(0)] * len(basis)
    v[free] = 1 / target[free]
    for k, (row, _) in reversed(sorted(rows.items())):
        v[k] = -dot(row, v)
    diff = tuple(dot(v, z) for z in zip(*basis, strict=True))
    require(
        dot(m.claim, diff) == 1 and all(diff[i] == 0 for i in observed), "Incorrect annihilator"
    )
    return None, diff


def exact_channels(m, keys):
    return {i for i, v, e in m.evidence if not e} | {
        i for k in keys for i, e in m.action(k).errors if not e
    }


def cover_task(m, basis, *, cap=256):
    constraints = []
    cuts = []
    for _ in range(cap):
        best = cover.minimum(cuts, m.allowed)
        if best is None:
            return dict(cost="infinite", cuts=constraints)
        cost, keys = best
        rows = exact_channels(m, keys)
        rep, diff = reduce_task(m, basis, rows)
        if diff is None:
            return dict(
                cost=cost,
                batch=list(keys),
                formula={name: str(x) for name, x in zip(m.channels, rep, strict=True) if x},
                cuts=constraints,
            )
        cut = frozenset(a.key for a in m.allowed if any(diff[i] and not e for i, e in a.errors))
        require(not cut.intersection(keys) and cut not in cuts, "Unexpected repeated obstruction")
        cuts.append(cut)
        constraints.append(
            dict(
                exact_tests=sorted(cut),
                direction={name: str(v) for name, v in zip(m.channels, diff, strict=True) if v},
            )
        )
    return dict(cost=None, cuts=constraints)


def direct_pair(m, lo, hi):
    """A common reported transcript, even when approximate separation is cheap."""
    a, b = m.value(lo), m.value(hi)
    t = (m.limit - a) / (b - a)
    alpha = min(t, 1 - t) / 2
    for action in m.allowed:
        for i, e in action.errors:
            gap = abs(hi[i] - lo[i])
            if gap:
                alpha = min(alpha, e / gap)
    if not alpha:
        return None
    return dict(
        low_mixture=str(t - alpha),
        high_mixture=str(t + alpha),
        center_mixture=str(t),
        claim_gap=str(2 * alpha * (b - a)),
        convention="Mix the best and worst networks from the parent with the listed weight on the worst. The center gives simultaneous reports for every permitted test.",
    )


def identify(receipt):
    """Construct an independently reproducible exact-decision cost certificate."""
    state = check(receipt)
    m = build(**receipt["inputs"])
    result = dict(
        objective="Always answer the literal <= claim correctly, even arbitrarily near the threshold. No indifference zone.",
        condition="Deterministic policies. Convex model, independent bounded report sets, additive costs. A zero error is an ideal exact channel.",
        remaining=m.budget,
        unit=m.price_unit,
        positive_error_only=[a.key for a in m.allowed if all(e > 0 for i, e in a.errors)],
    )
    if state["status"] in ("verified", "falsified"):
        result.update(status="settled", minimum=0, decision=state["status"])
    elif state["status"] != "ambiguous":
        result.update(
            status="inconsistent" if state["status"] == "inconsistent" else "unresolved",
            minimum=None,
        )
    else:
        worlds = state["witnesses"]
        low = m.validate(worlds["best"]["network"])
        high = m.validate(worlds["worst"]["network"])
        if not m.value(low) < m.limit < m.value(high):
            result.update(
                status="unresolved", minimum=None, reason="Strict prior crossing required"
            )
        else:
            outer = independent(structural(m))
            center = cover.crossing_center(m, (low, high))
            slack = all(abs(center[i] - v) < e for i, v, e in m.evidence)
            if slack:
                inner = outer
            else:
                feasible = [high]
                for pair in receipt["proof"]["portfolio"]["opponents"]:
                    feasible.extend(m.validate(w) for w in pair)
                inner = independent(
                    tuple(x - y for x, y in zip(v, low, strict=True)) for v in feasible
                )
            lower = cover_task(m, inner)
            upper = lower if inner == outer else cover_task(m, outer)
            lcost, ucost = lower["cost"], upper["cost"]
            if lcost == "infinite":
                status, value = "impossible", "infinite"
            elif lcost is not None and lcost == ucost:
                status, value = ("available" if lcost <= m.budget else "over_budget"), lcost
            else:
                status, value = "bracketed", None
            result.update(
                status=status,
                minimum=value,
                strict_interior_evidence=slack,
                affine_dimension=[len(inner), len(outer)],
                lower=lower,
                upper=upper,
                direct_pair=direct_pair(m, low, high),
                formula_offset=str(m.offset),
                interpretation="Invisible directions are normalized to unit task change. They need only be feasible locally near a threshold anchor. Formula coefficients multiply exact reports and the offset is added once.",
            )
    doc = plain(dict(format=FORMAT, parent=receipt["certificate_sha256"], result=result))
    doc["sha256"] = sha(doc)
    return doc


def check_identification(receipt, document):
    expected = identify(receipt)
    require(encode(document) == encode(expected), "Changed exact-measurement argument")
    return expected["result"]
