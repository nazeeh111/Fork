"""Search-guided measurement synthesis. The checker owns every reported conclusion."""

from __future__ import annotations

from dataclasses import replace

from . import cover, proof
from .check import seal
from .io import natural, plain
from .model import build, program
from .search import Oracle


def omissions(model, oracle, pair):
    """Search for compulsory probes on a common branch.

    Remove one test at a time. If two worlds can straddle the limit and reproduce
    the reference report on all remaining tests, even adaptive policies must
    pay for the omitted test along that branch. Failure here proves nothing.
    """
    center = cover.crossing_center(model, pair)
    for excluded in sorted(model.allowed, key=lambda a: (-a.cost, a.key)):
        extra = tuple(
            (i, center[i], e) for a in model.allowed if a != excluded for i, e in a.errors
        )
        anchored = replace(model, evidence=model.evidence + extra)
        program_ = program(anchored, "pair")
        match = oracle.solve(program_, goal=model.resolution, probe_only=True)
        if "witness" in match and proof.point(program_, match["witness"]) > model.resolution:
            yield match["witness"]


def plan(model, oracle, high, low, max_rounds, anchors):
    doc = dict(opponents=[], selected=[], separation=None)
    if "empty" in high or "empty" in low:
        return doc
    upper = proof.replay(program(model, "max"), high)
    lower = proof.replay(program(model, "min"), low)
    if upper[0] is None and lower[0] is None:
        return doc
    if (upper[1] is not None and upper[1] <= model.limit) or (
        lower[1] is not None and -lower[1] > model.limit
    ):
        return doc
    edges = []
    if (
        upper[0] is not None
        and lower[0] is not None
        and -lower[0] <= model.limit <= upper[0]
        and upper[0] + lower[0] > model.resolution
    ):
        w = [low["witness"][0], high["witness"][0]]
        edges.append(cover.cut(tuple(model.predictions(a) for a in w), model.allowed))
        doc["opponents"].append(w)
    if anchors and edges and edges[0] and len(model.allowed) > 1:
        pair = tuple(model.predictions(a) for a in doc["opponents"][0])
        for w in omissions(model, oracle, pair):
            edge = cover.cut(tuple(model.predictions(a) for a in w), model.allowed)
            edges.append(edge)
            doc["opponents"].append(w)
            if not edge:
                break
    for _ in range(max_rounds):
        proposal = cover.minimum(edges, model.allowed)
        if proposal is None or proposal[0] > model.budget:
            break
        _, keys = proposal
        p = program(model, "pair", keys)
        cert = oracle.solve(p, goal=model.resolution)
        feasible, bound, empty = proof.replay(p, cert)
        if empty or (bound is not None and bound <= model.resolution):
            doc.update(selected=list(keys), separation=cert)
            break
        if feasible is None or feasible <= model.resolution:
            break
        w = cert["witness"]
        new = cover.cut(tuple(model.predictions(a) for a in w), model.allowed)
        if set(keys) & new or new in edges:
            raise AssertionError("Invalid separating cut")
        edges.append(new)
        doc["opponents"].append(w)
    return doc


def verify(
    design,
    claim,
    evidence,
    budget,
    *,
    steps=9,
    grid=24,
    rounds=40,
    anchors=True,
    plan_tests=True,
    diagnostics=None,
    support="geometric",
    random_state=0,
):
    for n in (steps, grid, rounds):
        if natural(n) > 256:
            raise ValueError("Search controls cannot exceed 256")
    data = plain(dict(design=design, claim=claim, evidence=evidence, budget=budget))
    m = build(**data)
    oracle = Oracle(m, steps=steps, grid=grid)
    from .seeding import seed

    seed(oracle, m, data["design"]["plant"], support, random_state)
    prefix = [
        oracle.solve(program(m.stage(s), "feasible"), feasibility=True) for s in m.stages[:-1]
    ]
    high = oracle.solve(program(m, "max"))
    low = {} if "empty" in high else oracle.solve(program(m, "min"))
    portfolio = (
        plan(m, oracle, high, low, rounds, anchors)
        if plan_tests
        else dict(opponents=[], selected=[], separation=None)
    )
    bundle = seal(data, dict(prefix=prefix, max=high, min=low, portfolio=portfolio))
    if diagnostics is not None:
        diagnostics.update(vars(oracle.stats))
        if hasattr(oracle, "last_numerical_error"):
            diagnostics["last_error"] = oracle.last_numerical_error
    return bundle
