"""Replay the worst-case cost and shared domain obstruction without a hull search."""

from __future__ import annotations

from .instruments import PROOF, encode, parse_menu
from .io import encode as serialized
from .io import fields, plain, require, sha
from .shape import parse
from .shape_check import check as check_base
from .shape_check import inspect_curve


def evaluate(spec, menu, proof):
    c = parse(spec)
    channels, k, erasures = parse_menu(c, menu)
    base = check_base(spec, proof["base"])
    phase = base["plan"]["status"]
    if phase in ("review_evidence", "no_test"):
        fields(proof, ("base",))
        return dict(
            status=phase, base=base, minimum=None if phase == "review_evidence" else 0, buy=[]
        )
    fields(proof, ("base", "passing", "failing"))
    p, f = c.limits
    good, _ = inspect_curve(c, proof["passing"], c.end)
    bad, _ = inspect_curve(c, proof["failing"], c.end)
    require(good(c.end) <= p and bad(c.end) >= f, "Missing clear class witness")
    decisions = {}
    candidates = {}
    for key, d in channels.items():
        if not d["permitted"]:
            decisions[key] = dict(separates=False, reason="forbidden")
            continue
        t = d["first"]
        # Every failing history crosses every prior-lower to endpoint chord.
        # A single attaining pair must also overlap at every insufficient channel.
        floor, i = max(
            (((c.end - t) * r.lo + (t - r.t) * f) / (c.end - r.t), r.t) for r in c.readings
        )
        a = encode(p + d["radius"], d)
        b = encode(floor - d["radius"], d)
        priced = dict(
            group=d["group"],
            cost=d["cost"],
            at=d["at"],
            first=t,
            output="integer code" if d["step"] else spec["unit"],
        )
        if a < b:
            decisions[key] = dict(**priced, separates=True, chord=i, pass_upper=a, failure_lower=b)
            triple = (d["cost"], d["at"], key)
            g = d["group"]
            candidates[g] = min(candidates.get(g, triple), triple)
        else:
            left = max(encode(curve(t) - d["radius"], d) for curve in (good, bad))
            right = min(encode(curve(t) + d["radius"], d) for curve in (good, bad))
            require(left <= right, "The pair has no common report on " + key)
            decisions[key] = dict(**priced, separates=False, common=left)
    # A fault domain can replace every observation taken through that path.
    # Redundant channels in one group buy at most one effective vote.
    need = 2 * k + erasures + 1
    picked = sorted(candidates.values())[:need]
    cost = sum(t[0] for t in picked)
    plan = (
        [v for _, _, v in sorted((t, w, key) for w, t, key in picked)]
        if len(picked) == need
        else []
    )
    status = "indistinguishable" if not plan else "request" if cost <= c.budget else "over_budget"
    return plain(
        dict(
            status=status,
            base=base,
            channels=decisions,
            required_groups=need,
            available_groups=len(candidates),
            minimum=cost if plan else "infinite",
            buy=plan if status == "request" else [],
            optimal=plan,
            unit="credits",
            scope="Minimum worst-case cost for clear classes only. Additive charges. Each faulty group may replace arbitrary reports. Additional erasure groups may suppress reports. Trusted earlier history. No actuation.",
        )
    )


def certify(spec, menu, proof):
    p = plain(proof)
    return dict(
        format=PROOF, question=sha(spec), menu=sha(menu), proof=p, result=evaluate(spec, menu, p)
    )


def check(spec, menu, document):
    fields(document, ("format", "question", "menu", "proof", "result"))
    require(
        document["format"] == PROOF
        and document["question"] == sha(spec)
        and document["menu"] == sha(menu),
        "Different instrument contract",
    )
    verdict = evaluate(spec, menu, document["proof"])
    require(
        serialized(document["result"]) == serialized(verdict),
        "Different instrument conclusion or price",
    )
    return verdict
