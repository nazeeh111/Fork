"""Evidence transitions for the transient verifier. Pure operations only."""

from __future__ import annotations

from .io import encode, fields, items, plain, q, require, sha, words
from .trace import current, parse
from .trace_check import check


def trace(spec, *, rounds=4):
    from .trace_box import shortcut

    require(type(rounds) is int and 1 <= rounds <= 8, "Select one to eight refinement rounds")
    result = shortcut(spec)
    if result is not None:
        return result
    from .trace_check import certify

    try:
        from .trace_search import Search
    except ModuleNotFoundError as exc:
        if (exc.name or "").split(".")[0] not in {"scipy", "numpy"}:
            raise
        complete = shortcut(spec, separate=False)
        if complete is not None:
            return complete
        return certify(spec, dict(unresolved=True, without_search=True))
    return certify(spec, Search(parse(spec), rounds).envelope())


def transition(spec, certificate, report):
    result = check(spec, certificate)
    p = parse(spec)
    f = p.fixture
    issued = result["plan"]["requests"]
    require(issued, "There is no authorized affordable probe request")
    fields(report, ("format", "parent", "reference", "captures"), ("approval",))
    require(
        report["format"] == "fork.trace-observation/1" and report["parent"] == sha(certificate),
        "This capture belongs to a different request",
    )
    words(report["reference"])
    if spec["source"] == "permissioned":
        from .ingest import attestation

        require("approval" in report, "Missing local approval")
        attestation(report["approval"])
    else:
        require("approval" not in report, "Mixed provenance")
    obs = items(report["captures"], len(issued))
    require(len(obs) == len(issued), "Every requested acquisition must be accounted for")
    spent = 0
    history = list(spec["history"])
    conflicts = []
    failed = set()
    reference = sha(report)
    unobserved = []
    for j, (request, new) in enumerate(zip(issued, obs, strict=True), 1):
        spent += request["cost_slots"]
        if isinstance(new, dict) and "abort" in new:
            fields(new, ("abort",))
            words(new["abort"])
            unobserved.append(dict(test=j, reason=new["abort"]))
            continue
        fields(new, ("delivered_ma", "drop_mv"), ("current_error_ma",))
        x = current(request["current_ma"])
        y = tuple(q(v) for v in items(new["delivered_ma"], len(x)))
        drops = items(new["drop_mv"], len(x))
        eta = q(new.get("current_error_ma", 0))
        require(
            len(drops) == len(x) == len(y) and 0 <= eta <= f.delivery,
            "Incomplete capture or current uncertainty",
        )
        require(
            all(abs(u - v) + eta <= f.delivery for u, v in zip(x, y, strict=True)),
            "Delivered current outside the plan. Reassess as a separate history without the original separation guarantee.",
        )
        if any(
            abs(v) > 10**12 or v.denominator > 10**12
            for v in (*y, eta, *(q(d) for d in drops if d is not None))
        ):
            unobserved.append(
                dict(test=j, reason="Capture exceeds the supported numeric precision or range")
            )
            continue
        k = f"obs-{reference[:24]}-{j}"
        acquisition = dict(
            id=k,
            reference=report["reference"],
            current_ma=new["delivered_ma"],
            drop_mv=drops,
            error_mv=spec["fixture"]["error_mv"],
            current_error_ma=new.get("current_error_ma", 0),
        )
        if "approval" in report:
            acquisition["approval"] = report["approval"]
        if all(v is None for v in drops):
            unobserved.append(dict(test=j, reason="All requested voltages missing"))
            continue
        history.append(acquisition)
        for rule in request["rules"]:
            if any(drops[i] is None for i, _ in rule["score"]):
                continue
            score = sum(q(w) * q(drops[i]) for i, w in rule["score"])
            if score > q(rule["split"]):
                conflicts.append(rule["index"])
            else:
                failed.add(rule["index"])
    require(spent <= f.budget, "Acquisition over budget")
    remaining = dict(spec["fixture"], budget_slots=f.budget - spent)
    child = dict(spec, history=history, fixture=remaining)
    parse(child)
    return plain(
        dict(
            format="fork.trace-update/1",
            parent=sha(certificate),
            report=reference,
            spent_slots=spent,
            spec=child,
            rules_exclude_pass_at=conflicts,
            rules_exclude_failure_at=sorted(failed),
            **({"unobserved": unobserved} if unobserved else {}),
        )
    )


def advance(spec, certificate, report):
    x = transition(spec, certificate, report)
    if len(x.get("unobserved", [])) == len(report["captures"]):
        # A completely missing observation does not change the feasible
        # set. Reprice its prior proof against the remaining allowance.
        from .trace_check import certify

        receipt = certify(x["spec"], certificate["proof"])
    else:
        receipt = trace(x["spec"])
    return {**x, "certificate": receipt}


def verify_update(spec, certificate, report, child):
    body = transition(spec, certificate, report)
    fields(child, (*body, "certificate"))
    require(encode({k: child[k] for k in body}) == encode(body), "Changed evidence or expense")
    return check(body["spec"], child["certificate"])


def dispatch(operation, args):
    from .retime import check as verify_schedule

    if operation == "trace":
        fields(args, ("spec",), ("rounds",))
        return trace(**args)
    if operation == "retime":
        from .retime import certify
        from .slots import solve

        fields(args, ("spec", "certificate", "ask"))
        direct = solve(parse(args["spec"]), args["ask"])
        if direct:
            return certify(**args, proof=direct)
        try:
            from .retime_search import run
        except ModuleNotFoundError as exc:
            if (exc.name or "").split(".")[0] not in {"scipy", "numpy"}:
                raise
            return certify(**args, proof=dict(cut=None, schedule=None))
        return run(**args)
    fn, keys = {
        "trace-check": (check, ("spec", "certificate")),
        "trace-update": (advance, ("spec", "certificate", "report")),
        "trace-update-check": (verify_update, ("spec", "certificate", "report", "child")),
        "retime-check": (verify_schedule, ("spec", "certificate", "ask", "document")),
    }[operation]
    fields(args, keys)
    return fn(**args)
