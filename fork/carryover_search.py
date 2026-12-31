"""Generate small, independently replayable contrast plans.

The finite game only proposes spectra or weights. Extend the game at an
exact violating retention until a spectrum fits or a polynomial proves
that no mixture can fit. A search cap returns no decision.
"""

from __future__ import annotations

from contextlib import suppress
from functools import lru_cache

from .carryover import FORMAT, evaluate, intervals, prepare, records
from .io import Q, plain, q, require, sha
from .poly import evaluate as value
from .retention import combined, failure, modes, order, positive_point, score


def game(rows, grid):
    """Solve max_p min_i E_p[row_i] on this grid.

    With M larger than every entry, maximize sum z subject to
    (M - row) z <= 1, z >= 0. Normalize z and the slack shadow prices
    to obtain the column and row strategies. The origin is feasible.
    """
    matrix = [[value(d, r) for r in grid] for d in rows]
    shift = max(map(max, matrix)) + Q(1)
    n = len(grid)
    m = len(rows)
    basis = list(range(n, n + m))
    a = []
    for i, row in enumerate(matrix):
        a.append([*(shift - x for x in row), *(Q(i == j) for j in range(m)), Q(1)])
    goal = [Q(1)] * n + [Q(0)] * (m + 1)
    for _ in range(1024):
        entering = next((j for j, v in enumerate(goal[:-1]) if v > 0), None)
        if entering is None:
            total = -goal[-1]
            require(total > 0, "The finite game must have a positive solution")
            z = [Q(0)] * n
            for index, row in zip(basis, a, strict=True):
                if index < n:
                    z[index] = row[-1] / total
            return tuple((r, x) for r, x in zip(grid, z, strict=True) if x), tuple(
                -x / total for x in goal[n:-1]
            )
        _, _, i = min(
            (row[-1] / row[entering], basis[i], i) for i, row in enumerate(a) if row[entering] > 0
        )
        cut = [x / a[i][entering] for x in a[i]]
        for j, row in enumerate([*a, goal]):
            if i != j and (coef := row[entering]):
                row[:] = [v - coef * x if x else v for v, x in zip(row, cut, strict=True)]
        a[i] = cut
        basis[i] = entering
    raise ArithmeticError("Finite game pivot budget exhausted")


def compact(values):
    """Emit only numbers the independent reader can parse."""
    if any(
        len(str(v)) >= 245 or max(v.numerator.bit_length(), v.denominator.bit_length()) > 1024
        for v in values
    ):
        raise ArithmeticError("Rational witness is too long")


@lru_cache(maxsize=4096)
def separate(rows, limits):
    a, b = limits
    if not rows:
        return ((a, Q(1)),), None
    # Cheap exact exits for a failed single comparison or one mode.
    grid = {a, b, (a + b) / 2}
    for r in sorted(grid):
        if all(value(row, r) > 0 for row in rows):
            return ((r, Q(1)),), None
    for i, row in enumerate(rows):
        if positive_point(row, a, b) is None:
            return None, tuple(Q(i == j) for j in range(len(rows)))
    for _ in range(36):
        atoms, lam = game(rows, sorted(grid))
        if min(score(row, atoms) for row in rows) > 0:
            compact(v for pair in atoms for v in pair)
            return atoms, None
        challenger = positive_point(combined(rows, lam), a, b)
        if challenger is None:
            compact(lam)
            return None, lam
        require(challenger not in grid, "Dual strategy failed on its own grid")
        compact((challenger,))
        grid.add(challenger)
    raise ArithmeticError("Relaxation exchange limit")


def classify(job, boxes):
    if any(lo > hi for _, lo, hi in boxes):
        return dict(kind="inconsistent", proof=None)
    rows = order(boxes)
    compatible, excluded = separate(rows, job.limits)
    if excluded is not None:
        return dict(kind="inconsistent", proof=excluded)
    comparisons = []
    for slot, term, allowance in job.targets():
        d, _ = failure(rows, term, allowance, boxes)
        bad, weights = separate(d, job.limits)
        if bad is not None:
            return dict(kind="opponent", proof=dict(slot=slot, modes=bad))
        comparisons.append(weights)
    return dict(kind="safe", proof=dict(modes=compatible, comparisons=comparisons))


def blocked(job, witness):
    """All probes which can share this violation along the +error branch."""
    atoms = modes(plain(witness["modes"]), job.limits)
    j = witness["slot"] - 1
    threshold = (job.level - job.upper[j]) / job.profile[j]
    at = score(job.exposures[j], atoms)
    return sum(
        1 << i
        for i, t in enumerate(job.probes)
        if 2 * t.error / t.read > threshold or score(t.stress, atoms) < at
    )


def purchase(job):
    masks = sorted(
        (m for m in range(1 << len(job.probes)) if m.bit_count() <= job.count),
        key=lambda m: (job.bill(m), m.bit_count(), job.names(m)),
    )
    failures = {}
    undecided = []
    for mask in masks:
        if any(mask & v == mask for v in failures):
            continue
        try:
            z = classify(job, intervals(job.tests(mask)))
        except ArithmeticError:
            undecided.append(mask)
            continue
        if z["kind"] == "safe":
            if any(
                job.bill(m) < job.bill(mask) and not any(m & v == m for v in failures)
                for m in undecided
            ):
                return None
            return dict(
                tests=job.names(mask), sufficient=z["proof"], refutations=list(failures.values())
            )
        require(z["kind"] == "opponent", "A zero-resistance report must fit the reference")
        others = blocked(job, z["proof"])
        require(others & mask == mask, "Lost a test in the lower bound")
        failures = {m: f for m, f in failures.items() if m & others != m}
        failures[others] = dict(set=job.names(others), failure=z["proof"])
    if any(not any(m & v == m for v in failures) for m in undecided):
        return None
    return dict(tests=None, sufficient=None, refutations=list(failures.values()))


def run(spec, ask, base, probes, *, menu=None, report=None, returns=None, previous=None):
    """Use an existing order for each next acquisition, never reprice spent tests."""
    job = prepare(spec, ask, base, probes, menu=menu, report=report)
    if previous is not None:
        from .carryover import check

        require(
            type(returns) is dict and type(returns.get("readings")) is list,
            "Supply one more contrast and the previous readings",
        )
        prefix = returns["readings"][:-1]
        prior = dict(returns, readings=prefix) if prefix else None
        before = check(spec, ask, base, probes, previous, menu=menu, report=report, returns=prior)
        require(before["status"] == "request", "No outstanding contrast request")
        plan = previous["proof"]["plan"]
        stages = list(previous["proof"]["stages"])
    else:
        require(returns is None, "Bind acquired contrasts to the issued decision with --using")
        plan = None
        if job.attained:
            with suppress(ArithmeticError):
                if job.rig is None:
                    plan = plain(purchase(job))
                else:
                    from .conditioning import design

                    plan = plain(design(job))
        stages = []
    if plan is not None:
        tests = (
            job.rig.probes(plan["steps"])
            if job.rig is not None
            else job.tests(job.mask(plan["tests"] or []))
        )
        rows = records(job, returns, sha([job.identity, plan]), tests)
        if rows and "abort" in rows[-1]:
            stages.append(None)
        else:
            boxes = intervals(tests[: len(rows)], [q(r["contrast_mv"]) for r in rows])
            try:
                stages.append(classify(job, boxes))
            except ArithmeticError:
                stages.append(None)
    proof = plain(dict(plan=plan, stages=stages))
    return dict(
        format=FORMAT,
        inputs=job.identity,
        returns=sha(returns) if returns is not None else None,
        proof=proof,
        result=evaluate(job, proof, returns),
    )
