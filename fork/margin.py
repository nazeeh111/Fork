"""Price the evidence conflict in the original sensor units.

The returned lower bound covers all positive measures. The upper bound is
the actual extra component-wise error needed by an explicit realization.
There is no automatic edit of any declared error bar.
"""

from __future__ import annotations

from dataclasses import replace

from .check import NAMES, display
from .io import Q, encode, fields, natural, plain, q, require, sha
from .model import build, program
from .proof import bound

FORMAT = "fork.margin/1"


def system(m, kind):
    p = program(m, "feasible")
    if kind == "fit":
        return p
    require(kind in ("pass", "breach"), "Choose fit, pass or breach")
    sign = 1 if kind == "pass" else -1
    row = tuple(sign * x for x in m.claim)
    return replace(p, rows=(*p.rows, row), rhs=(*p.rhs, sign * (m.limit - m.offset)))


def residual(m, atoms, kind):
    v = m.predictions(atoms)
    val = m.value(v)
    require(
        kind == "fit"
        or (kind == "pass" and val <= m.limit)
        or (kind == "breach" and val > m.limit),
        "Witness on wrong side of limit",
    )
    errors = [(abs(v[i] - x) - e, m.channels[i]) for i, x, e in m.evidence]
    gap = max(Q(0), max((a for a, k in errors), default=Q(0)))
    active = sorted({k for a, k in errors if a == gap}) if gap else []
    return gap, val, active


def facts(m, kind, proof):
    p = system(m, kind)
    fields(proof, (), ("world", "dual"))
    lo = Q(0)
    hi = val = None
    active = []
    prices = []
    if "dual" in proof:
        dual = proof["dual"]
        lo = max(Q(0), -bound(p, dual))
        prices = tuple(map(q, dual["prices"][: 2 * len(m.evidence)]))
        require(sum(prices) <= 1, "Unnormalized error prices")
    if "world" in proof:
        hi, val, active = residual(m, proof["world"], kind)
        require(lo <= hi, "Contradictory discrepancy bounds")
    stressed = {}
    for j, (i, _, _) in enumerate(m.evidence):
        if not prices:
            break
        scale = sum(prices[2 * j : 2 * j + 2])
        if scale:
            stressed[m.channels[i]] = stressed.get(m.channels[i], Q(0)) + scale
    return plain(
        dict(
            purpose={
                "fit": "Fit all reports",
                "breach": "Find a strict violation",
                "pass": "Meet the limit",
            }[kind],
            status="attainable" if hi == 0 else "excluded" if lo > 0 else "unresolved",
            extra_error=[display(lo), display(hi, up=True)],
            lower_exact=str(lo),
            witness_claim_outer=[display(val), display(val, up=True)] if val is not None else None,
            limiting_channels=active,
            dual_weights={k: display(v) for k, v in stressed.items()},
            convention="Uniform additive radius for every observation, without changing the design or claim. For breach the dual uses the closed boundary and the example strictly violates.",
            unit="mOhm" if m.groups[0].mode != "generic" else "channel units. Use a common scale.",
        )
    )


def check_margin(document, **pins):
    fields(document, ("format", "inputs", "input_sha256", "kind", "proof", "result", "sha256"))
    require(
        document["format"] == FORMAT
        and sha({k: v for k, v in document.items() if k != "sha256"}) == document["sha256"],
        "Changed margin",
    )
    data = document["inputs"]
    fields(data, NAMES)
    require(
        sha(data) == document["input_sha256"]
        and all(k in NAMES and encode(data[k]) == encode(v) for k, v in pins.items()),
        "Wrong margin inputs",
    )
    result = facts(build(**data), document["kind"], document["proof"])
    require(encode(result) == encode(document["result"]), "Discrepancy failed replay")
    return result


def margin(design, claim, evidence, budget, *, kind="fit", grid=24, steps=12, diagnostics=None):
    """Distance to the feasible cone, or its intersection with the desired half-space."""
    import numpy as np

    from .search import Oracle, arrays, atoms, pricing, solve_lp

    require(max(natural(grid), natural(steps)) <= 256, "Search controls cannot exceed 256")
    data = plain(dict(design=design, claim=claim, evidence=evidence, budget=budget))
    m = build(**data)
    p = system(m, kind)
    count = 2 * len(m.evidence)
    oracle = Oracle(m, grid=grid, steps=steps)
    best = {}
    lo = Q(0)
    hi = None
    for _ in range(steps):
        cols, a, b, c = arrays(p, oracle.sites)
        # Every data inequality can draw on one common slack. Neither the
        # engineering threshold nor a capacity can draw on that slack.
        extra = np.r_[-np.ones(count), np.zeros(len(b) - count)]
        obj = np.r_[np.zeros_like(c), 1.0]
        t = b.copy()
        # Keep point witnesses away from active data walls when a fitting
        # interior exists. The dual always uses the unmodified evidence.
        t[:count] -= 5e-8
        if kind != "fit":
            t[count] -= 2e-7
        t[len(p.rows) :] *= 1 - 2e-8
        sol = solve_lp(obj, np.column_stack((a, extra)), t, oracle.stats)
        if not sol.success:
            sol = solve_lp(obj, np.column_stack((a, extra)), b, oracle.stats)
        if not sol.success:
            break
        w = plain(atoms(p, cols, sol.x[:-1])[0])
        try:
            radius = residual(m, w, kind)[0]
        except (ArithmeticError, ValueError):
            pass
        else:
            if hi is None or radius < hi:
                hi = radius
                best["world"] = w
        if hi == 0:
            break
        # Starting from floating point multipliers cannot establish a radius.
        # Rescale, then price the resulting rational kernel everywhere.
        mult = sol.ineqlin.marginals.copy()
        scale = max(1.0, -float(np.sum(mult[:count])))
        mult *= max(0, 1 - count * 1e-10) / scale
        try:
            cert, additions = pricing(p, mult, False, oracle.sites)
            require(sum(cert["prices"][:count]) <= 1, "Unnormalized prices")
            claim_bound = -bound(p, cert)
        except (ArithmeticError, ValueError):
            oracle.stats.failed_numerics += 1
            break
        if claim_bound > lo:
            lo = claim_bound
            best["dual"] = plain(cert)
        if (hi is not None and hi - lo <= Q(1, 50000)) or not additions:
            break
        for g, x in additions:
            t = min(g.hi, max(g.lo, Q(format(float(x), ".13g"))))
            if t not in oracle.sites[g]:
                oracle.sites[g].add(t)
                oracle.stats.candidate_poles += 1
        oracle.stats.exchange_steps += 1
    if diagnostics is not None:
        diagnostics.update(vars(oracle.stats))
    doc = dict(
        format=FORMAT,
        inputs=data,
        input_sha256=sha(data),
        kind=kind,
        proof=best,
        result=facts(m, kind, best),
    )
    doc["sha256"] = sha(doc)
    check_margin(doc, **data)
    return doc
