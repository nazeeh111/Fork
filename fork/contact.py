"""Compile a contact price into the generic one- and two-world proof language.

Only the generator knows the closed-form solution. Standard certificate checking
does not call this module, the specialized price calculator or any optimizer.
"""

from __future__ import annotations

from itertools import chain, combinations

from .check import check, seal
from .expand import compile_series
from .frontier import example, frontier, parse, path
from .io import Q, plain, q, require
from .model import build, dot, program
from .poly import at
from .proof import bound, point
from .proof import combinations as residuals


def all_subsets(items):
    return chain.from_iterable(combinations(items, n) for n in range(len(items) + 1))


def maximal_cheaper(m, fee):
    if fee == "infinite":
        yield [a.key for a in m.allowed]
        return
    require(len(m.allowed) <= 14, "Certificate extraction is limited to 14 permitted tests")
    for batch in all_subsets(m.allowed):
        cost = sum(a.cost for a in batch)
        if cost < fee and all(a in batch or a.cost + cost >= fee for a in m.allowed):
            yield [a.key for a in batch]


def network(t, r, correction):
    params = {"R": r, "L": t.trace}
    net = [[g.name, 1, params[g.mode]] for g in t.m.groups if params[g.mode]]
    net.extend([f"Residual.{2 * i}", 0, h] for i, h in enumerate(correction) if h)
    return plain(net)


def exact_bound(p, prices):
    # These residuals are constant or affine. The verifier nevertheless
    # proves the resulting inequality on the entire latent interval.
    caps = [max(Q(0), at(k, g.lo), at(k, g.hi)) for g, k in residuals(p, prices, False)]
    upper = (
        p.offset
        + dot(prices, p.rhs)
        + sum(g.cap * u for g, u in zip(p.groups * p.worlds, caps, strict=True))
    )
    cert = plain(dict(prices=prices, caps=caps, upper=upper))
    bound(p, cert)
    return cert


def charge_pilot(t, prices, amount, *, upper, world=0):
    n = len(t.m.evidence)
    for j, (i, v, e) in enumerate(t.m.evidence):
        if i % 2:
            continue
        if (upper and v + e == t.b) or (not upper and v - e == t.a):
            prices[2 * (world * n + j) + int(upper)] += amount
            return
    # The contact's capacity is used directly in exact_bound when it
    # supplies the upper pilot restriction.
    require(
        upper and any(g.mode == "R" and g.cap == t.b for g in t.m.groups), "Pilot bound missing"
    )


def extreme(t, m, rho, largest):
    p = program(m, "max" if largest else "min")
    prices = [Q(0)] * len(p.rows)
    if largest or t.a > rho:
        charge_pilot(t, prices, sum(m.claim), upper=largest)
    base = t.b if largest else max(Q(0), t.a - rho)
    # The pilot coordinates can independently take their low or high contact
    # values. Loaded coordinates are unobserved in the contact theorem.
    h = [
        (rho if largest else Q(0)) if m.claim[2 * i] else (Q(0) if largest else t.a - base)
        for i in range(len(t.frequencies))
    ]
    primal = [network(t, base, h)]
    dual = exact_bound(p, prices)
    require(point(p, primal) == q(dual["upper"]), "Expected exact endpoint attainment")
    return dict(witness=primal, bound=dual)


def common_gap(t, m, rho, chosen):
    p = program(m, "pair", chosen)
    prices = [Q(0)] * len(p.rows)
    common, diameters = path(t, chosen)
    # The first synthetic row for a purchased coordinate is -low + high.
    rows = {}
    k = 4 * len(m.evidence) + 2
    for key in chosen:
        for i, e in m.action(key).errors:
            if i % 2 == 0 and (i not in rows or rows[i][0] > 2 * e):
                rows[i] = (2 * e, k)
            k += 2
    require(k == len(prices), "Unexpected inequality indexing")
    off = Q(0)
    for (tone, w), limit in zip(t.load, diameters, strict=True):
        if limit is None or limit > common + 2 * rho:
            off += w
        else:
            prices[rows[2 * tone][1]] += w
    if off:
        cheapest = next((index for e, index in rows.values() if e == common), None)
        if cheapest is not None:
            prices[cheapest] += off
        else:
            charge_pilot(t, prices, off, upper=False)
            charge_pilot(t, prices, off, upper=True, world=1)
    return dict(bound=exact_bound(p, prices))


def compile_price(receipt, radius):
    """No solver calls. Emit a conventional fork.certificate/1 with a tight price."""
    t = parse(receipt)
    rho = q(radius)
    require(rho >= 0, "Specify a nonnegative allowance")
    summary = frontier(receipt, radius=rho)["query"]["selection"]
    expected = summary["minimum"]
    require(expected is not None, "Radius outside the proved part of the curve")
    inputs = compile_series(receipt, rho) if rho else receipt["inputs"]
    m = build(**inputs)
    nominal = network(t, t.center, [Q(0)] * len(t.frequencies))
    levels = []
    for stage in m.stages[:-1]:
        small = m.stage(stage)
        # Prefix feasibility is a separate question when R and L do not
        # appear at the same stage. Never infer a prefix from the whole model.
        try:
            small.validate(nominal)
        except ValueError:
            levels.append({})
        else:
            levels.append(dict(witness=[nominal]))
    high = extreme(t, m, rho, True)
    low = extreme(t, m, rho, False)
    chosen = sorted(summary.get("batch", []))
    opposing = []
    proof = dict(
        prefix=levels,
        max=high,
        min=low,
        portfolio=dict(opponents=opposing, selected=[], separation=None),
    )
    if q(high["bound"]["upper"]) > m.limit and -q(low["bound"]["upper"]) <= m.limit:
        for keys in maximal_cheaper(m, expected):
            pair = example(t, rho, keys)
            worlds = [
                network(t, pair[label]["resistance_mohm"], pair[label]["series_real_mohm"])
                for label in ("low", "high")
            ]
            opposing.append(worlds)
            require(len(opposing) <= 512, "Witness pack limit")
        if expected != "infinite":
            proof["portfolio"].update(selected=chosen, separation=common_gap(t, m, rho, chosen))
    out = seal(inputs, proof)
    result = check(out, **inputs)
    p = result["plan"]
    require(
        p["adaptive_lower"] == p["fixed_lower"] == expected,
        "The generic checker did not confirm the price",
    )
    require(expected in (0, "infinite") or p["fixed_minimum"] == expected, "Price not established")
    return out
