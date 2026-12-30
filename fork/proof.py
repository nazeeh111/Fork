"""Small trusted kernel. Linear inequalities over arbitrary nonnegative measures.

No optimizer imports. A finite support is evidence for existence only. A bound
must cover the entire continuous domain, including between search samples.
"""

from __future__ import annotations

from .io import Q, fields, items, q, require
from .model import compose, dot, response
from .poly import dominates


def point(problem, witness):
    w = items(witness, 2)
    require(len(w) == problem.worlds, "Wrong number of alternative worlds")
    vector = sum((response(problem.groups, problem.n, atoms) for atoms in w), ())
    for row, bound in zip(problem.rows, problem.rhs, strict=True):
        require(dot(row, vector) <= bound, "Infeasible network or incompatible reports")
    return dot(problem.objective, vector) + problem.offset


def combinations(problem, prices, empty):
    """Return the coefficient function to be bounded on each independent block."""
    vector = [Q(0)] * len(problem.objective) if empty else list(problem.objective)
    for row, price in zip(problem.rows, prices, strict=True):
        if price:
            for j, v in enumerate(row):
                if v:
                    vector[j] -= price * v
    for i in range(problem.worlds):
        c = vector[i * problem.n : (i + 1) * problem.n]
        for g in problem.groups:
            yield g, compose(g, c)


def bound(problem, certificate, *, empty=False):
    fields(certificate, ("prices", "caps", "upper"))
    prices = tuple(map(q, items(certificate["prices"], 8192, allow_empty=True)))
    caps = tuple(map(q, items(certificate["caps"], 128)))
    require(
        len(prices) == len(problem.rows) and all(v >= 0 for v in prices),
        "Illegal constraint multiplier",
    )
    require(
        len(caps) == len(problem.groups) * problem.worlds and all(x >= 0 for x in caps),
        "Illegal cone cap",
    )
    total = dot(prices, problem.rhs) + (0 if empty else problem.offset)
    for (g, k), m in zip(combinations(problem, prices, empty), caps, strict=True):
        require(dominates(k, g.lo, g.hi, m), f"Unproved continuum bound for {g.name}")
        total += m * g.cap
    require(total == q(certificate["upper"]), "Incorrect dual bound")
    if empty:
        require(total < 0, "No strict contradiction")
    return total


def replay(problem, claim):
    """Return (primal lower, dual upper, contradiction). Empty evidence is allowed."""
    fields(claim, (), ("witness", "bound", "empty"))
    if "empty" in claim:
        require(len(claim) == 1, "Conflicting proof types")
        bound(problem, claim["empty"], empty=True)
        return None, None, True
    lower = point(problem, claim["witness"]) if "witness" in claim else None
    upper = bound(problem, claim["bound"]) if "bound" in claim else None
    if upper is not None and lower is not None:
        require(lower <= upper, "Primal exceeds dual")
    return lower, upper, False
