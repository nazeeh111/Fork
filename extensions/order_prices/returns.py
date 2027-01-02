"""Re-evaluate the headroom limits after a matched-prefix panel.

A cumulative record is charged in its entirety, including failed attempts.
No operation accesses an instrument. A plan is not evidence or permission.
"""

from __future__ import annotations

from collections import defaultdict
from functools import cache

from fork.ingest import attestation
from fork.io import encode, fields, items, natural, plain, q, require, sha, words
from fork.predict import key
from fork.retention import difference, exposure, positive_point

from .transfer import above, least, parse, plus

RETURNS = "fork.panel-returns/1"
REVIEW = "fork.panel-assessment/1"


def template(plan):
    require(plan["status"] == "needs_evidence", "Only an affordable plan has a return sheet")
    rows = [
        dict(job=action["job"], slot=action["slot"], reference=None, contrast_mv=None)
        for action in plan["proposed"]
    ]
    return dict(format=RETURNS, source=plan["source"], parent=sha(plan), readings=rows)


def collect(records, plan, returns):
    fields(returns, ("format", "parent", "source", "readings"))
    require(
        plan["status"] == "needs_evidence"
        and returns["format"] == RETURNS
        and returns["parent"] == sha(plan)
        and returns["source"] == plan["source"],
        "Supply a return for this affordable plan and source",
    )
    actions = plan["proposed"]
    rows = items(returns["readings"], len(actions))
    spent = 0
    seen = {digest for r in records.values() for digest in r.prior_raw}
    boxes = defaultdict(list)
    for name, r in records.items():
        for j, lo, hi in r.boxes:
            boxes[key(r.task.prefixes[j])].append((name, lo, hi))
    reason = None
    for a, row in zip(actions, rows, strict=False):
        require(reason is None, "No measurement can follow an aborted panel")
        require(type(row) is dict, "Use an object for each measurement")
        k = "abort" if "abort" in row else "contrast_mv"
        fields(row, ("job", "slot", "reference", k), ("approval",))
        require(
            row["job"] == a["job"] and natural(row["slot"]) == a["slot"],
            "A returned contrast must follow the proposed order",
        )
        words(row["reference"])
        if plan["source"] == "permissioned":
            require("approval" in row, "Each new real attempt needs its own attestation")
            attestation(row["approval"])
            digest = row["approval"]["raw_sha256"]
            require(
                digest not in seen,
                "Supply a distinct raw digest for each new attempt, including against earlier evidence",
            )
            seen.add(digest)
        else:
            require("approval" not in row, "Do not mix measurement sources")
        spent += a["price"]
        if k == "abort":
            reason = words(row[k])
        else:
            # Exact quoted reports can combine several meter denominators.
            y = q(row[k])
            require(
                abs(y) <= 10**12
                and max(y.numerator.bit_length(), y.denominator.bit_length()) <= 1024,
                "Panel contrast outside supported range",
            )
            u, e = q(a["read_ma"]), q(a["contrast_error_mv"])
            boxes[key(tuple(map(q, a["prefix_ma"])))].append((a["job"], (y - e) / u, (y + e) / u))
    return boxes, spent, len(rows), reason


def envelope(records, boxes, d, s, *, capture=None):
    """Construct the greatest jointly admissible resistance at each listed site.

    Inactive histories force zero. At active histories first cap the ordered
    part by every dominating upper report on every replica. Apply the exact
    same-history constraints after adding residual slack. Feasibility needs
    all lower endpoints to fit this simultaneous construction.
    """
    first = next(iter(records.values()))
    endpoints = {}
    for prefix, observations in boxes.items():
        for name, _, u in observations:
            if u < 0:
                return None, dict(job=name, prefix_ma=prefix, upper_ohm=u, reason="negative_upper")
        endpoints[prefix] = min(u for _, _, u in observations)

    @cache
    def poly(p):
        return exposure(p, first.band)

    @cache
    def limits(p):
        base = {}
        direct = {}
        pooled = local = None
        for h, rows in boxes.items():
            if (
                p != h
                and positive_point(difference(poly(p), poly(h)), *first.retention) is not None
            ):
                continue
            pooled = least(pooled, endpoints[h])
            for name, _, hi in rows:
                base[name] = least(base.get(name), hi)
                if p == h:
                    direct[name] = least(direct.get(name), hi)
                    local = least(local, hi)
        return base, direct, plus(pooled, s), plus(local, s)

    def maximum(name, p):
        if not any(x > first.band for x in p):
            return 0
        ordered, exact, transfer, same = limits(p)
        g = least(ordered.get(name), transfer)
        return least(plus(g, d), exact.get(name), same)

    for prefix, observations in boxes.items():
        for name, lo, hi in observations:
            value = maximum(name, prefix)
            require(value is not None and value <= hi, "Missing upper observation")
            if lo > value:
                return None, dict(
                    job=name,
                    prefix_ma=prefix,
                    lower_ohm=lo,
                    upper_ohm=value,
                    reason="empty_interval",
                )
    if capture is not None:
        sites, values = capture
        for name in sorted(records):
            values[name] = []
            for p in sites:
                base, _, pooled, _ = limits(p)
                values[name].append((least(base.get(name), pooled), maximum(name, p)))
    assessed = {}
    for name, r in records.items():
        task = r.task
        trajectory = list(task.cold)
        exposed = []
        for i, (slot, b) in enumerate(zip(task.slots, task.caps, strict=True)):
            bound = maximum(name, key(task.prefixes[i]))
            if above(bound, b):
                exposed.append(slot)
            trajectory[slot - 1] = (
                None if bound is None else trajectory[slot - 1] + task.xs[slot - 1] * bound
            )
        assessed[name] = dict(
            uncovered_slots=exposed,
            profile_sha256=r.csv_hash,
            limit_mv=task.level,
            per_slot_upper_mv=trajectory,
            peak_upper_mv=None if None in trajectory else max(trajectory),
        )
    return assessed, None


def at_contacts(records, boxes, d, s):
    """Compute attained minima only at the original cold contacts."""
    first = next(iter(records.values()))
    forced = []

    @cache
    def poly(p):
        return exposure(p, first.band)

    @cache
    def constraints(p):
        out = []
        for h, rows in boxes.items():
            if p != h and (
                d is None
                or positive_point(difference(poly(h), poly(p)), *first.retention) is not None
            ):
                continue
            penalty = q(0) if p == h else d
            for job, lo, _ in rows:
                if lo > penalty:
                    out.append((lo - penalty, job, h, lo))
        return out

    def floor(job, prefix):
        best = q(0)
        support = None
        for endpoint, source, history, lo in constraints(prefix):
            if job != source and s is None:
                continue
            toll = q(0) if source == job else s
            if endpoint - toll > best:
                best = endpoint - toll
                support = dict(
                    job=source,
                    prefix_ma=history,
                    lower_ohm=lo,
                    transfer_ohm=toll,
                    residual_ohm=lo - endpoint,
                )
        return best, support

    # Check the lower construction against every actual upper endpoint.
    for p, rows in boxes.items():
        for name, lo, hi in rows:
            val, _ = floor(name, p)
            require(lo <= val <= hi, "Lower and upper feasibility tests disagree")
    details = {}
    with_caps = defaultdict(list, {p: list(v) for p, v in boxes.items()})
    for name, r in sorted(records.items()):
        task = r.task
        minima = list(task.cold)
        slots = []
        for j, (slot, cap) in enumerate(zip(task.slots, task.caps, strict=True)):
            p = key(task.prefixes[j])
            lower, support = floor(name, p)
            with_caps[p].append((name, q(0), cap))
            minima[slot - 1] += lower * task.xs[slot - 1]
            if lower > cap:
                require(support is not None, "No source of positive lower bound")
                slots.append(slot)
                forced.append(
                    dict(
                        job=name,
                        slot=slot,
                        reference=support,
                        resistance_floor_ohm=lower,
                        cap_ohm=cap,
                        min_mean_at_contact_mv=minima[slot - 1],
                        limit_mv=task.level,
                    )
                )
        details[name] = dict(minimum_peak_at_contact_mv=max(minima), forced_at_contact_slots=slots)
    # A separate construction imposes every cap at once as an upper
    # observation. Distinct envelopes must give the same existential verdict.
    _, conflict = envelope(records, with_caps, d, s)
    require(bool(conflict) == bool(forced), "Joint cap check disagrees with the lower envelope")
    return details, forced


def evaluate(records, plan, returns, *, previous_sha256=None):
    """Internal evaluator for a plan already checked against the same inputs."""
    boxes, spent, count, aborted = collect(records, plan, returns)
    if previous_sha256 is not None:
        # Replay every earlier decision, including stops inside an imported batch.
        # An assessment binds the full cumulative return and the original plan.
        previous = plan
        for end in range(1, count):
            prefix = dict(returns, readings=returns["readings"][:end])
            previous = evaluate(records, plan, prefix)
            require(
                previous["status"] == "incomplete",
                f"Attempt {end} ended the panel with {previous['status']}",
            )
        require(
            type(previous_sha256) is str and previous_sha256 == sha(previous),
            "Expected the pinned SHA-256 immediately before this attempt",
        )
    base = dict(
        format=REVIEW,
        parent=sha(plan),
        returns=sha(returns),
        source=plan["source"],
        spent=spent,
        attempts=count,
        remaining=plan["budget"] - spent,
        scope="Fixed headroom obligations. Final-slot means under the declared assumptions. "
        "A plan never authorizes a measurement or operation.",
    )
    require(spent <= plan["budget"], "Total price exceeds the grant")
    if aborted is not None:
        return plain(dict(**base, status="aborted", reason=aborted))
    d, s = parse(plan["slack_mohm"]), parse(plan["spread_mohm"])
    assessments, reason = envelope(records, boxes, d, s)
    if reason:
        return plain(dict(**base, status="inconsistent", conflict=reason))
    # As a diagnostic, test the stricter no-residual explanation too.
    _, violation = envelope(records, boxes, q(0), s)
    lower, forced = at_contacts(records, boxes, d, s)
    for name, info in assessments.items():
        info.update(lower[name])
        require(
            set(info["forced_at_contact_slots"]) <= set(info["uncovered_slots"]),
            "Opposing contact bounds disagree",
        )
    if forced:
        status = "contact_failure"
    elif not any(x["uncovered_slots"] for x in assessments.values()):
        status = "covered"
    elif count == len(plan["proposed"]):
        status = "still_exposed"
    else:
        status = "incomplete"
    return plain(
        dict(
            **base,
            status=status,
            ordered_reference_possible=violation is None,
            meeting_at_contacts=not forced,
            forced_at_contacts=forced,
            by_job=assessments,
        )
    )


def update(records, earlier, returns, *, previous_sha256=None, **query):
    """Rebuild the original quote and assess cumulative returns.

    For one new attempt, supply the independently retained SHA-256 of the
    previous assessment (the quote for the first attempt). Omitting the
    digest performs a retrospective batch evaluation with no custody check.
    """
    from .panel import assess

    plan = assess(records, **query)
    require(encode(plan) == encode(earlier), "The earlier quote or its inputs changed")
    return evaluate(records, plan, returns, previous_sha256=previous_sha256)
