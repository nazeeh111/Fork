"""Exact range of drift compatible with the CSV reference class and budget."""

from fractions import Fraction as F
from math import lcm

from fork.io import plain, require, sha

from .check import check
from .engine import number, parse, solve
from .fixture import table


def guard_floor(model, rows):
    """Project the guarded intervals onto the meter correction at each epoch."""
    boxes = []
    for row in rows:
        x, z = row["left"], row["right"]
        if not x.startswith("site."):
            continue
        low = max(model.lo[z], model.lo[x] - number(row["upper"]))
        cap = min(model.hi[x], model.guard[x])
        high = min(model.hi[z], cap - number(row["lower"]))
        if cap < model.lo[x] or low > high:
            return None
        boxes.append((low, high))
    return max(
        [
            F(0),
            *(
                (lo - hi) / abs(i - j)
                for i, (lo, _) in enumerate(boxes)
                for j, (_, hi) in enumerate(boxes)
                if i != j and lo > hi
            ),
        ]
    )


def scale(model):
    values = [*model.lo.values(), *model.hi.values(), *model.target.values(), *model.guard.values()]
    values.extend(w for _, _, w in model.arcs)
    values.extend(row["error"] for row in model.allowed.values())
    return lcm(*(v.denominator for v in values))


def window(text, meter, jumps=0):
    base = table(text, meter)
    m = parse(base)
    output = dict(
        format="fork.drift-window/1",
        source=base["source"],
        units=base["units"],
        budget=base["budget"],
        jumps=jumps,
        inputs=sha(base),
        declared_step=number(meter["step"]),
        scope="Conditional sensitivity only. The data do not establish a drift tolerance or permission.",
    )
    limit = 128 if jumps else 192
    if len(m.lo) > 2 * limit:
        return plain(
            dict(**output, status="unresolved", reason=f"Window supports at most {limit} sites")
        )
    floor = guard_floor(m, base["links"])
    output.update(first_feasible=floor)
    if floor is None:
        return plain(dict(**output, status="no_reference"))
    # Scale all intercepts to integers. Each shortest path uses at most n-1
    # variable links. A propagated reference report uses at most two paths.
    d = scale(m)
    bound = 2 * len(m.lo)
    high = 2 * number(meter["offset"])
    if (high * d).numerator.bit_length() > 80 or d.bit_length() > 128:
        return plain(dict(**output, status="unresolved", reason="Use a coarser metrology grid"))
    output.update(scale=d, slope_bound=bound)
    calls = 0

    def quote(step, challenge=None):
        nonlocal calls
        calls += 1
        job = table(text, dict(meter, step=str(step)))
        if jumps:
            from .jumps import quote as jump_quote

            plan = jump_quote(job, step, jumps, challenge)
        else:
            plan = solve(job, challenge=challenge)
        if plan["status"] == "unresolved":
            raise TimeoutError
        if not jumps:
            check(job, plan, challenge=challenge)
        return plan

    def fits(plan):
        return plan["status"] in ("covered", "needs_evidence")

    try:
        start = quote(floor)
        if not fits(start):
            return plain(dict(**output, status="no_affordable_step", at_floor=start, queries=calls))
        end = quote(high)
        if fits(end):
            return plain(dict(**output, status="unlimited", at_saturation=end, queries=calls))
        left, right = floor * d, high * d
        while (right - left) * bound**2 >= 1:
            mid = (left + right) / 2
            if fits(quote(mid / d)):
                left = mid
            else:
                right = mid
        # Unique rational of denominator <= bound in [left,right).
        last = ((left + right) / 2).limit_denominator(bound)
        require(left <= last < right, "Missed exact transition")
        edge = quote(last / d)
        beyond = quote(right / d, edge["batch"])
        require(
            fits(edge) and not fits(beyond) and beyond["challenge"]["violates"],
            "Invalid boundary witnesses",
        )
        return plain(
            dict(
                **output,
                status="bounded",
                last_affordable=last / d,
                at_boundary=edge,
                just_above=right / d,
                above_boundary=beyond,
                queries=calls,
            )
        )
    except TimeoutError:
        return plain(
            dict(**output, status="unresolved", reason="Cover search exhausted", queries=calls)
        )
