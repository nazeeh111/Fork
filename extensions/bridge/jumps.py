"""Certification when the correction may jump at unknown boundaries.

Input is the CSV compiler output only. A discontinuity drops one neighbor
constraint. The service class keeps every constraint, even at those boundaries.
"""

from dataclasses import replace

from fork.io import natural, plain, q, require, sha

from . import engine
from .check import prices
from .fixture import table


def chain(doc):
    return [
        (r["left"], r["right"], q(r["lower"]), q(r["upper"]))
        for r in doc["links"]
        if r["left"].startswith("site.")
    ]


def broken(m, rows, cuts):
    omit = {frozenset((rows[i - 1][1], rows[i][1])) for i in cuts}
    return replace(m, arcs=tuple((a, b, w) for a, b, w in m.arcs if frozenset((a, b)) not in omit))


def zones(rows, k):
    for i, (site, *_) in enumerate(rows):
        if k == 1:
            yield site + ".left", i, 0, i
            yield site + ".right", i, i, len(rows) - 1
        else:
            yield site + ".self", i, i, i


def quote(doc, step, k, challenge=None):
    """Internal price for a table recompiled from a metrology contract."""
    m = engine.parse(doc)
    rows = chain(doc)
    n = len(rows)
    natural(k)
    require(n <= 128, "Unknown jumps support at most 128 sites")
    out = dict(
        format="fork.drift-jumps/1",
        source=doc["source"],
        input_sha256=sha(doc),
        units=doc["units"],
        budget=doc["budget"],
        jumps=k,
        minimum_cost=None,
        scope="Must serve intact guarded references. A pass covers any placement of the stated number of jumps or fewer. No authorization.",
    )
    _, high, error = engine.intersection(m)
    ref = None if error else engine.reference(m, high)
    if ref is None:
        require(challenge is None, "No intact guarded reference")
        return plain(
            dict(
                **out,
                status="no_reference",
                reason="No intact guarded response. No price or release.",
            )
        )
    y = {key: engine.high_report(ref, a) for key, a in m.allowed.items()}
    indices = {node: i for i, row in enumerate(rows) for node in row[:2]}
    for value in y.values():
        require(q(str(value)) == value, "Reduce input precision to encode the report")
    cover = {key: [] for key in y}
    needs = {}
    for name, i, left, right in zones(rows, k):
        x, _, _, b = rows[i]
        ceiling = m.hi[x]
        for j in range(left, right + 1):
            u, z, a, _ = rows[j]
            ceiling = min(ceiling, b + step * abs(i - j) + min(m.hi[z], m.hi[u] - a))
        if ceiling <= m.target[x]:
            continue
        needs[name] = (i, [p for p in (left, right + 1) if 0 < p < n])
        for key, offer in m.allowed.items():
            node = offer["node"]
            j = indices[node]
            if left <= j <= right:
                # Each source has a unique simple path to this site.
                distance = b + step * abs(i - j)
                if node == rows[j][0]:
                    distance = 0 if i == j else distance - rows[j][2]
                if y[key] + offer["error"] + distance <= m.target[x]:
                    cover[key].append(name)

    def test(batch):
        require(
            isinstance(batch, (tuple, list))
            and len(set(batch)) == len(batch)
            and set(batch) <= y.keys(),
            "Unknown, denied or repeated probe",
        )
        hit = {name for key in batch for name in cover[key]}
        name = next((v for v in needs if v not in hit), None)
        response = dict(actions=batch, cost=sum(m.allowed[key]["cost"] for key in batch))
        if name is not None:
            i, cuts = needs[name]
            bad = engine.common(broken(m, rows, cuts), ref, batch)
            require(rows[i][0] in bad["violates"], "Expected an adverse jump witness")
            response.update(**bad, break_before=[rows[j][0] for j in cuts], missed=name)
        else:
            response.update(violates=[])
        return response

    out.update(reference_max=ref, obligations=list(needs), coverage=cover, common_reports=y)
    if challenge is not None:
        out["challenge"] = test(challenge)
    try:
        amount, batch, missing, proof = engine.cover(list(needs), cover, m.allowed)
    except engine.Exhausted:
        return plain(
            dict(**out, status="unresolved", reason="Cover search reached its resource limit")
        )
    out.update(minimum_cost=amount, batch=batch, lower_certificate=proof)
    if missing:
        out.update(status="insufficient_menu", unreachable=missing, obstruction=test(list(y)))
    else:
        require(
            not test(batch)["violates"] and prices(needs, cover, m.allowed, proof) == amount,
            "Jump price bounds do not agree",
        )
        out["status"] = (
            "covered"
            if not batch
            else "over_budget"
            if amount > doc["budget"]
            else "needs_evidence"
        )
        if out["status"] == "needs_evidence":
            out["next"] = dict(id=batch[0], **m.allowed[batch[0]])
    return plain(out)


def partition(rows, low, high, step):
    """Minimum segment count on each prefix/suffix by feasible intervals."""
    n = len(rows)
    unreachable = n + 1
    pieces = [[] for _ in rows]
    before = [0] + [unreachable] * n
    after = [unreachable] * n + [0]
    for i in range(n):
        for j in range(i, n):
            x, z, a, b = rows[j]
            if low[x] > high[x]:
                break
            lower = max(low[z], low[x] - b)
            upper = min(high[z], high[x] - a)
            if i == j:
                left, right = lower, upper
            else:
                left = max(lower, left - step)
                right = min(upper, right + step)
            if left > right:
                break
            pieces[i].append(j)
            before[j + 1] = min(before[j + 1], before[i] + 1)
    for i in reversed(range(n)):
        for j in pieces[i]:
            after[i] = min(after[i], after[j + 1] + 1)
    return before, after, pieces


def posterior(m, rows, paid, step, k):
    """Sharp marginal boxes. Different coordinates may need different cuts."""
    low, high = m.lo.copy(), m.hi.copy()
    for key, value in paid:
        action = m.allowed[key]
        u, e = action["node"], action["error"]
        low[u] = max(low[u], value - e)
        high[u] = min(high[u], value + e)
    n = len(rows)
    k = min(k, n - 1)
    before, after, pieces = partition(rows, low, high, step)
    if before[n] > k + 1:
        return dict(status="inconsistent", minimum_jumps=None if before[n] > n else before[n] - 1)
    # Forward and backward interval propagation inside each candidate segment.
    forward = {}
    backward = {}
    for i in range(n):
        for j in pieces[i]:
            x, z, a, b = rows[j]
            lower, upper = max(low[z], low[x] - b), min(high[z], high[x] - a)
            if j > i:
                p, r = forward[i, j - 1]
                lower, upper = max(lower, p - step), min(upper, r + step)
            forward[i, j] = lower, upper
    bounds = {x: dict(low=high[x], high=low[x], limit=m.target[x]) for x, _, _, _ in rows}
    for i in reversed(range(n)):
        x, z, a, b = rows[i]
        for j in pieces[i]:
            lower, upper = max(low[z], low[x] - b), min(high[z], high[x] - a)
            if j > i:
                p, r = backward[i + 1, j]
                lower, upper = max(lower, p - step), min(upper, r + step)
            backward[i, j] = lower, upper
            if before[i] + after[j + 1] > k:
                continue
            # All [i,j] selected here fit a complete admissible partition.
            for t in range(i, j + 1):
                v, _, c, d = rows[t]
                l1, h1 = forward[i, t]
                l2, h2 = backward[t, j]
                box = bounds[v]
                box["low"] = min(box["low"], max(low[v], c + max(l1, l2)))
                box["high"] = max(box["high"], min(high[v], d + min(h1, h2)))
    capped = high.copy()
    for x, v in m.target.items():
        capped[x] = min(v, high[x])
    passing = partition(rows, low, capped, step)[0][-1]
    forced = [x for x, v in bounds.items() if v["low"] > v["limit"]]
    exposed = [x for x, v in bounds.items() if v["high"] > v["limit"]]
    status = "covered" if not exposed else "forced_failure" if passing > k + 1 else "still_exposed"
    return dict(
        status=status,
        bounds=bounds,
        forced=forced,
        uncovered=exposed,
        minimum_jumps=before[n] - 1,
        minimum_passing_jumps=None if passing > n else passing - 1,
    )


def solve(text, meter, jumps, *, challenge=None):
    return quote(table(text, meter), q(meter["step"]), jumps, challenge)


def update(text, meter, jumps, plan, observations, previous_sha256):
    doc = table(text, meter)
    rows = chain(doc)
    step = q(meter["step"])
    expected = quote(doc, step, jumps)
    require(
        sha(plan) == sha(expected) and expected["status"] == "needs_evidence",
        "Use the original affordable jump plan",
    )

    def evaluate(model, paid):
        return posterior(model, rows, paid, step, jumps)

    out = engine.replay(doc, plan, observations, evaluate)
    require(
        previous_sha256 == out["previous"],
        "Previous decision digest differs from the supplied history",
    )
    return out
