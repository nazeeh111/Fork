"""Reprice a submitted RMS load for any unmodeled passive series network.

A certificate of a bound for the original model also gives a valid bound
for every component radius. This step needs no search or numerical solver.
"""

from __future__ import annotations

from copy import deepcopy

from .check import display
from .io import Q, encode, fields, plain, q, require, sha
from .model import dot, program
from .proof import replay
from .stress import data


def support(p, cert):
    prices = tuple(q(z) for z in cert["prices"])
    residual = p.objective
    if prices:
        residual = tuple(
            v - dot(prices, c) for v, c in zip(p.objective, zip(*p.rows, strict=True), strict=True)
        )
    return sum(max(x, Q(0)) if j % 2 == 0 else abs(x) for j, x in enumerate(residual))


def scale(ceiling, limit):
    """Largest integral number of basis points admitted by a linear loss bound."""
    lo, hi = 0, 10001
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if ceiling * mid**2 <= limit * 10**8:
            lo = mid
        else:
            hi = mid
    return lo


def harden(receipt, radius):
    m, hz = data(receipt)
    inp = receipt["inputs"]
    require(
        inp["claim"]["kind"] == "loss" and m.limit > 0, "Requires a positive dissipation budget"
    )
    eps = q(radius)
    require(eps >= 0, "Specify a nonnegative series-correction budget in mOhm")
    p = program(m, "max")
    cert = receipt["proof"]["max"]
    point, upper, _ = replay(p, cert)
    require(
        None not in (point, upper), "Need both an explicit world and a universal upper certificate"
    )
    a = support(p, cert["bound"])
    ceiling = upper + eps * a
    # The passive interpolation theorem attains any strictly positive real
    # vector with zero imaginary entries. Respect all upper measurement walls.
    v = m.validate(cert["witness"][0])
    perturb = [eps if j % 2 == 0 else Q(0) for j in range(len(v))]
    for i, y, e in m.evidence:
        if i % 2 == 0:
            perturb[i] = min(perturb[i], y + e - v[i])
    if min(perturb[::2]) <= 0:
        perturb = [Q(0)] * len(v)
    y = tuple(x + d for x, d in zip(v, perturb, strict=True))
    require(
        all(abs(y[i] - val) <= e for i, val, e in m.evidence),
        "Witness conflicts with the observations",
    )
    lower = m.value(y)
    require(point <= lower <= ceiling, "Incompatible stress bounds")
    safe, possible = scale(ceiling, m.limit), scale(lower, m.limit)
    design = deepcopy(inp["design"])
    port = design["plant"]
    port["load_rms_A"] = {k: str(q(x) * safe / 10000) for k, x in port["load_rms_A"].items()}
    # The new independent envelope is carried by this receipt. An ordinary
    # verification of the revised design alone would drop this requirement.
    doc = plain(
        dict(
            format="fork.harden/1",
            parent=receipt["certificate_sha256"],
            radius_mohm=str(eps),
            old_load_worst_mw=[display(lower), display(ceiling, up=True)],
            nominal_upper_mw=display(upper, up=True),
            sensitivity_mw_per_mohm=display(a, up=True),
            sensitivity_exact=str(a),
            possible_series_real_mohm={
                str(f): str(x) for f, x in zip(hz, perturb[::2], strict=True)
            },
            basis_points=safe,
            upper_basis_points=possible,
            largest_proved=safe == possible,
            revised_ceiling_mw=display(ceiling * safe**2 / 10**8, up=True),
            design=design if safe else None,
            scope="Preserve the operating condition and assume one unknown passive port in series. At each listed tone its real and imaginary components are bounded in absolute value by the stated radius. This is a design assumption, independent of the measurement errors. Retain this receipt when revising the load.",
        )
    )
    doc["sha256"] = sha(doc)
    return doc


def check_harden(receipt, artifact, *, radius=None):
    fields(
        artifact,
        (
            "format",
            "parent",
            "radius_mohm",
            "old_load_worst_mw",
            "nominal_upper_mw",
            "sensitivity_mw_per_mohm",
            "sensitivity_exact",
            "possible_series_real_mohm",
            "basis_points",
            "upper_basis_points",
            "largest_proved",
            "revised_ceiling_mw",
            "design",
            "scope",
            "sha256",
        ),
    )
    pinned = artifact["radius_mohm"] if radius is None else radius
    recomputed = harden(receipt, pinned)
    require(encode(recomputed) == encode(artifact), "Design or series guarantee changed")
    return recomputed
