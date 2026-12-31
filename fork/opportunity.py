"""Conditional lower price after the reference guarantee fails.

Each still permitted prefix can be used at most once. The common best
transcript is obtained by taking the lowest compatible response and the
bottom of every measurement error interval. No actual report is imputed.
"""

from __future__ import annotations

from .carryover import records
from .io import fields, items, plain, q, require, sha
from .reassessment import actual, guaranteed, verify_cover


def assess(task, proof, returns, *, solve=None):
    fields(proof, ("primary", "continuations"))
    primary = proof["primary"]
    stages = items(proof["continuations"], len(task.offers) + 1, allow_empty=True)
    plan_id = sha([task.identity, primary])
    rows = []
    if returns is not None:
        fields(returns, ("format", "parent", "readings"))
        rows = items(returns["readings"], len(task.offers))
        require(returns["parent"] == plan_id, "New inputs or a different matched session")
    opening = guaranteed(task, primary, None)
    length = len(opening["tests"]) if opening["status"] == "request" else 0
    paid = min(length, len(rows))
    earlier = dict(returns, readings=rows[:paid]) if paid else None
    current = guaranteed(task, primary, earlier) if earlier else opening
    if current["status"] in (
        "request",
        "verified",
        "inconsistent",
        "aborted",
        "unresolved",
    ) or current.get("forced_on_cold_contact"):
        require(
            len(rows) == paid and not stages,
            "A contrast followed a stop or bypassed the service plan",
        )
        return dict(current, phase="guaranteed", additional=0)
    # Reconstruct the exact measured history, then price each unused slot.
    prior = task.prior
    used = set()
    by_name = {t.name: i for i, t in task.offers}

    def record(i, row):
        t = task.test(i)
        y = q(row["contrast_mv"])
        return (i, (y - t.error) / t.read, (y + t.error) / t.read)

    for r in rows[:paid]:
        i = by_name[r["id"]]
        used.add(i)
        prior = (*prior, record(i, r))
    branch = dict(
        source=task.origin,
        scope=current["scope"],
        model=task.model,
        cold_upper_mv=task.cold,
        cold_contact=task.contact,
        profile_ma=task.xs,
        limit_mv=task.level,
        slot_ns=task.period,
        prior=task.history,
        service_fraction=task.fraction,
        plan_id=plan_id,
        phase="opportunity",
        initial_status=opening["status"],
        reference_minimum=opening.get("minimum_cost"),
        spent_on_reference=paid,
        unit="contrasts",
        budget=task.budget,
        excluded=task.exclusions,
    )
    j = 0
    index = paid
    while True:
        branch.update(spent=index, remaining=task.budget - index, additional=index - paid)
        verdict = actual(task, prior)
        if verdict["status"] != "counterexample" or verdict["forced_on_cold_contact"]:
            break
        low, high = task.extrema(prior)
        needed, options = task.covers(high, low, best_case=True)
        options = {i: m for i, m in options.items() if i not in used}
        if solve is not None and j == len(stages):
            stages.append(solve(task, needed, options))
        require(j < len(stages), "Missing proof of the best possible continuation")
        cert = stages[j]
        j += 1
        if cert is None:
            verdict.update(status="unresolved", reason="No complete opportunity proof.")
            break
        chosen, missing = verify_cover(task, needed, options, cert)
        if chosen is None:
            verdict.update(
                status="no_opportunity",
                uncovered_slots=[task.slots[i] for i in missing],
                reason="Even the most favorable reports from all remaining prefixes cannot justify this profile.",
            )
            break
        require(chosen, "An unresolved target requires a nonempty cover")
        examples = [
            dict(id=task.test(i).name, contrast_mv=task.test(i).read * low[i] - task.test(i).error)
            for i in chosen
        ]
        # Verify attainment in the potential branch as well as necessity.
        possible = (*prior, *(record(i, y) for i, y in zip(chosen, examples, strict=True)))
        require(
            actual(task, possible)["status"] == "verified", "Optimistic observations do not suffice"
        )
        if index == len(rows):
            verdict.update(possible_minimum=len(chosen), hypothetical_returns=examples)
            if len(chosen) > task.budget - index:
                verdict.update(
                    status="over_budget",
                    reason="Even a favorable result needs more unused contrasts than remain.",
                )
            else:
                verdict.update(
                    status="request",
                    request=task.test(chosen[0]).request(),
                    reason="This is the shortest possible route on favorable evidence. The outcome is unknown.",
                )
            break
        require(len(chosen) <= task.budget - index, "Acquisition beyond the conditional budget")
        i = chosen[0]
        row = rows[index]
        records(task, dict(returns, readings=[row]), plan_id, [task.test(i)])
        used.add(i)
        index += 1
        if "abort" in row:
            verdict = dict(status="aborted", reason=row["abort"])
            branch.update(spent=index, remaining=task.budget - index, additional=index - paid)
            break
        prior = (*prior, record(i, row))
    require(index == len(rows) and j == len(stages), "Unexpected later reading or cover proof")
    return plain(dict(**branch, **verdict))
