"""A least-cost experiment for a conjunction of limits on a difference graph.

An arc (a, b, c) means x[b] <= x[a] + c. The reference set is a *service*
requirement. Never intersect its caps with the full model to justify a pass.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from heapq import heappop, heappush

from fork.ingest import attestation
from fork.io import encode, fields, items, label, natural, plain, q, require, sha, words

LIMIT = 100_000
SCOPE = (
    "Conditional on the submitted bounds, links, metrology and common state. "
    "Only a covered claim is certified. Proposals grant no instrument access."
)


def number(x):
    require(type(x) in (int, str, Fraction), "Use integer, decimal string or fraction")
    return q(x)


def pair(row):
    lo, hi = map(number, items(row, 2))
    require(lo <= hi, "Reversed interval")
    return lo, hi


def caps(values, nodes):
    require(
        type(values) is dict and values and values.keys() <= nodes.keys(),
        "Unknown or missing limit",
    )
    return {k: number(v) for k, v in sorted(values.items())}


@dataclass(frozen=True)
class Model:
    lo: dict
    hi: dict
    arcs: tuple
    target: dict
    guard: dict
    allowed: dict


def parse(doc):
    fields(
        doc,
        ("format", "units", "nodes", "links", "targets", "reference", "actions", "budget"),
        ("basis", "source", "approval"),
    )
    require(doc["format"] == "fork.bridge/1", "Unknown bridge schema")
    words(doc["units"])
    natural(doc["budget"], zero=True)
    origin = doc.get("source", "synthetic")
    require(origin in ("synthetic", "permissioned"), "Declare a simulated or permissioned source")
    if origin == "permissioned":
        attestation(doc.get("approval"))
        words(doc.get("basis"))
    else:
        require("approval" not in doc, "Real approval on a synthetic study")
    if "basis" in doc:
        words(doc["basis"])
    nodes = doc["nodes"]
    require(type(nodes) is dict and 0 < len(nodes) <= 2048, "Use 1 through 2048 scalar nodes")
    lo, hi = {}, {}
    for name, interval in sorted(nodes.items()):
        label(name)
        lo[name], hi[name] = pair(interval)
    target = caps(doc["targets"], nodes)
    guard = caps(doc["reference"], nodes)
    arcs = []
    for link in items(doc["links"], 32768, allow_empty=True):
        fields(link, ("left", "right", "lower", "upper"))
        a, b = link["left"], link["right"]
        require(a in nodes and b in nodes and a != b, "Check link endpoints")
        low, high = pair([link["lower"], link["upper"]])
        arcs.extend([(b, a, high), (a, b, -low)])
    actions = {}
    for row in items(doc["actions"], 1024, allow_empty=True):
        fields(row, ("id", "node", "error", "cost", "permitted"))
        key = label(row["id"])
        require(
            key not in actions and row["node"] in nodes, "Repeated action or unknown observation"
        )
        err = number(row["error"])
        require(err >= 0 and type(row["permitted"]) is bool, "Check permission and error")
        actions[key] = dict(
            node=row["node"], error=err, cost=natural(row["cost"]), permitted=row["permitted"]
        )
    return Model(
        lo,
        hi,
        tuple(arcs),
        target,
        guard,
        {k: a for k, a in sorted(actions.items()) if a["permitted"]},
    )


def close(bounds, arcs):
    """Greatest assignment with the stated upper endpoints, or a negative cycle."""
    z = bounds.copy()
    for _ in z:
        changed = False
        for a, b, c in arcs:
            v = z[a] + c
            if z[b] > v:
                z[b] = v
                changed = True
        if not changed:
            return z
    return None


def intersection(m, readings=()):
    lo, hi = m.lo.copy(), m.hi.copy()
    for key, value in readings:
        row = m.allowed[key]
        x, e = row["node"], row["error"]
        lo[x] = max(lo[x], value - e)
        hi[x] = min(hi[x], value + e)
    top = close(hi, m.arcs)
    if top is None:
        return None, None, dict(reason="negative_cycle")
    for k, v in top.items():
        if lo[k] > v:
            return None, None, dict(reason="incompatible_bounds", node=k, lower=lo[k], upper=v)
    bottom = close({k: -v for k, v in lo.items()}, [(b, a, c) for a, b, c in m.arcs])
    require(bottom is not None, "Conflicting closure")
    return {k: -v for k, v in bottom.items()}, top, None


def limits(m, lo, hi):
    return {k: dict(low=lo[k], high=hi[k], limit=v) for k, v in m.target.items()}


def attacks(m, z):
    return [k for k, cap in m.target.items() if z[k] > cap]


def reference(m, top):
    start = top.copy()
    for k, v in m.guard.items():
        start[k] = min(start[k], v)
    ref = close(start, m.arcs)
    if ref is None or any(ref[k] < v for k, v in m.lo.items()):
        return None
    return ref


def high_report(ref, row):
    return ref[row["node"]] + row["error"]


def reach(m, ref, top):
    """Dijkstra after shifting by the greatest feasible vector, clipping at zero."""
    arcs = {k: [] for k in top}
    for a, b, c in m.arcs:
        weight = c + top[a] - top[b]
        require(weight >= 0, "Invalid reduced cost")
        arcs[a].append((b, weight))
    needs = attacks(m, top)
    for key, row in m.allowed.items():
        a = row["node"]
        start = high_report(ref, row) + row["error"] - top[a]
        distance = {}
        queue = []
        if start < 0:
            distance[a] = start
            queue = [(start, a)]
        while queue:
            value, a = heappop(queue)
            if value != distance[a]:
                continue
            for b, c in arcs[a]:
                if value + c < distance.get(b, 0):
                    distance[b] = value + c
                    heappush(queue, (value + c, b))
        yield key, [k for k in needs if top[k] + distance.get(k, 0) <= m.target[k]]


class Exhausted(Exception):
    pass


def cover(needs, coverage, menu, *, limit=LIMIT):
    """One constraint per distinct set of possible supporting actions."""
    options = {v: [] for v in needs}
    for k, sites in coverage.items():
        for v in sites:
            options[v].append(k)
    missing = [v for v, o in options.items() if not o]
    if missing:
        return None, (), missing, {}
    clauses = sorted({tuple(sorted(v)) for v in options.values()}, key=lambda a: (len(a), a))
    hit = dict.fromkeys(menu, 0)
    for i, row in enumerate(clauses):
        for k in row:
            hit[k] |= 1 << i
    # Handle forced purchases outside recursion, including large independent panels.
    must = tuple(row[0] for row in clauses if len(row) == 1)
    active = (1 << len(clauses)) - 1
    for k in must:
        active &= ~hit[k]
    proof = {}
    used = 0

    @cache
    def price(mask):
        nonlocal used
        if not mask:
            return 0, ()
        used += 1
        if used > limit:
            raise Exhausted
        i = (mask & -mask).bit_length() - 1
        best = None
        for k in clauses[i]:
            cost, batch = price(mask & ~hit[k])
            option = (cost + menu[k]["cost"], tuple(sorted((*batch, k))))
            if best is None or option < best:
                best = option
        proof[format(mask, "x")] = best[0]
        return best

    try:
        cost, chosen = price(active)
    except RecursionError as error:
        raise Exhausted from error
    return cost + sum(menu[k]["cost"] for k in must), tuple(sorted(must + chosen)), [], proof


def common(m, ref, keys):
    reports = {k: high_report(ref, m.allowed[k]) for k in keys}
    _, opponent, error = intersection(m, reports.items())
    require(
        error is None and all(opponent[k] >= v for k, v in ref.items()),
        "Lost the common transcript",
    )
    return dict(reports=reports, alternative=opponent, violates=attacks(m, opponent))


def solve(doc, *, challenge=None):
    """Exact minimum worst-case cost. No command communicates with equipment."""
    m = parse(doc)
    lo, top, error = intersection(m)
    output = dict(
        format="fork.bridge-price/1",
        input_sha256=sha(doc),
        source=doc.get("source", "synthetic"),
        scope=SCOPE,
        units=doc["units"],
        budget=doc["budget"],
        minimum_cost=None,
    )
    if error:
        require(challenge is None, "Cannot challenge inconsistent evidence")
        return plain(dict(**output, status="inconsistent", conflict=error))
    output.update(bounds=limits(m, lo, top), least=lo, greatest=top)
    ref = reference(m, top)
    needs = attacks(m, top)
    output.update(uncovered=needs, forced=attacks(m, lo))
    if ref is None or attacks(m, ref):
        require(challenge is None, "No valid service class")
        status = (
            "covered"
            if not needs
            else "forced_failure"
            if output["forced"]
            else "invalid_reference"
        )
        reason = "empty" if ref is None else "does_not_imply_claim"
        return plain(dict(**output, status=status, reference_error=reason))
    coverage = dict(reach(m, ref, top))
    output.update(
        reference_max=ref,
        coverage=coverage,
        common_reports={k: high_report(ref, row) for k, row in m.allowed.items()},
    )
    for report in output["common_reports"].values():
        require(q(str(report)) == report, "Reduce input precision to encode this transcript")
    if challenge is not None:
        require(
            type(challenge) is list
            and len(challenge) == len(set(challenge))
            and set(challenge) <= m.allowed.keys(),
            "Unknown, denied or repeated probe",
        )
        output["challenge"] = dict(
            actions=challenge,
            **common(m, ref, challenge),
            cost=sum(m.allowed[k]["cost"] for k in challenge),
        )
    try:
        cost, batch, missing, proof = cover(needs, coverage, m.allowed)
    except Exhausted:
        return plain(
            dict(**output, status="unresolved", reason="Cover search reached its resource limit")
        )
    output.update(minimum_cost=cost, batch=batch, lower_certificate=proof)
    if missing:
        output.update(
            status="insufficient_menu",
            unreachable=missing,
            obstruction=common(m, ref, list(m.allowed)),
        )
        require(output["obstruction"]["violates"], "Missing full-menu counterexample")
    else:
        require(not common(m, ref, batch)["violates"], "Proposed batch admits a shared failure")
        output["status"] = (
            "covered" if not batch else "over_budget" if cost > doc["budget"] else "needs_evidence"
        )
        if output["status"] == "needs_evidence":
            output["next"] = dict(id=batch[0], **m.allowed[batch[0]])
    return plain(output)


def assess(doc, plan, observations):
    """Assess a fixed batch. Replay every prefix to catch an earlier terminal decision."""
    require(
        encode(solve(doc)) == encode(plan) and plan["status"] == "needs_evidence",
        "Use the original affordable plan",
    )
    return replay(doc, plan, observations, posterior)


def posterior(m, paid):
    lo, hi, error = intersection(m, paid)
    if error:
        return dict(status="inconsistent", conflict=error)
    missed = attacks(m, hi)
    forced = attacks(m, lo)
    status = "covered" if not missed else "forced_failure" if forced else "still_exposed"
    return dict(
        status=status,
        bounds=limits(m, lo, hi),
        least=lo,
        greatest=hi,
        forced=forced,
        uncovered=missed,
    )


def replay(doc, plan, observations, evaluate):
    """Internal prefix evaluation for a plan already rebuilt against the inputs."""
    m = parse(doc)
    fields(observations, ("format", "parent", "readings"))
    require(
        observations["format"] == "fork.bridge-returns/1" and observations["parent"] == sha(plan),
        "Wrong plan",
    )
    rows = items(observations["readings"], len(plan["batch"]))
    seen = {doc["approval"]["raw_sha256"]} if "approval" in doc else set()
    paid = []
    spent = 0
    result = plan
    for i, row in enumerate(rows):
        if i:
            require(result["status"] == "incomplete", "No test may follow a terminal result")
        abort = "abort" in row
        fields(row, ("id", "abort" if abort else "value", "reference"), ("approval",))
        words(row["reference"])
        key = row["id"]
        require(key == plan["batch"][i], "Unexpected action or order")
        if plan["source"] == "permissioned":
            attestation(row.get("approval"))
            digest = row["approval"]["raw_sha256"]
            require(digest not in seen, "Repeated acquisition")
            seen.add(digest)
        else:
            require("approval" not in row, "Do not mix simulated and permissioned records")
        spent += m.allowed[key]["cost"]
        evidence = dict(observations, readings=rows[: i + 1])
        result = dict(
            format="fork.bridge-decision/1",
            input_sha256=sha(doc),
            plan=sha(plan),
            observations=sha(evidence),
            previous=sha(result),
            source=plan["source"],
            scope=SCOPE,
            spent=spent,
            remaining=doc["budget"] - spent,
        )
        if "jumps" in plan:
            result["jumps"] = plan["jumps"]
        if abort:
            result.update(status="aborted", reason=words(row["abort"]))
        else:
            paid.append((key, number(row["value"])))
            result.update(evaluate(m, paid))
            if result["status"] == "still_exposed" and len(paid) < len(plan["batch"]):
                result["status"] = "incomplete"
                k = plan["batch"][i + 1]
                result["next"] = dict(id=k, **m.allowed[k])
    return plain(result)


def update(doc, plan, observations, previous_sha256):
    decision = assess(doc, plan, observations)
    require(
        previous_sha256 == decision["previous"],
        "Previous decision digest differs from the supplied history",
    )
    return decision
