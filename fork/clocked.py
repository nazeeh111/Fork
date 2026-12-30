"""Certified earliest clock tick and necessary fixed readings at that tick.

The premise is a separate counterfactual clock. The lower proof for waiting
time covers every policy, including those reading all earlier samples.
"""

from __future__ import annotations

from itertools import combinations
from types import SimpleNamespace

from .io import encode, fields, items, natural, plain, q, require, sha
from .proof import point
from .step import Step
from .stream import check_stream, filter_from_dual, obstruction, problem

FORMAT = "fork.clock/1"


def replay(spec, proof):
    fields(proof, ("continuous", "prefix", "defeats", "upper"))
    c = Step(spec)
    low = obstruction(c, proof["continuous"])
    # The earliest clock tick might be later than the lower bound from
    # continuous time. A pair agreeing on all prior ticks improves the bound.
    floor = int(q(low["through_ms"]) // c.period) + 1
    if proof["prefix"] is not None:
        row = proof["prefix"]
        fields(row, ("until", "witness"))
        last = natural(row["until"])
        require(floor <= last < c.n, "Invalid prefix")
        point(problem(c, 1, list(range(2, last + 1))), row["witness"])
        floor = last + 1
    upper = proof["upper"]
    filt = None
    count = None
    clock = None
    if upper is not None:
        require(upper["scale"] == 1, "Not a pilot-period filter")
        filt = filter_from_dual(c, upper)
        clock = filt["samples"][-1]["tick"]
        count = len(filt["samples"])
        require(floor <= clock < c.n, "Invalid clock deadline")
    rows = items(proof["defeats"], 2048, allow_empty=True)
    require(not rows or floor == clock, "Check timing before count")
    covered = set()
    for r in rows:
        fields(r, ("ticks", "witness"))
        ticks = items(r["ticks"], 32)
        require(max(ticks) == clock, "A count witness must include the final tick")
        point(problem(c, 1, ticks), r["witness"])
        covered.add(tuple(ticks))
    least = 1
    if floor == clock:
        while least < count and all(
            (*early, clock) in covered for early in combinations(range(2, clock), least - 1)
        ):
            least += 1
    return plain(
        dict(
            question=sha(spec),
            earliest_tick_lower=floor,
            by_tick=clock,
            exact_deadline=floor == clock,
            fixed_reads_lower=least if floor == clock else None,
            fixed_reads_upper=count,
            exact_fixed_count=floor == clock and least == count,
            filter=filt,
            scope="Half-second or user-defined pilot clock. No read at the target. Time bounds cover adaptive strategies. Count bounds are for a fixed set at the proved earliest tick. No authorization.",
        )
    )


def check_clock(spec, doc):
    fields(doc, ("format", "proof", "result"))
    require(doc["format"] == FORMAT, "Unknown clock artifact")
    result = replay(spec, doc["proof"])
    require(encode(result) == encode(doc["result"]), "Changed clock recommendation")
    return result


def plan_clock(spec, stream, *, max_trials=512, diagnostics=None):
    from .search import Oracle, Stats

    require(natural(max_trials) <= 1536, "Too many clock searches")
    c = Step(spec)
    info = check_stream(spec, stream)
    require(info["continuous_obstruction"] is not None, "Continuous prefix pair needed")
    low = int(q(info["continuous_obstruction"]["through_ms"]) // c.period) + 1
    proof = dict(continuous=stream["proof"]["lower"], prefix=None, defeats=[], upper=None)
    stats = Stats()
    trials = 0

    def try_ticks(ticks):
        nonlocal trials
        trials += 1
        p = problem(c, 1, ticks)
        o = Oracle(SimpleNamespace(groups=p.groups), grid=30, steps=16)
        o.stats = stats
        r = o.solve(p, feasibility=True)
        if "empty" in r:
            d = r["empty"]
            pairs = zip(d["prices"][6::2], d["prices"][7::2], strict=True)
            active = [(k, w) for k, w in zip(ticks, pairs, strict=True) if any(map(q, w))]
            d["prices"] = d["prices"][:6] + [v for _, pair in active for v in pair]
            return dict(scale=1, ticks=[j for j, w in active], certificate=d), None
        return None, r.get("witness")

    for last in range(low, c.n):
        if trials >= max_trials:
            break
        ok, w = try_ticks(list(range(2, last + 1)))
        if ok is not None:
            proof["upper"] = ok
            break
        if w is not None:
            low = last + 1
            proof["prefix"] = dict(until=last, witness=w)
    if proof["upper"] and max(proof["upper"]["ticks"]) == low:
        for k in range(1, len(proof["upper"]["ticks"])):
            done = False
            for earlier in combinations(range(2, low), k - 1):
                if trials >= max_trials:
                    done = True
                    break
                subset = [*earlier, low]
                ok, w = try_ticks(subset)
                if ok:
                    proof["upper"] = ok
                    done = True
                    break
                if w is not None:
                    proof["defeats"].append(dict(ticks=subset, witness=w))
            if done:
                break
    if diagnostics is not None:
        diagnostics.update(searches=trials, lp_calls=stats.lp_calls)
    return dict(format=FORMAT, proof=proof, result=replay(spec, proof))


def as_monitor(spec, clock):
    """Re-use the same certified affine filter evaluator."""
    from .stream import FORMAT as sfmt
    from .stream import replay as recheck

    result = check_clock(spec, clock)
    require(result["filter"] is not None, "No proved readout")
    proof = dict(lower=clock["proof"]["continuous"], upper=clock["proof"]["upper"])
    return dict(format=sfmt, proof=proof, result=recheck(spec, proof))
