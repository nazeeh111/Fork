"""Price certificate checker. No numerical optimization or experiment search.

Shares input parsing with engine. Uses tight incoming paths for extrema, a
separate label propagation for the proposed measurement effects, and verifies
a finite cost inequality at each supplied subset. No solver output is trusted.
"""

from collections import defaultdict, deque
from fractions import Fraction as F

from fork.io import encode, require, sha

from .engine import LIMIT, SCOPE, parse


def extreme(vector, upper, arcs):
    """Prove each coordinate attainable and bounded by a tight path from a cap."""
    require(set(vector) == set(upper), "Missing node")
    tight = defaultdict(list)
    pending = []
    reached = set()
    for k, value in vector.items():
        require(value <= upper[k], "Upper endpoint exceeded")
        if value == upper[k]:
            pending.append(k)
            reached.add(k)
    for a, b, w in arcs:
        require(vector[b] <= vector[a] + w, "Link violated")
        if vector[b] == vector[a] + w:
            tight[a].append(b)
    while pending:
        for b in tight[pending.pop()]:
            if b not in reached:
                pending.append(b)
                reached.add(b)
    require(len(reached) == len(vector), "Missing tight path to upper bound")


def prices(need, covered, menu, proof):
    """The supplied function is bounded above by every legal cover's cost."""
    rows = set()
    for v in need:
        row = tuple(k for k in menu if v in covered[k])
        require(row, "Impossible coverage")
        rows.add(row)
    clauses = sorted(rows, key=lambda x: (len(x), x))
    forced = {r[0] for r in rows if len(r) == 1}
    start = 0
    hit = dict.fromkeys(menu, 0)
    for i, row in enumerate(clauses):
        for k in row:
            hit[k] |= 1 << i
        if forced.isdisjoint(row):
            start |= 1 << i
    require(type(proof) is dict and len(proof) <= LIMIT, "Invalid lower certificate")
    lower = {0: 0}
    for s, v in proof.items():
        require(0 < len(s) <= 512 and type(v) is int and v >= 0, "Bad price label")
        mask = int(s, 16)
        require(0 < mask <= start and format(mask, "x") == s, "Bad subset")
        lower[mask] = v
    pending = [start]
    seen = {0}
    while pending:
        mask = pending.pop()
        if mask in seen:
            continue
        seen.add(mask)
        # Any successful collection pays for at least one option on this row.
        for k in clauses[(mask & -mask).bit_length() - 1]:
            sub = mask & ~hit[k]
            require(
                mask in lower and sub in lower and lower[mask] <= menu[k]["cost"] + lower[sub],
                "Invalid lower-bound inequality",
            )
            if sub not in seen:
                pending.append(sub)
    require(seen == lower.keys(), "Extraneous price labels")
    return lower[start] + sum(menu[k]["cost"] for k in forced)


def check(doc, receipt, *, challenge=None):
    """Validate a finite minimum or an all-actions impossibility. Return status."""
    require(
        type(receipt) is dict and "lower_certificate" in receipt,
        "Expected a finite price or a full-menu impossibility certificate",
    )
    m = parse(doc)
    hi = {k: F(v) for k, v in receipt["greatest"].items()}
    lo = {k: F(v) for k, v in receipt["least"].items()}
    ref = {k: F(v) for k, v in receipt["reference_max"].items()}
    extreme(hi, m.hi, m.arcs)
    extreme(
        {k: -v for k, v in lo.items()},
        {k: -v for k, v in m.lo.items()},
        [(b, a, w) for a, b, w in m.arcs],
    )
    extreme(ref, {k: min(v, m.guard.get(k, v)) for k, v in m.hi.items()}, m.arcs)
    require(all(m.lo[k] <= lo[k] <= ref[k] <= hi[k] for k in m.lo), "Infeasible reference")
    require(all(ref[k] <= v for k, v in m.target.items()), "Reference may violate a target")
    need = [k for k, c in m.target.items() if hi[k] > c]
    adj = defaultdict(list)
    for a, b, w in m.arcs:
        adj[a].append((b, w))
    y = {k: ref[p["node"]] + p["error"] for k, p in m.allowed.items()}

    def upper(keys):
        # Monotone decrease from the certified maximum. W is a feasible floor.
        z = hi.copy()
        todo = deque()
        for k in keys:
            p = m.allowed[k]
            a = p["node"]
            v = y[k] + p["error"]
            if v < z[a]:
                z[a] = v
                todo.append(a)
        while todo:
            a = todo.popleft()
            for b, w in adj[a]:
                if z[a] + w < z[b]:
                    z[b] = z[a] + w
                    todo.append(b)
        require(all(z[k] >= ref[k] for k in ref), "Invalid adversarial reports")
        return z

    def pair(keys):
        z = upper(keys)
        return dict(
            reports={k: y[k] for k in keys},
            alternative=z,
            violates=[k for k, cap in m.target.items() if z[k] > cap],
        )

    def bill(keys):
        require(
            type(keys) is list and len(keys) == len(set(keys)) and set(keys) <= m.allowed.keys(),
            "Unknown, denied or repeated purchase",
        )
        return sum(m.allowed[k]["cost"] for k in keys)

    supports = {}
    for k in m.allowed:
        z = upper([k])
        supports[k] = [v for v in need if z[v] <= m.target[v]]
    proof = receipt["lower_certificate"]
    expected = dict(
        format="fork.bridge-price/1",
        input_sha256=sha(doc),
        source=doc.get("source", "synthetic"),
        scope=SCOPE,
        units=doc["units"],
        budget=doc["budget"],
        least=lo,
        greatest=hi,
        reference_max=ref,
        common_reports=y,
        coverage=supports,
        uncovered=need,
        forced=[],
        lower_certificate=proof,
        bounds={k: dict(low=lo[k], high=hi[k], limit=c) for k, c in m.target.items()},
    )
    if challenge is not None:
        cost = bill(challenge)
        expected.update(challenge=dict(actions=challenge, cost=cost, **pair(challenge)))
    uncovered = [v for v in need if all(v not in s for s in supports.values())]
    if uncovered:
        require(proof == {}, "Unexpected price certificate")
        obstacle = pair(m.allowed)
        require(obstacle["violates"] == uncovered, "Incorrect full-menu obstruction")
        expected.update(
            status="insufficient_menu",
            unreachable=uncovered,
            obstruction=obstacle,
            batch=[],
            minimum_cost=None,
        )
    else:
        batch = receipt["batch"]
        cost = bill(batch)
        require(
            batch == sorted(batch) and not pair(batch)["violates"], "Incomplete upper certificate"
        )
        require(cost == prices(need, supports, m.allowed, proof), "Lower and upper prices differ")
        status = (
            "covered" if not cost else "over_budget" if cost > doc["budget"] else "needs_evidence"
        )
        expected.update(status=status, batch=batch, minimum_cost=cost)
        if status == "needs_evidence":
            expected.update(next=dict(id=batch[0], **m.allowed[batch[0]]))
    require(encode(receipt) == encode(expected), "Changed quote, inputs or common transcript")
    return expected["status"]
