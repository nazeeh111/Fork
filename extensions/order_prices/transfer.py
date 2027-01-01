"""Exact repeat prices under a bound on response differences across jobs.

Accounting is for one response per normalized history per job. No grants
are created. The archived illustration uses a common simulated read fixture.
"""

from __future__ import annotations

from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations

from fork.io import plain, q, require, sha

from .calculate import data, prices, saved

ERROR = F(3, 10000)  # ±0.003 mV on the complete contrast at 10 mA
LIMIT = F(17)


def plus(a, b):
    return None if a is None or b is None else a + b


def least(*values):
    return min((v for v in values if v is not None), default=None)


def above(v, b):
    return v is None or v > b


def parse(text):
    if text == "unlimited":
        return None
    value = q(text)
    require(value >= 0, "Use nonnegative milliohms or unlimited")
    return value / 1000


def milliohms(value):
    return "unlimited" if value is None else 1000 * value


@dataclass(frozen=True)
class Site:
    job: str
    slot: int
    cap: F
    top: F
    direct: F | None
    offered: bool
    load: F


@dataclass(frozen=True)
class History:
    group: str
    prefix: tuple
    common: F
    direct: F | None
    members: tuple[Site, ...]


def assemble():
    trials, _ = data()
    individual, pooled, _ = prices(trials)
    require(len(individual) == 363 and len(pooled) == 291, "Unexpected number of target slots")
    by_prefix = defaultdict(list)
    for x in individual:
        k = x["binding_job"]
        slot = x["slot"]
        trial = trials[k]
        item = Site(
            k,
            slot,
            x["cap_ohm"],
            x["ordered_upper_ohm"],
            x["direct_upper_ohm"],
            f"slot-{slot}" not in trial.seen,
            trial.profile[slot - 1],
        )
        by_prefix[(k[0], x["prefix_ma"])].append(item)
    groups = []
    for x in pooled:
        g, p = x["network"], x["prefix_ma"]
        rows = tuple(sorted(by_prefix[(g, p)], key=lambda v: v.job))
        require(
            len(rows) == len({r.job for r in rows})
            and sorted((r.job, r.slot) for r in rows) == sorted(map(tuple, x["targets"])),
            "Unexpected repeated site or inconsistent prefix",
        )
        require(all(x["ordered_upper_ohm"] <= r.top <= r.cap for r in rows), "No common top")
        groups.append(History(g, p, x["ordered_upper_ohm"], x["direct_upper_ohm"], rows))
    return tuple(groups)


def state(history, d, s):
    # All upper endpoints come from the job itself or the corresponding
    # pooled envelope shifted by the permitted inter-job difference.
    top = {}
    high = {}
    needs = {}
    tests = {}
    for a in history.members:
        w = least(a.top, plus(history.common, s))
        ceiling = least(a.direct, plus(history.direct, s), plus(w, d))
        top[a.job] = w
        high[a.job] = ceiling
        if above(ceiling, a.cap):
            needs[a.job] = a.cap
        if a.offered:
            tests[a.job] = (w + 2 * ERROR, 1)
    return top, high, needs, tests


def covers(query, j, bound, tests, spread):
    if query not in tests:
        return False
    delivered = tests[query][0]
    if query != j:
        delivered = plus(delivered, spread)
    return not above(delivered, bound)


def optimum(needs, tests, spread):
    """Minimum cost for one history. One offer per job, arbitrary positive costs.

    Pick the selected test with the smallest worst upper report as leader.
    Every job it cannot reach must buy its own test. Sorted prefix sums
    price all possible leaders without enumerating the purchase sets.
    """
    require(spread is None or spread >= 0, "Negative transfer spread")
    require(all(type(c) is int and c > 0 for _, c in tests.values()), "Use positive integer costs")
    if not needs:
        return 0, ()
    order = sorted(needs, key=lambda j: (needs[j], j))
    limits = [needs[j] for j in order]
    prefix = [0]
    blocked = [0]
    for j in order:
        own = covers(j, j, needs[j], tests, spread)
        prefix.append(prefix[-1] + (tests[j][1] if own else 0))
        blocked.append(blocked[-1] + int(not own))
    best = None
    for j, (upper, cost) in tests.items():
        if j in needs and upper > needs[j]:
            continue
        gate = plus(upper, spread)
        end = len(limits) if gate is None else bisect_left(limits, gate)
        if blocked[end]:
            continue
        counted = j in needs and above(gate, needs[j])
        price = prefix[end] + (0 if counted else cost)
        option = (price, 1 + end - int(counted), j, end)
        if best is None or option < best:
            best = option
    if best is None:
        return None, ()
    amount, _, lead, index = best
    selected = (lead, *(j for j in order[:index] if j != lead))
    require(amount == sum(tests[k][1] for k in selected), "Wrong bill")
    return amount, selected


def exhaustive(needs, tests, spread):
    """Independent small-instance control, with no leader assumption."""
    best = None
    for n in range(len(tests) + 1):
        for chosen in combinations(tests, n):
            cost = sum(tests[j][1] for j in chosen)
            if best is not None and cost >= best:
                continue
            if all(
                any(
                    (i == j and tests[j][0] <= b)
                    or (i != j and spread is not None and tests[j][0] + spread <= b)
                    for j in chosen
                )
                for i, b in needs.items()
            ):
                best = cost
    return best


def plan(history, d, s, *, audit=False):
    _, _, needs, tests = state(history, d, s)
    cost, selected = optimum(needs, tests, s)
    if audit:
        require(
            len(tests) <= 12 and cost == exhaustive(needs, tests, s), "Exact price disagreement"
        )
    require(
        cost is not None
        and all(any(covers(j, i, b, tests, s) for j in selected) for i, b in needs.items()),
        "No complete plan",
    )
    return cost, selected


def after(high, tests, selected, k, s):
    return least(high[k], *(tests[j][0] if k == j else plus(tests[j][0], s) for j in selected))


def quote(groups, d, s, *, audit=False):
    selected = []
    bill = Counter()
    occupied = set()
    for p in groups:
        _, keys = plan(p, d, s, audit=audit)
        for k in keys:
            a = next(x for x in p.members if x.job == k)
            require(
                a.offered and k[0] == p.group and (k, a.slot) not in occupied,
                "Ineligible or duplicate offer",
            )
            occupied.add((k, a.slot))
            bill[p.group] += 1
            selected.append([k, a.slot])
    return dict(
        contrasts=len(selected),
        resets=3 * len(selected),
        by_network=dict(sorted(bill.items())),
        matched_slots=sorted(selected),
    )


def exposure_wall(h, a, d):
    """Largest spread before this job first needs a new bound."""
    if not above(a.direct, a.cap) or not above(plus(a.top, d), a.cap):
        return None
    # A negative sentinel only means that sharing already fails at zero.
    return max([F(-1), *(a.cap - v for v in (h.direct, plus(h.common, d)) if v is not None)])


def candidates(h, d):
    """Every finite, nonnegative spread where eligibility can change."""
    out = {F(0)}
    for a in h.members:
        first = exposure_wall(h, a, d)
        if first is None:
            continue
        if first >= 0:
            out.add(first)
        for z in h.members:
            if not z.offered:
                continue
            if z.job == a.job:
                if a.top + 2 * ERROR > a.cap:
                    out.add(a.cap - h.common - 2 * ERROR)
            else:
                out.add(max(a.cap - z.top - 2 * ERROR, (a.cap - h.common - 2 * ERROR) / 2))
    return {p for p in out if p >= 0}


def curve(groups, d):
    """Represent the price as the cost at 0 plus jumps after exact thresholds."""
    changes = Counter()
    zero = 0
    controls = 0
    for h in groups:
        points = sorted(candidates(h, d))
        before = plan(h, d, F(0), audit=True)[0]
        zero += before
        for i, x in enumerate(points):
            end = points[i + 1] if i + 1 < len(points) else None
            y = (x + end) / 2 if end is not None else None
            at = plan(h, d, x, audit=True)[0]
            beyond = plan(h, d, y, audit=True)[0]
            require(at == before <= beyond, "Inconsistent spread breakpoint")
            if beyond > before:
                changes[x] += beyond - before
            before = beyond
            controls += 1
    result = [dict(above_mohm=1000 * x, extra=n) for x, n in sorted(changes.items())]
    return dict(exact=zero, jumps=result, breakpoints_checked=controls)


def price(c, s):
    return c["exact"] + sum(
        row["extra"] for row in c["jumps"] if s is None or 1000 * s > row["above_mohm"]
    )


def capacity(c, credits):
    require(type(credits) is int and credits >= 0, "Budget must be a nonnegative integer")
    spent = c["exact"]
    if spent > credits:
        return "insufficient"
    for row in c["jumps"]:
        spent += row["extra"]
        if spent > credits:
            return row["above_mohm"]
    return "unlimited"


def fails(groups, d, s):
    """Challenge the zero-spread purchase set on the larger reference class."""
    failures = []
    for h in groups:
        _, paid = plan(h, d, F(0))
        top, high, _, offers = state(h, d, s)
        for a in h.members:
            end = after(high, offers, paid, a.job, s)
            if above(end, a.cap):
                require(end is not None, "Use finite slack in the worked example")
                failures.append(
                    dict(
                        job=a.job,
                        slot=a.slot,
                        measured_jobs=paid,
                        history_ma=h.prefix,
                        reference_ohm=top[a.job],
                        alternative_ohm=end,
                        cap_ohm=a.cap,
                        load_ma=a.load,
                        adverse_mean_mv=LIMIT + a.load * (end - a.cap),
                    )
                )
    return sorted(failures, key=lambda r: (-r["adverse_mean_mv"], r["job"], r["slot"]))


def analyze(groups):
    spec = saved("spread")
    earlier = saved("prices")
    require(sha(earlier) == spec["scope_sha256"], "Different endpoint analysis")
    result = {}
    for level in spec["residuals_mohm"]:
        d = parse(level)
        c = curve(groups, d)
        bills = {}
        for name in spec["spreads_mohm"]:
            s = parse(name)
            doc = quote(groups, d, s, audit=True)
            require(price(c, s) == doc["contrasts"], "Curve differs from direct calculation")
            bills[name] = doc["contrasts"]
        require(
            bills["0"] == earlier["costs"][level]["pooled"]
            and bills["unlimited"] == earlier["costs"][level]["isolated"],
            "Endpoint mismatch",
        )
        result[level] = dict(curve=c, bills=bills)
    d = parse(spec["illustration_mohm"])
    attack = {s: fails(groups, d, parse(s)) for s in spec["spreads_mohm"]}
    return plain(
        dict(
            format="fork.shared-price/1",
            scope=sha(spec),
            omission_mohm=spec["illustration_mohm"],
            counts=result,
            uncovered_at_shared_price=attack,
        )
    )
