"""Minimum matched contrasts. The checker validates the proof DAG separately."""

from __future__ import annotations

from .io import encode, require, sha
from .reassessment import FORMAT, actual, compatible, document, initial, prepare


def plan(task):
    if not task.cold or actual(task, task.prior)["status"] != "counterexample":
        return None
    low, high, ceiling = initial(task)
    if not compatible(low, ceiling):
        return None
    need, sets = task.covers(high, ceiling)
    return cover(task, need, sets)


def cover(task, need, sets):
    pivots = {
        i: [j for j, m in sets.items() if m & (1 << i)]
        for i in range(len(task.slots))
        if need & (1 << i)
    }
    if not all(pivots.values()):
        return dict(selected=None, lower=[])
    done = {0: []}
    nodes = []

    def solve(mask):
        if mask in done:
            return done[mask]
        pivot = min((i for i in pivots if mask & (1 << i)), key=lambda i: (len(pivots[i]), -i))
        choices = [[j, *solve(mask & ~sets[j])] for j in pivots[pivot]]
        # Prefer more coverage, then later slots on equal lengths.
        best = min(choices, key=lambda v: (len(v), -(sets[v[0]] & mask).bit_count(), -v[0]))
        if len(nodes) >= 16384:
            raise ArithmeticError("Matched cover search exhausted")
        nodes.append(dict(mask=mask, pivot=pivot, bound=len(best)))
        done[mask] = best
        return best

    try:
        chosen = solve(need)
    except ArithmeticError:
        return None
    return dict(selected=chosen, lower=nodes)


def run(
    spec, ask, base, fixture, *, menu=None, report=None, prior=None, returns=None, previous=None
):
    task = prepare(spec, ask, base, fixture, menu=menu, report=report, prior=prior)
    if previous is not None:
        require(
            type(returns) is dict and type(returns.get("readings")) is list,
            "Supply the previous observations and one new contrast",
        )
        prefix = returns["readings"][:-1]
        past = dict(returns, readings=prefix) if prefix else None
        proof = previous["proof"]
        require(
            previous.get("format") == FORMAT
            and previous.get("inputs") == task.identity
            and previous.get("returns") == (sha(past) if past else None)
            and encode(document(task, proof, past)) == encode(previous)
            and previous["result"]["status"] == "request",
            "No matching outstanding contrast order",
        )
    else:
        require(returns is None, "Use the original order before adding a contrast")
        proof = plan(task)
    if task.retry:
        from .opportunity import assess

        # Each previous cover is immutable. Append a new opportunity only
        # after replaying the acquisition which unlocked it.
        proof = (
            dict(primary=proof["primary"], continuations=list(proof["continuations"]))
            if previous is not None
            else dict(primary=proof, continuations=[])
        )
        assess(task, proof, returns, solve=cover)
    return document(task, proof, returns)
