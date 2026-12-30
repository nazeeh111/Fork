"""Analytical certificate generator for loaded step responses.

No numerical solver is needed. Tangent bounds are rounded outward, then checked
independently over the full relaxation interval by fork.proof.
"""

from __future__ import annotations

from .check import seal
from .io import Q, plain, q, require
from .model import build, dot, program
from .poly import up
from .step import Step, decision


def h(n, x):
    if x == 1:
        return Q(n)
    return (1 - x**n) / (1 - x)


def dh(n, x):
    if x == 1:
        return Q(n * (n - 1), 2)
    return (h(n, x) - n * x ** (n - 1)) / (1 - x)


def inverse(n, z, bits=40):
    require(1 <= z <= n, "Outside geometric response range")
    if z in (1, n):
        return (Q(z == n),) * 2
    lo, hi = Q(0), Q(1)
    for _ in range(bits):
        x = (lo + hi) / 2
        v = h(n, x)
        if v == z:
            return x, x
        if v > z:
            hi = x
        else:
            lo = x
    return lo, hi


def tangent(n, j, x, *, upper):
    """Bound h_j by c + d h_n from above or below using one tangent.

    Round both coefficients outward. The small strict slack allows the
    polynomial verifier to finish even near a double root.
    """
    d = dh(j, x) / dh(n, x)
    c = h(j, x) - d * h(n, x)
    eps = Q(1, 10**11)
    if upper:
        return up(c) + eps, up(d)
    return -up(-c) - eps, -up(-d)


def atom(x, mass):
    return [["relax", x, mass]] if mass else []


def ends(mass, reading, j):
    ramp = (reading - mass) / (j - 1)
    return atom(0, mass - ramp) + atom(1, ramp)


def proof(p, a, b=None, *, empty=False):
    """Dual for a signed combination of pilot and optional second observation."""
    prices = []
    for coef in [a] if b is None else [a, b]:
        prices.extend([max(-coef, 0), max(coef, 0)])
    require(len(prices) == len(p.rhs), "Wrong step proof arity")
    caps = [int(g.name == "discrepancy" and p.objective[-1] > 0 and not empty) for g in p.groups]
    bound = (
        dot(prices, p.rhs)
        + (0 if empty else p.offset)
        + sum(v * g.cap for v, g in zip(caps, p.groups, strict=True))
    )
    return dict(prices=prices, caps=caps, upper=bound)


def _shared(case, j, x, mass, need):
    """If extrema are reversed, blend a passing witness toward the low pilot."""
    v = mass * h(j, x)
    e = q(case.actions[j]["error_mv"])
    if v <= need + 2 * e:
        return atom(x, mass)
    # A coarse bracketing root also permits exact mixing for a noiseless test.
    if not e:
        z = case.p / case.h
        alt = Q(0) if z <= 1 else inverse(case.n, z, bits=max(8, 300 // j))[0]
        m = min(case.h, case.p)
        if m * h(j, alt) >= need:
            x, mass, v = alt, m, m * h(j, alt)
    frac = (need - case.l) / (v - case.l)
    if e:
        frac = up(frac, 10**20)
    try:
        w0 = q(str(case.l * (1 - frac)))
        wx = q(str(mass * frac))
    except ValueError:
        return atom(x, mass)
    return atom(0, w0) + atom(x, wx)


def project(case, j, x):
    """Generate the two one-sided measurement bounds and a pair of feasible worlds."""
    p, f, n = case.p, case.f, case.n
    left, right = case.problems(j)
    if p <= case.h:
        cap = proof(left, Q(0), Q(1))
        mass = p
    else:
        a, b = tangent(n, j, x, upper=True)
        cap = proof(left, a, b)
        mass = case.h
    alpha = Q(j - 1, n - 1)
    coeff = max(
        ((Q(1), Q(0)), (1 - alpha, alpha), (Q(0), Q(j, n))), key=lambda c: c[0] * case.l + c[1] * f
    )
    mass2 = max(case.l, f / n)
    u = ends(mass2, max(f, mass2), n)
    need = mass2 + (max(f, mass2) - mass2) * alpha
    w = _shared(case, j, x, mass, need)
    return dict(
        step=j,
        **{
            "pass": dict(bound=cap, witness=[w]),
            "fail": dict(bound=proof(right, -coeff[0], -coeff[1]), witness=[u]),
        },
    )


def plan(spec):
    c = Step(spec)
    proofs = []
    if not c.trivial:
        x = Q(0) if c.p <= c.h else inverse(c.n, c.p / c.h)[0]
        proofs = plain([project(c, j, x) for j in c.allowed])
    return dict(format="fork.pulse-plan/1", proof=proofs, result=decision(c, proofs))


def _profile(j, n, lo, hi, b, d):
    """Return two support functions and feasible networks for the intersection."""
    if d >= j * hi:
        top = (Q(n), Q(0), atom(1, hi))
    elif d >= j * lo:
        top = (Q(0), Q(n, j), atom(1, d / j))
    else:
        k = Q(n - 1, j - 1)
        top = (1 - k, k, ends(lo, d, j))
    if b <= hi:
        a, c = (Q(-1), Q(0)) if lo >= b else (Q(0), Q(-1))
        bot = (a, c, atom(0, max(lo, b)))
    else:
        xl, xh = inverse(j, b / hi)
        alpha, beta = tangent(j, n, xl, upper=False)
        if hi * h(j, xh) <= d:
            witness = atom(xh, hi)
        else:
            # Report may be exact. Match it by a rational two-mode mixture.
            u, v = inverse(j, b / hi, bits=max(8, 280 // j))
            if u == v:
                witness = atom(v, hi)
            else:
                light = (b - hi * h(j, u)) / (h(j, v) - h(j, u))
                try:
                    witness = atom(u, q(str(hi - light))) + atom(v, q(str(light)))
                except ValueError:
                    witness = ends(hi, b, j)
        bot = (-alpha, -beta, witness)
    return top, bot


def endpoint(spec, sample=None):
    """Emit an ordinary, independently checkable zero-margin claim certificate."""
    s = Step(spec)
    data = s.inputs(sample)
    m = build(**data)
    mx, mn = program(m, "max"), program(m, "min")
    portfolio = dict(opponents=[], selected=[], separation=None)

    def reject(a, b):
        return seal(
            data,
            dict(
                prefix=[], max={"empty": proof(mx, a, b, empty=True)}, min={}, portfolio=portfolio
            ),
        )

    if s.h < 0:
        return reject(Q(1), None if sample is None else Q(0))
    if sample is None:
        upper = (Q(s.n), None, atom(1, s.h))
        lower = (Q(-1), None, atom(0, s.l))
    else:
        j = sample["step"]
        _, v, e = m.evidence[1]
        b, d = v - e, v + e
        if d < s.l:
            return reject(Q(-1), Q(1))
        if b > j * s.h:
            return reject(Q(j), Q(-1))
        upper, lower = _profile(j, s.n, s.l, s.h, b, d)
    a, b, u = upper
    c, d, w = lower
    if s.error:
        u = [*u, ["discrepancy", 0, 2 * s.error]]
    return seal(
        data,
        dict(
            prefix=[],
            max=dict(witness=[u], bound=proof(mx, a, b)),
            min=dict(witness=[w], bound=proof(mn, c, d)),
            portfolio=portfolio,
        ),
    )
