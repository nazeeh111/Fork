"""Reopen a fixed release under an arbitrary dependence on the input history.

History matching isolates the additional resistance without requiring a
single common linear projection of the hidden state. A finite partial order
and a cover lower bound suffice to price the remaining contrasts.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import carryover
from .io import Q, encode, fields, items, natural, plain, require, sha, words
from .retention import difference, exposure, positive_point
from .trace import scalar

FORMAT = "fork.revisit/1"
SCOPE = (
    "Fixed cold revision. Exact repeated holds, matched reset and three final-slot "
    "means per contrast. The extra drop equals present current times an unknown "
    "nonnegative function of the past. No instrument control."
)


@dataclass(frozen=True)
class Task:
    identity: str
    origin: str
    xs: tuple
    cold: tuple
    contact: dict
    level: Q
    period: Q
    model: str
    slots: tuple
    prefixes: tuple
    prior: tuple
    caps: tuple
    precedes: tuple
    offers: tuple
    fraction: Q
    budget: int
    history: dict
    exclusions: dict
    retry: bool

    def extrema(self, observations):
        """The least isotone fit and its upper envelope, with None for infinity."""
        low = [Q(0)] * len(self.prefixes)
        high = [None] * len(low)
        for i, a, b in observations:
            for j in range(len(low)):
                if self.precedes[i][j]:
                    low[j] = max(low[j], a)
                if self.precedes[j][i]:
                    high[j] = min(high[j], b) if high[j] is not None else b
        return tuple(low), tuple(high)

    def test(self, i):
        return next(t for j, t in self.offers if j == i)

    def covers(self, high, reference, *, best_case=False):
        needed = sum(1 << i for i, t in enumerate(self.caps) if high[i] is None or high[i] > t)
        coverage = {}
        for i, p in self.offers:
            # For the common response, every test's upper interval is attained
            # at the largest admissible reference resistance plus twice error.
            end = reference[i] if best_case else reference[i] + 2 * p.error / p.read
            mask = sum(1 << j for j, t in enumerate(self.caps) if self.precedes[j][i] and end <= t)
            if mask & needed:
                coverage[i] = mask & needed
        return needed, coverage


def history(spec, ask, base, menu, report, prior):
    """Replay every paid observation under its original acquisition contract."""
    if prior is None:
        return [], {}
    fields(prior, ("probes", "document", "returns"))
    doc = prior["document"]
    actions = prior["probes"]
    observed = prior["returns"]
    options = dict(menu=menu, report=report)
    previous = carryover.check(spec, ask, base, actions, doc, returns=observed, **options)
    require(
        previous["status"] not in ("request", "aborted", "unresolved"),
        "Finish or separately review the prior session",
    )
    rows = []
    if observed is not None:
        job = carryover.prepare(spec, ask, base, actions, **options)
        plan = doc["proof"]["plan"]
        purchases = job.rig.probes(plan["steps"]) if job.rig else job.tests(job.mask(plan["tests"]))
        for i, row in enumerate(observed["readings"]):
            t = purchases[i]
            y = scalar(row["contrast_mv"])
            rows.append((t.prefix, (y - t.error) / t.read, (y + t.error) / t.read))
    return rows, dict(
        status=previous["status"],
        contrasts=len(rows),
        spent=previous["spent"],
        unit=previous["unit"],
    )


def prepare(spec, ask, base, fixture, *, menu=None, report=None, prior=None):
    fields(
        fixture,
        (
            "format",
            "slot_ns",
            "condition",
            "budget",
            "permitted",
            "reason",
            "model",
            "read_ma",
            "error_mv",
            "peak_ma",
            "max_prefix_slots",
            "service_fraction",
            "reuse_prior",
        ),
        ("retention", "slots", "try_remaining"),
    )
    require(fixture["format"] == "fork.matched-prefix/1", "Use a matched-prefix fixture")
    retry = fixture.get("try_remaining", False)
    require(type(retry) is bool, "State whether optional continuation is authorized")
    words(fixture["condition"])
    words(fixture["reason"])
    period = scalar(fixture["slot_ns"])
    require(period == scalar(spec["slot_ns"]), "Different clock or slot width")
    require(
        type(fixture["permitted"]) is bool and fixture["reuse_prior"] is (prior is not None),
        "State permission and explicitly bind or omit the earlier contrasts",
    )
    model = fixture["model"]
    require(
        model in ("ordered", "independent") and ("retention" in fixture) == (model == "ordered"),
        "Only ordered histories use a retention interval",
    )
    if model == "ordered":
        a, b = map(scalar, items(fixture["retention"], 2))
        require(0 <= a <= b <= 1, "Retention must lie in [0,1]")
    peak, read, error, fraction = map(
        scalar,
        (fixture["peak_ma"], fixture["read_ma"], fixture["error_mv"], fixture["service_fraction"]),
    )
    require(
        peak >= read > 0 and error >= 0 and 0 <= fraction <= 1,
        "Check readout, error and reference fraction",
    )
    length = natural(fixture["max_prefix_slots"])
    require(length <= 127, "At most 127 conditioning slots")
    budget = natural(fixture["budget"], zero=True)
    x, cold, contact = carryover.baseline(spec, ask, base, menu, report)
    original, note = history(spec, ask, base, menu, report, prior)
    allowed = None
    if "slots" in fixture:
        allowed = items(fixture["slots"], len(x), allow_empty=True)
        require(
            all(natural(i) <= len(x) for i in allowed) and len(set(allowed)) == len(allowed),
            "Use distinct one-based read slots from the fixed profile",
        )
    level = scalar(spec["claim"]["limit"])
    knee = scalar(ask["linear_through_ma"])
    # Every in-band history has known zero excess. Off-band histories with
    # no ensuing current are immaterial. Keep unknowns only for active slots.
    slots = tuple(i + 1 for i, v in enumerate(x) if v > 0 and any(u > knee for u in x[:i]))
    if cold is None:
        slots = ()
        cold = ()
    caps = tuple((level - cold[i - 1]) / x[i - 1] for i in slots)
    require(all(v >= 0 for v in caps), "The cold schedule already exceeds its limit")
    prefixes = (*(x[: i - 1] for i in slots), (), *(k for k, _, _ in original))
    start = len(slots)
    saved = (
        (start, Q(0), Q(0)),
        *((i, lo, hi) for i, (_, lo, hi) in enumerate(original, start + 1)),
    )

    def feature(prefix):
        if model == "ordered":
            return exposure(prefix, knee)
        # A history in the certified band cannot have accumulated excess.
        if not any(u > knee for u in prefix):
            return ()
        start = next(i for i, u in enumerate(prefix) if u)
        return tuple(prefix[start:])

    def leq(p, r):
        if model == "independent":
            return not p or p == r
        return positive_point(difference(p, r), a, b) is None

    values = tuple(map(feature, prefixes))
    partial = tuple(tuple(leq(p, r) for r in values) for p in values)
    offers = []
    exclusions = {}
    for i, slot in enumerate(slots):
        key = f"slot-{slot}"
        seq = prefixes[i]
        if not fixture["permitted"] or (allowed is not None and slot not in allowed):
            exclusions[key] = "not_permitted"
        elif len(seq) > length or max(seq) > peak:
            exclusions[key] = "outside_contrast_limits"
        else:
            offers.append((i, carryover.Probe(key, seq, read, error, 1, ())))
    return Task(
        sha([FORMAT, spec, ask, base, fixture, menu, report, prior]),
        spec["source"],
        x,
        cold,
        contact,
        level,
        period,
        model,
        slots,
        prefixes,
        saved,
        caps,
        partial,
        tuple(offers),
        fraction,
        budget,
        note,
        exclusions,
        retry,
    )


def compatible(low, high):
    return all(b is None or a <= b for a, b in zip(low, high, strict=True))


def initial(task):
    low, high = task.extrema(task.prior)
    ref = tuple((i, Q(0), task.fraction * t) for i, t in enumerate(task.caps))
    _, ceiling = task.extrema(task.prior + ref)
    return low, high, ceiling


def violation(task, low, high, j):
    """One isotone table, valid together on all prior and deployment histories."""
    cap = task.caps[j]
    breach = high[j] if high[j] is not None else max([cap, *low]) + 1
    values = tuple(max(y, breach) if task.precedes[j][i] else y for i, y in enumerate(low))
    require(compatible(values, high) and values[j] > cap, "No compatible breach at this slot")
    require(
        all(
            not task.precedes[i][k] or a <= b
            for i, a in enumerate(values)
            for k, b in enumerate(values)
        ),
        "Response table violates the assumed order",
    )
    v = list(task.cold)
    for i, slot in enumerate(task.slots):
        v[slot - 1] += values[i] * task.xs[slot - 1]
    return dict(
        slot=task.slots[j],
        drop_mv=v,
        excess_ohm=values,
        histories_ma=task.prefixes,
        breach_mv=v[task.slots[j] - 1] - task.level,
    )


def actual(task, observed):
    low, high = task.extrema(observed)
    if not compatible(low, high):
        return dict(
            status="inconsistent",
            reason="No nonnegative history response fits all these observations.",
        )
    failures = [j for j, t in enumerate(task.caps) if high[j] is None or high[j] > t]
    if not failures:
        v = list(task.cold)
        for j, slot in enumerate(task.slots):
            v[slot - 1] += task.xs[slot - 1] * high[j]
        require(max(v) <= task.level, "Upper bound exceeds the brief")
        return dict(
            status="verified",
            verified_profile_ma=task.xs,
            per_slot_upper_mv=v,
            peak_bound_mv=max(v),
        )
    forced = [j for j in failures if low[j] > task.caps[j]]
    return dict(
        status="counterexample",
        alternative=violation(task, low, high, (forced or failures)[0]),
        unresolved_slots=[task.slots[j] for j in failures],
        forced_on_cold_contact=bool(forced),
    )


def verify_cover(task, needed, coverage, proof):
    """Verify every cheaper adaptive path by a DAG of count lower bounds."""
    fields(proof, ("selected", "lower"))
    if proof["selected"] is None:
        require(proof["lower"] == [], "No search tree needed for an uncovered target")
        uncovered = [
            i
            for i in range(len(task.slots))
            if needed & (1 << i) and all(not m & (1 << i) for m in coverage.values())
        ]
        require(uncovered, "Every target has a covering action")
        return None, uncovered
    chosen = items(proof["selected"], len(task.offers), allow_empty=True)
    remaining = needed
    for i in chosen:
        require(
            type(i) is int and i in coverage and coverage[i] & remaining,
            "Ineligible or redundant prefix in the cover",
        )
        remaining &= ~coverage[i]
    require(remaining == 0, "The proposed contrasts leave a slot exposed")
    # Each node asserts that at least k contrasts are required on its subset.
    # Select one outstanding slot. Any cover must include one of its actions.
    lower = {0: 0}
    for node in items(proof["lower"], 16384, allow_empty=True):
        fields(node, ("mask", "pivot", "bound"))
        m = node["mask"]
        pivot = natural(node["pivot"], zero=True)
        k = natural(node["bound"])
        require(
            type(m) is int
            and m > 0
            and m & needed == m
            and m not in lower
            and pivot < len(task.slots)
            and m & (1 << pivot),
            "Invalid count lemma",
        )
        for mask in coverage.values():
            if mask & (1 << pivot):
                require(lower.get(m & ~mask, 0) >= k - 1, "Missing child of a cheaper cover")
        lower[m] = k
    require(lower.get(needed, 0) >= len(chosen), "Could use fewer measurements")
    return tuple(chosen), []


def guaranteed(task, proof, returns):
    result = dict(
        source=task.origin,
        scope=SCOPE,
        model=task.model,
        profile_ma=task.xs,
        cold_upper_mv=task.cold,
        cold_contact=task.contact,
        limit_mv=task.level,
        slot_ns=task.period,
        unit="contrasts",
        budget=task.budget,
        excluded=task.exclusions,
        prior=task.history,
        service_fraction=task.fraction,
        active_slots=task.slots,
    )
    if not task.cold:
        require(proof is returns is None, "No simultaneous cold witness")
        return plain(
            dict(**result, status="unresolved", reason="No simultaneous cold response contact.")
        )
    first = actual(task, task.prior)
    if first["status"] != "counterexample":
        require(proof is returns is None, "No measurement can follow a terminal decision")
        return plain(dict(**result, **first, spent=0, remaining=task.budget))
    low, high, ceiling = initial(task)
    if not compatible(low, ceiling):
        require(proof is returns is None, "The service class is empty")
        return plain(
            dict(
                **result,
                **first,
                spent=0,
                remaining=task.budget,
                reason="Prior evidence excludes every reference with the requested headroom. No minimum price claimed.",
            )
        )
    if proof is None:
        require(returns is None, "No authorized order")
        return plain(
            dict(
                **result,
                status="unresolved",
                reason="No complete minimum-cover proof was supplied.",
            )
        )
    needed, coverage = task.covers(high, ceiling)
    chosen, missing = verify_cover(task, needed, coverage, proof)
    plan_id = sha([task.identity, proof])
    price = len(chosen) if chosen is not None else None
    # The maximal feasible reference is a common script for any next
    # contrast. All scores at query sites are finite, even off the menu.
    script = {t.name: ceiling[i] * t.read + t.error for i, t in task.offers}
    result.update(
        minimum_cost=price,
        plan_id=plan_id,
        tests=[task.test(i).name for i in chosen] if chosen is not None else None,
        remaining=task.budget,
        spent=0,
        common_contrast_mv=script,
        covers={
            task.test(i).name: [task.slots[j] for j in range(len(task.slots)) if m & (1 << j)]
            for i, m in coverage.items()
        },
    )
    if chosen is None or price > task.budget:
        require(returns is None, "No authorized plan")
        if chosen is None:
            script_rows = tuple(
                (i, ceiling[i], ceiling[i] + 2 * t.error / t.read) for i, t in task.offers
            )
            below, above = task.extrema((*task.prior, *script_rows))
            return plain(
                dict(
                    **result,
                    status="insufficient_menu",
                    alternative=violation(task, below, above, missing[0]),
                    uncovered_slots=[task.slots[j] for j in missing],
                    reason="No permitted prefix can guarantee these slots with the declared read error.",
                )
            )
        return plain(
            dict(
                **result,
                status="over_budget",
                alternative=first["alternative"],
                reason="The smallest complete contrast set exceeds the count budget.",
            )
        )
    tests = [task.test(i) for i in chosen]
    rows = carryover.records(task, returns, plan_id, tests)
    observed = task.prior
    z = first
    for index, row in enumerate(rows):
        require(
            z["status"] == "counterexample" and not z["forced_on_cold_contact"],
            "Acquisition after stopping",
        )
        if "abort" in row:
            require(len(rows) == index + 1, "A return followed an abort")
            z = dict(status="aborted", reason=row["abort"])
            break
        t = tests[index]
        y = scalar(row["contrast_mv"])
        observed = (*observed, (chosen[index], (y - t.error) / t.read, (y + t.error) / t.read))
        z = actual(task, observed)
    spent = len(rows)
    result.update(spent=spent, remaining=task.budget - spent)
    if z["status"] == "counterexample":
        if spent < len(tests) and not z["forced_on_cold_contact"]:
            z.update(status="request", request=tests[spent].request())
        elif z["forced_on_cold_contact"]:
            z["reason"] = "On the admissible upper cold response a violation is now unavoidable."
        else:
            z["reason"] = (
                "A compatible history still defeats this revision. The headroom guarantee no longer applies."
            )
    return plain(dict(**result, **z))


def replay(task, proof, returns):
    if not task.retry:
        return guaranteed(task, proof, returns)
    from .opportunity import assess

    return assess(task, proof, returns)


def document(task, proof, returns):
    return dict(
        format=FORMAT,
        inputs=task.identity,
        proof=proof,
        returns=sha(returns) if returns is not None else None,
        result=replay(task, proof, returns),
    )


def check(spec, ask, base, fixture, document, *, menu=None, report=None, prior=None, returns=None):
    task = prepare(spec, ask, base, fixture, menu=menu, report=report, prior=prior)
    fields(document, ("format", "inputs", "proof", "returns", "result"))
    require(
        document["format"] == FORMAT
        and document["inputs"] == task.identity
        and document["returns"] == (sha(returns) if returns is not None else None),
        "Different matched-prefix job, evidence or permissions",
    )
    r = replay(task, document["proof"], returns)
    require(encode(document["result"]) == encode(r), "Altered matched-prefix decision")
    return r
