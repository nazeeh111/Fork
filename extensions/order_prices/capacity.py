"""Invert the measurement budget without assuming a cross-replica tolerance.

The response spread is measured in ohms internally. Each target can become
exposed once. Each allowed query-to-target edge can be lost once. Equality
belongs to the less expensive side. No voltage sampling grid is needed.
"""

from __future__ import annotations

from fork.io import Q, natural, plain, require, words

from .panel import LIMIT, SCOPE, allocate, assess, menus, prepare
from .transfer import above, milliohms, parse, plus

FORMAT = "fork.panel-capacity/1"


def cutoffs(groups, records, d, first, *, limit=LIMIT):
    """Include every possible upper endpoint of a surviving comparison."""
    events = {first}
    scanned = 0
    for group in groups:
        for row in group.members:
            cap = row.cap
            if not above(row.direct, cap) or not above(plus(row.top, d), cap):
                continue
            for v in (group.direct, plus(group.common, d)):
                if v is not None and cap - v >= first:
                    events.add(cap - v)
            for donor in group.members:
                if not donor.offered:
                    continue
                scanned += 1
                if scanned > limit:
                    return None
                task = records[donor.job].task
                meter = task.test(task.slots.index(donor.slot))
                ceiling = cap - 2 * meter.error / meter.read
                if donor.job == row.job:
                    if donor.top <= ceiling:
                        continue
                    last = ceiling - group.common
                else:
                    last = max(ceiling - donor.top, (ceiling - group.common) / 2)
                if last >= first:
                    events.add(last)
    return sorted(events)


def capacity(records, *, basis, costs, slack_mohm, budget):
    """Return a closed endpoint and the right-hand price, or an explicit limit."""
    words(basis)
    natural(budget, zero=True)
    require(set(records) == set(costs), "Prices must cover all verified jobs")
    for value in costs.values():
        natural(value)
    d = parse(slack_mohm)
    groups, wall, _ = prepare(records)
    first = Q(wall)
    remain = {name: r.remaining for name, r in records.items()}
    base = dict(
        format=FORMAT,
        basis=basis,
        scope=SCOPE,
        slack_mohm=milliohms(d),
        budget=budget,
        source=next(iter(records.values())).task.origin,
        inputs={
            name: dict(
                receipt=r.decision,
                profile=r.csv_hash,
                price=costs[name],
                job=r.task.identity,
                remaining=r.remaining,
            )
            for name, r in records.items()
        },
        minimum_reference_spread_mohm=1000 * first,
    )

    def compute(s):
        blocks = [(need, actions) for _, _, _, need, actions in menus(groups, records, costs, d, s)]
        doc = allocate(blocks, remain, s)
        status = doc["status"]
        cost = doc.get("cost")
        if status == "unresolved" and doc["lower_bound"] <= budget:
            return None, doc
        return status == "optimal" and cost <= budget, dict(
            status=status, cost=cost, lower_bound=doc.get("lower_bound")
        )

    def uncertainty():
        return plain(
            dict(
                **base,
                status="unresolved",
                reason="Search limit reached. No exact capacity reported.",
            )
        )

    def success(s, **extra):
        receipt = assess(
            records,
            basis=basis,
            costs=costs,
            slack_mohm=slack_mohm,
            spread_mohm=milliohms(s),
            budget=budget,
        )
        require(receipt["status"] in ("retained", "needs_evidence"), "Invalid capacity witness")
        return plain(
            dict(
                **base,
                status="priced",
                maximum_spread_mohm=milliohms(s),
                supporting_quote=receipt,
                **extra,
            )
        )

    infinite, failed = compute(None)
    if infinite:
        return success(None)
    valid, initial = compute(first)
    if valid is False:
        return plain(dict(**base, status="insufficient", at_minimum=initial))
    if valid is None or infinite is None:
        return uncertainty()
    levels = cutoffs(groups, records, d, first)
    if levels is None:
        return uncertainty()
    # Find the first unaffordable right-closed interval. Lack of a
    # reference below the compatibility wall never counts as success.
    left, right = 0, len(levels)
    while right - left > 1:
        mid = (left + right) // 2
        ok, detail = compute(levels[mid])
        if ok is None:
            return uncertainty()
        if ok:
            left = mid
        else:
            right, failed = mid, detail
    return success(
        levels[left],
        strictly_above=dict(
            through_mohm=milliohms(levels[right]) if right < len(levels) else "unlimited", **failed
        ),
    )
