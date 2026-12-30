"""Minimum-cost observation plans with shared failures and mixed sensor codes.

A least failing trajectory and its capped copy oppose one another for every
insufficient channel simultaneously. All other channels separate every
opposing pair. See research/shape.md for the adaptive lower bound.
"""

from __future__ import annotations

from .io import Q, fields, items, label, natural, plain, q, require, sha
from .shape import hull, parse, solve

FORMAT = "fork.instruments/1"
PROOF = "fork.instruments-certificate/1"


def parse_menu(c, menu):
    fields(menu, ("format", "faults", "erasures", "channels"))
    require(menu["format"] == FORMAT, "Unknown instrument menu")
    k = natural(menu["faults"], zero=True)
    missing = natural(menu["erasures"], zero=True)
    actions = {a.time: a for a in c.menu}
    channels = {}
    for d in items(menu["channels"], 512, allow_empty=True):
        fields(d, ("id", "at", "group", "radius", "quantum", "early", "late", "extra_cost"))
        key = label(d["id"])
        require(key not in channels, "Duplicate instrument")
        t = q(d["at"])
        require(t in actions, "Missing action or permission")
        early, late = q(d["early"]), q(d["late"])
        radius, step = q(d["radius"]), q(d["quantum"])
        require(min(early, late, radius, step) >= 0, "Negative jitter, tolerance or code step")
        require(
            c.readings[-1].t <= t - early and t + late < c.end,
            "Timing uncertainty leaves the observation window",
        )
        channels[key] = dict(
            at=t,
            first=t - early,
            last=t + late,
            radius=radius,
            step=step,
            group=label(d["group"]),
            cost=actions[t].cost + natural(d["extra_cost"], zero=True),
            permitted=actions[t].allowed,
        )
    return channels, k, missing


def encode(x, d):
    """Signed, unclipped, nearest code. Exact half steps round upward."""
    return (x / d["step"] + Q(1, 2)) // 1 if d["step"] else x


def plan(spec, menu):
    from .instrument_check import certify

    c = parse(spec)
    parse_menu(c, menu)
    base = solve(spec)
    extra = {}
    if "lower" in base["proof"]:
        p, f = c.limits
        bad = hull(c.readings, ((c.end, f),))
        good = []
        for t, x in bad:
            if x <= p:
                good.append((t, x))
                continue
            a, y = good[-1]
            if y < p:
                good.append((a + (p - y) * (t - a) / (x - y), p))
            good.append((c.end, p))
            break
        extra = dict(passing=good, failing=bad)
    return certify(spec, menu, dict(base=base, **extra))


def interpret(spec, menu, certificate, reports):
    """Exclude clear margins using the specified separating channels only.

    This deliberately returns exclusions, never unconditional clearance.
    A null report consumes one erasure domain. Arbitrary faulty domains
    can also drop readings. A missing key is an unfinished experiment.
    """
    from .instrument_check import check

    result = check(spec, menu, certificate)
    c = parse(spec)
    channels, k, erasures = parse_menu(c, menu)
    require(result["status"] == "request", "No affordable measurement plan")
    fields(reports, ("format", "certificate", "values", "reference"), ("approval",))
    if spec["source"] == "permissioned":
        from .ingest import attestation

        require("approval" in reports, "Missing recording approval")
        attestation(reports["approval"])
    else:
        require("approval" not in reports, "Mixed data sources")
    require(
        reports["format"] == "fork.instrument-reports/1"
        and reports["certificate"] == sha(certificate),
        "Unrelated reading",
    )
    from .io import words

    words(reports["reference"])
    data = reports["values"]
    require(
        type(data) is dict and set(data) == set(result["buy"]),
        "Return every requested key, including erasures",
    )
    lost = []
    excludes = {"pass": [], "failure": []}
    for key, value in data.items():
        d = channels[key]
        z = result["channels"][key]
        if value is None:
            lost.append(key)
            continue
        r = q(value)
        require(not d["step"] or r.denominator == 1, "Expected an integral code")
        if r > q(z["pass_upper"]):
            excludes["pass"].append(key)
        if r < q(z["failure_lower"]):
            excludes["failure"].append(key)
    spent = max(0, len(lost) - erasures)
    invalid = {side: len(out) + spent > k for side, out in excludes.items()}
    require(any(invalid.values()), "Incomplete separation")
    status = (
        "outside_fault_model"
        if spent > k
        else "both_margins_excluded"
        if all(invalid.values())
        else "clear_pass_excluded"
        if invalid["pass"]
        else "clear_failure_excluded"
    )
    return plain(
        dict(
            status=status,
            excluded=invalid,
            conflicts=excludes,
            missing=lost,
            cost=result["minimum"],
            certificate=sha(certificate),
            reports=sha(reports),
            scope="Only clear classes can be excluded. Intermediate endpoints or model mismatch remain possible. No operating authorization.",
        )
    )
