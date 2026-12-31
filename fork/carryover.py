"""Replay a decision about history-dependent resistance on a fixed revision.

Only a differential return is observed. The counterfactual hidden state is
zero on the earlier in-band pilot, and every old one-slot measurement starts
at rest. Thus those experiments retain their original explanations.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import portfolio, qualification
from .calibration import linear_voltage
from .ingest import attestation
from .io import Q, encode, fields, items, label, natural, plain, q, require, sha, words
from .retention import ZERO, exclude, exposure, failure, interpolate, modes, order, realize, score
from .trace import current, scalar

FORMAT = "fork.carryover/1"
RETURNS = "fork.carryover-returns/1"
SCOPE = (
    "Fixed verified revision, slot means only. Unknown positive mixture of geometric "
    "decays with monotone excess resistance. Only a matched three-arm contrast is "
    "observed. Exact currents, common reset and independent authorization required. No actuation."
)
ORIGIN = (ZERO, Q(0), Q(0))


@dataclass(frozen=True)
class Probe:
    name: str
    prefix: tuple
    read: Q
    error: Q
    cost: int | Q
    stress: tuple

    def request(self):
        return dict(
            id=self.name,
            prefix_ma=self.prefix,
            read_ma=self.read,
            error_mv=self.error,
            cost=self.cost,
            arms_ma=[
                (*self.prefix, self.read),
                (*self.prefix, Q(0)),
                (*(Q(0) for _ in self.prefix), self.read),
            ],
            contrast="Final-slot drop on arm 1 minus arms 2 and 3, each from reset.",
        )


@dataclass(frozen=True)
class Case:
    identity: str
    origin: str
    profile: tuple
    upper: tuple
    level: Q
    limits: tuple
    exposures: tuple
    probes: tuple
    excluded: dict
    count: int
    budget: int | Q
    unit: str
    contact: dict
    rig: object | None = None

    @property
    def attained(self):
        return self.contact["status"] != "unresolved"

    def targets(self):
        for slot, (x, v, p) in enumerate(
            zip(self.profile, self.upper, self.exposures, strict=True), 1
        ):
            if x > 0 and p != ZERO:
                yield slot, p, (self.level - v) / x

    def mask(self, names):
        ids = [a.name for a in self.probes]
        mask = 0
        for name in items(names, len(ids), allow_empty=True):
            require(name in ids, "Unknown or forbidden contrast")
            mask |= 1 << ids.index(name)
        require(self.names(mask) == names, "Use distinct contrasts in cost and name order")
        return mask

    def tests(self, mask):
        return tuple(v for k, v in enumerate(self.probes) if mask & (1 << k))

    def names(self, mask):
        return [a.name for a in self.tests(mask)]

    def bill(self, mask):
        return sum(a.cost for a in self.tests(mask))


def baseline(spec, ask, base, menu, report):
    """Attempt a simultaneous response contact after the cold calibration.

    A favorable measurement can exclude the old maximum first coefficient.
    Clip it to the new upper slope, then test ALL pilot equations, including
    shared amplitudes, and a passive extension with the old lag ceilings.
    A failed contact must not be used to produce a physical counterexample.
    """
    from .meter import value
    from .trace import components, parse, unpack

    if menu is not None:
        z = portfolio.check(spec, ask, menu, base, report=report)
        envelope = base["proof"]["core"]["envelope"] if z["status"] == "verified" else None
    else:
        z = qualification.check(spec, ask, base, report=report)
        envelope = (
            base["proof"]["price"]["proof"]["envelope"] if z["status"] == "verified" else None
        )
    require(z["status"] == "verified", "First verify a cold revision")
    x = current(z["verified_profile_ma"])
    p = parse(spec)
    h = components(unpack(p, envelope))
    obs = z.get("observation")
    knee = scalar(ask["linear_through_ma"])
    gain = h[0]
    curve = [(Q(0), Q(0)), (knee, gain * knee)]
    slope = gain
    if obs and menu is not None:
        gain = q(obs["instantaneous_ohm"])
        curve = [tuple(map(q, k)) for k in obs["maximal_response"]]
        slope = q(obs["continuation_ohm"])
    elif obs:
        delivered = q(report["delivered_ma"])
        cap = q(report["drop_mv"]) + p.fixture.noise
        gain = min(h[0], cap / delivered)
        slope = (cap - gain * knee) / (delivered - knee)
        curve = [(Q(0), Q(0)), (knee, gain * knee), (delivered, cap)]
    require(gain <= h[0] and max(x) <= curve[-1][0], "Schedule beyond the paid range")
    contact = "original"
    if gain < h[0]:
        try:
            h = components(unpack(p, dict(lag_ohm=[gain, *h[1:]])))
        except ValueError:
            # The original cold receipt still has a sound upper bound.
            # No assumption of independent attainability is made.
            return x, None, dict(status="unresolved", new_gain_ohm=gain)
        contact = "recovered"
    bound = [v - h[0] * u + value(curve, u) for u, v in zip(x, linear_voltage(h, x), strict=True)]
    require(max(bound) <= q(z["peak_bound_mv"]), "Updated envelope exceeds the paid bound")
    return x, bound, dict(status=contact, impulse_ohm=h, total_ma_mv=curve, continuation_ohm=slope)


def prepare(spec, ask, base, probes, *, menu=None, report=None):
    if type(probes) is dict and probes.get("format") == "fork.carryover-range/1":
        from .conditioning import setup

        return setup(spec, ask, base, probes, menu, report)
    fixed, upper, contact = baseline(spec, ask, base, menu, report)
    fields(
        probes,
        (
            "format",
            "condition",
            "slot_ns",
            "retention",
            "unit",
            "budget",
            "max_tests",
            "peak_ma",
            "max_prefix_slots",
            "permitted",
            "reason",
            "offers",
        ),
    )
    require(probes["format"] == "fork.carryover-probes/1", "Expected fork.carryover-probes/1")
    require(type(probes["permitted"]) is bool, "Declare independent permission for contrast tests")
    words(probes["reason"])
    words(probes["condition"])
    require(
        scalar(probes["slot_ns"]) == scalar(spec["slot_ns"]), "Contrast and cold clocks must match"
    )
    a, b = map(scalar, items(probes["retention"], 2))
    require(0 <= a <= b <= 1, "Retention must lie in [0,1]")
    peak = scalar(probes["peak_ma"])
    length = natural(probes["max_prefix_slots"])
    require(peak > 0 and length <= 64, "Use positive peak and at most 64 conditioning slots")
    k = scalar(ask["linear_through_ma"])
    permitted = []
    excluded = {}
    names = set()
    for p in items(probes["offers"], 8, allow_empty=True):
        fields(p, ("id", "prefix_ma", "read_ma", "error_mv", "cost", "permitted", "reason"))
        key = label(p["id"])
        require(
            key not in names and type(p["permitted"]) is bool, "Check probe names and permission"
        )
        names.add(key)
        words(p["reason"])
        seq = current(p["prefix_ma"])
        read, err = map(scalar, (p["read_ma"], p["error_mv"]))
        cost = natural(p["cost"])
        require(
            read > 0 and min(seq) >= 0 and err >= 0,
            "Use nonnegative holds, positive read current and a valid error",
        )
        if not probes["permitted"] or not p["permitted"]:
            excluded[key] = "not_permitted"
        elif max(read, *seq) > peak or len(seq) > length:
            excluded[key] = "outside_contrast_limits"
        else:
            permitted.append(Probe(key, seq, read, err, cost, exposure(seq, k)))
    x = current(list(fixed))
    level = scalar(spec["claim"]["limit"])
    v = tuple(map(q, upper)) if upper is not None else ()
    require(
        (upper is None or (len(x) == len(v) and max(v) <= level)) and min(x) >= 0,
        "Check the static upper response",
    )
    return Case(
        sha([FORMAT, spec, ask, menu, base, report, probes]),
        spec["source"],
        x,
        v,
        level,
        (a, b),
        tuple(exposure(x[:t], k) for t in range(len(x))),
        tuple(sorted(permitted, key=lambda u: (u.cost, u.name))),
        excluded,
        natural(probes["max_tests"], zero=True),
        natural(probes["budget"], zero=True),
        words(probes["unit"]),
        contact,
    )


def intervals(tests, readings=None):
    """Resistance boxes. The common reference reports +error on every query."""
    values = [ORIGIN]
    if readings is None:
        readings = [t.error for t in tests]
    for t, y in zip(tests, readings, strict=True):
        values.append((t.stress, max(Q(0), (y - t.error) / t.read), (y + t.error) / t.read))
    return tuple(values)


def upper_bounds(job, boxes, proof):
    fields(proof, ("modes", "comparisons"))
    atoms = modes(proof["modes"], job.limits)
    fit = realize(boxes, atoms)
    rows = order(boxes)
    bounds = list(job.upper)
    targets = list(job.targets())
    certs = items(proof["comparisons"], len(targets), allow_empty=True)
    for (slot, p, cap), weights in zip(targets, certs, strict=True):
        constraints, ceilings = failure(rows, p, cap, boxes)
        lam = exclude(constraints, weights, job.limits)
        # At least one positively weighted target comparison must fail.
        # Comparisons coming from the evidence hold strictly for every fit.
        active = [u for u, w in zip(ceilings, lam[len(rows) :], strict=True) if w]
        require(active, "A voltage bound must use a target comparison")
        bounds[slot - 1] += max(active) * job.profile[slot - 1]
    require(max(bounds) <= job.level, "The expanded ceiling fails")
    return dict(
        compatible_modes=atoms,
        compatible_curve=fit,
        per_slot_upper_mv=bounds,
        peak_bound_mv=max(bounds),
        verified_profile_ma=job.profile,
    )


def opponent(job, tests, boxes, proof):
    fields(proof, ("slot", "modes"))
    i = natural(proof["slot"])
    require(i <= len(job.profile) and job.profile[i - 1] > 0, "Invalid witness slot")
    atoms = modes(proof["modes"], job.limits)
    cap = (job.level - job.upper[i - 1]) / job.profile[i - 1]
    curve = realize(boxes, atoms, breach=(job.exposures[i - 1], cap))

    def loss(row):
        return interpolate(curve, score(row, atoms))

    predicted = [t.read * loss(t.stress) for t in tests]
    for t, v, (_, lo, hi) in zip(tests, predicted, boxes[1:], strict=True):
        require(lo * t.read <= v <= hi * t.read, "Counterexample misses an observation")
    volts = [
        v + x * loss(row) for v, x, row in zip(job.upper, job.profile, job.exposures, strict=True)
    ]
    require(job.attained and volts[i - 1] > job.level, "No attained violation")
    return dict(
        slot=i,
        retention_mass=atoms,
        stress_to_ohm=curve,
        predicted_contrast_mv=predicted,
        drop_mv=volts,
        breach_mv=volts[i - 1] - job.level,
        exposure=score(job.exposures[i - 1], atoms),
    )


def price(job, plan):
    """A feasible batch plus explicit common-transcript opponents for cheaper sets."""
    fields(plan, ("tests", "sufficient", "refutations"))
    if plan["tests"] is None:
        require(plan["sufficient"] is None, "Unexpected upper certificate")
        selected = minimum = None
    else:
        selected = job.mask(plan["tests"])
        require(selected.bit_count() <= job.count, "Acquisition count above limit")
        upper_bounds(job, intervals(job.tests(selected)), plan["sufficient"])
        minimum = job.bill(selected)
    failures = []
    challenge = None
    best = (-1, -1)
    for bad in items(plan["refutations"], 1 << len(job.probes), allow_empty=True):
        fields(bad, ("set", "failure"))
        mask = job.mask(bad["set"])
        tests = job.tests(mask)
        witness = opponent(job, tests, intervals(tests), bad["failure"])
        priority = (len(witness["retention_mass"]), job.bill(mask))
        if (
            priority > best
            and mask.bit_count() <= job.count
            and (minimum is None or job.bill(mask) < minimum)
        ):
            best = priority
            challenge = dict(
                tests=job.names(mask),
                common_contrast_mv=[t.error for t in tests],
                alternative=witness,
            )
        failures.append(mask)
    require(
        all(
            any((m & v) == m for v in failures)
            for m in range(1 << len(job.probes))
            if m.bit_count() <= job.count and (minimum is None or job.bill(m) < minimum)
        ),
        "Missing counterexample for a cheaper set of measurements",
    )
    return selected, minimum, challenge


def records(job, returns, plan_id, tests):
    if returns is None:
        return []
    fields(returns, ("format", "parent", "readings"))
    require(
        returns["format"] == RETURNS and returns["parent"] == plan_id, "Different contrast order"
    )
    rows = items(returns["readings"], len(tests))
    for t, row in zip(tests, rows, strict=False):
        key = "abort" if "abort" in row else "contrast_mv"
        fields(row, ("id", "reference", key), ("approval",))
        require(row["id"] == t.name, "The reading does not match the next authorized contrast")
        words(row["reference"])
        if key == "abort":
            words(row[key])
        else:
            scalar(row[key])
        if job.origin == "permissioned":
            require("approval" in row, "Every real contrast requires local approval")
            attestation(row["approval"])
        else:
            require("approval" not in row, "Mixed evidence sources")
    return rows


def state(job, tests, rows, certificate):
    """Evaluate a transcript prefix without calling the search engine."""
    if rows and "abort" in rows[-1]:
        require(certificate is None, "Unexpected proof for an aborted acquisition")
        return dict(status="aborted", reason=rows[-1]["abort"])
    if certificate is None:
        return dict(status="unresolved", reason="No conclusive separation or coverage certificate.")
    captured = tests[: len(rows)]
    boxes = intervals(captured, [q(r["contrast_mv"]) for r in rows])
    fields(certificate, ("kind", "proof"))
    proof = certificate["proof"]
    if certificate["kind"] == "inconsistent":
        if any(hi < lo for _, lo, hi in boxes):
            require(proof is None, "Unexpected comparison for a negative upper limit")
        else:
            exclude(order(boxes), proof, job.limits)
        return dict(
            status="inconsistent",
            reason="No common decay spectrum and monotone resistance fits the contrasts.",
        )
    if certificate["kind"] == "safe":
        return dict(status="verified", **upper_bounds(job, boxes, proof))
    require(certificate["kind"] == "opponent", "Unknown contrast certificate")
    z = opponent(job, captured, boxes, proof)
    if len(rows) < len(tests) and all(low == 0 for _, low, _ in boxes):
        return dict(status="request", alternative=z, request=tests[len(rows)].request())
    return dict(
        status="counterexample",
        alternative=z,
        reason="The fixed revision can exceed the limit in a compatible system.",
    )


def evaluate(job, proof, returns):
    fields(proof, ("plan", "stages"))
    plan = proof["plan"]
    base = dict(
        scope=SCOPE,
        source=job.origin,
        unit=job.unit,
        excluded=job.excluded,
        cold_upper_mv=job.upper,
        cold_contact=job.contact,
        profile_ma=job.profile,
        limit_mv=job.level,
        budget=job.budget,
        retention=job.limits,
    )
    if plan is None:
        require(returns is None and proof["stages"] == [], "No priced experiment")
        reason = (
            "The cold envelope has no certified simultaneous contact. A loose upper bound cannot refute a revision."
            if not job.attained
            else "Search limit. No complete price certificate was supplied."
        )
        return plain(dict(**base, status="unresolved", reason=reason))
    require(job.attained, "A sharp price requires a simultaneous cold upper contact")
    if job.rig is not None:
        from .conditioning import verify

        tests, minimum, charge = verify(job, plan)
        extra = dict(**charge, tests=[t.name for t in tests] if minimum is not None else None)
    else:
        selected, minimum, challenge = price(job, plan)
        tests = job.tests(selected or 0)
        extra = dict(
            tests=plan["tests"], failure_proofs=len(plan["refutations"]), challenge=challenge
        )
    plan_id = sha([job.identity, plan])
    rows = records(job, returns, plan_id, tests)
    stages = items(proof["stages"], len(tests) + 1)
    require(len(stages) == len(rows) + 1, "One proof for each acquired prefix")
    spent = sum(t.cost for t in tests[: len(rows)])
    require(spent <= job.budget, "Acquisition budget exceeded")
    result = dict(
        **base,
        plan_id=plan_id,
        minimum_cost=minimum,
        **extra,
        spent=spent,
        remaining=job.budget - spent,
        contrasts=len(rows),
    )
    z = {}
    for i, certificate in enumerate(stages):
        if i:
            require(z["status"] == "request", "An acquisition followed a terminal decision")
        z = state(job, tests, rows[:i], certificate)
        if minimum is None or minimum > job.budget:
            require(not rows and "alternative" in z, "No paid reading is authorized")
            z.pop("request", None)
            if minimum is None:
                if job.rig is not None:
                    z.update(
                        status="insufficient_range",
                        reason=(
                            "The contrast fixture has no permission."
                            if not job.rig.permitted
                            else "Even the full-length maximum-current prefix cannot guarantee this profile."
                        ),
                    )
                else:
                    z.update(
                        status="insufficient_menu",
                        reason="No permitted set within the test count covers this profile.",
                    )
            else:
                z.update(
                    status="over_budget",
                    reason="The least sufficient combination exceeds the budget.",
                )
    return plain(dict(**result, **z))


def check(spec, ask, base, probes, document, *, menu=None, report=None, returns=None):
    job = prepare(spec, ask, base, probes, menu=menu, report=report)
    fields(document, ("format", "inputs", "returns", "proof", "result"))
    require(
        document["format"] == FORMAT
        and document["inputs"] == job.identity
        and document["returns"] == (sha(returns) if returns is not None else None),
        "Different profile, cold proof, permissions or physical observations",
    )
    result = evaluate(job, document["proof"], returns)
    require(encode(result) == encode(document["result"]), "Altered carryover decision")
    return result
