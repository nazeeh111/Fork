"""Finite net input work at a current-driven electrical one-port.

A waveform consists of signed, nonoverlapping triangular slots of common
shape. A stationary linear response gives a quadratic form in aperiodic
correlations. A repeatable time-dependent series resistance is optional.
All declarations and prices are advisory. No instrument is controlled.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from math import lcm

from .io import Q, fields, items, label, natural, q, require, words

FORMAT = "fork.work/1"
PROOF = "fork.work-plan/1"
MAX_SLOTS = 256


def dot(a, b):
    return sum((x * y for x, y in zip(a, b, strict=True) if x and y), Q(0))


def vector(values, n):
    return tuple(values) + (Q(0),) * (n - len(values))


@lru_cache(maxsize=128)
def correlations(x, n):
    """Aperiodic, no factor of two. Lag zero is squared drive amplitude."""
    d = lcm(*(a.denominator for a in x))
    require(d.bit_length() <= 512, "Incompatible drive denominators")
    z = [int(a * d) for a in x]
    return vector(
        [Q(sum(z[j] * z[j - k] for j in range(k, len(z))), d * d) for k in range(len(z))], n
    )


@dataclass(frozen=True)
class Probe:
    key: str
    drive: tuple
    cost: int
    noise: Q
    allowed: bool
    observed: Q | None = None

    def features(self, n):
        return correlations(self.drive, n), vector([x * x for x in self.drive], n)


@dataclass(frozen=True)
class Problem:
    target: tuple
    calibration: Q
    limit: Q
    guard: Q
    drift: Q
    budget: int
    reset: int
    slots: int
    fixed: Q
    linear: Q
    family: str
    history: tuple
    catalogue: tuple
    exposure: Q | None
    gain: Q | None

    @property
    def energy(self):
        return dot(self.target, self.target)

    @property
    def desired(self):
        return Probe("target", self.target, 0, Q(0), False)

    @property
    def center(self):
        return self.limit / self.energy

    def error(self, length):
        return self.fixed + self.linear * length

    def proposed(self, name, drive):
        return Probe(name, drive, self.reset + len(drive), self.error(len(drive)), True)


def signal(z, n, *, testing=True):
    x = tuple(map(q, items(z, n)))
    require(
        any(x) and max(map(abs, x)) <= (1 if testing else 1000), "Drive is zero or exceeds peak"
    )
    require(all(v.denominator <= 10**9 for v in x), "Drive resolution too fine")
    return x


def approval(spec, row):
    if spec["source"] == "permissioned":
        from .ingest import attestation

        require("approval" in row, "Missing calibration and permission")
        attestation(row["approval"])
    else:
        require("approval" not in row, "Mixed provenance")


def parse(spec):
    fields(
        spec,
        (
            "format",
            "id",
            "source",
            "reference",
            "condition",
            "target",
            "peak_ma",
            "slot_ns",
            "limit_pj",
            "guard_pj",
            "drift_ohm",
            "fixed_error_pj",
            "per_slot_error_pj",
            "family",
            "max_slots",
            "reset_slots",
            "budget_slots",
            "reason",
            "history",
            "actions",
        ),
        ("max_squared_sum", "min_active_gain"),
    )
    require(
        spec["format"] == FORMAT and spec["source"] in ("archive", "synthetic", "permissioned"),
        "Unknown work contract",
    )
    label(spec["id"])
    for name in ("reference", "condition", "reason"):
        words(spec[name])
    peak, dt, b, g, d, f, e = (
        q(spec[k])
        for k in (
            "peak_ma",
            "slot_ns",
            "limit_pj",
            "guard_pj",
            "drift_ohm",
            "fixed_error_pj",
            "per_slot_error_pj",
        )
    )
    require(
        peak > 0 and dt > 0 and b > g > 0 and f > 0 and min(e, d) >= 0,
        "Invalid scale, radius, limit or margin",
    )
    n = natural(spec["max_slots"])
    exposure = q(spec["max_squared_sum"]) if "max_squared_sum" in spec else None
    require(exposure is None or 0 < exposure <= n, "Positive per-trial sum of squares expected")
    reset = natural(spec["reset_slots"], zero=True)
    budget = natural(spec["budget_slots"], zero=True)
    policy = spec["family"]
    gain = q(spec.get("min_active_gain", 1)) if policy == "polarity" else None
    require(
        (gain is not None and 0 < gain <= 1) or (gain is None and "min_active_gain" not in spec),
        "Specify a nonzero minimum gain only for polarity-controlled replay",
    )
    require(
        n <= MAX_SLOTS and policy in ("all_signed", "listed", "replay", "polarity"),
        "Unknown menu or horizon",
    )
    target = signal(spec["target"], n, testing=False)
    require(target[0] and target[-1], "Trim exterior zero slots")
    if policy in ("polarity", "replay"):
        require(
            policy != "polarity" or exposure is None,
            "Set the polarity record length using max_slots",
        )
        require(n % len(target) == 0, "Use whole replay blocks for max_slots")
    history = []
    actions = []
    ids = {"target"}
    for raw in items(spec["history"], 24, allow_empty=True):
        fields(raw, ("id", "drive", "work_pj", "error_pj", "reference"), ("approval",))
        approval(spec, raw)
        key = label(raw["id"])
        words(raw["reference"])
        require(
            key not in ids and q(raw["error_pj"]) >= 0, "Duplicate reference or negative radius"
        )
        ids.add(key)
        history.append(
            Probe(key, signal(raw["drive"], n), 0, q(raw["error_pj"]), False, q(raw["work_pj"]))
        )
    for a in items(spec["actions"], 16, allow_empty=True):
        fields(a, ("id", "drive", "permitted", "reason", "extra_slots"))
        words(a["reason"])
        x = signal(a["drive"], n)
        require(
            exposure is None or not a["permitted"] or dot(x, x) <= exposure,
            "Listed drive exceeds exposure cap",
        )
        key = label(a["id"])
        require(
            policy == "listed" and type(a["permitted"]) is bool and key not in ids,
            "Invalid listed action",
        )
        ids.add(key)
        actions.append(
            Probe(
                key,
                x,
                reset + len(x) + natural(a["extra_slots"], zero=True),
                f + len(x) * e,
                a["permitted"],
            )
        )
    # (mA)^2 * ohm * ns / 3 divided by 1000 gives pJ for a triangular pulse.
    return Problem(
        target,
        peak * peak * dt / 3000,
        b,
        g,
        d,
        budget,
        reset,
        n,
        f,
        e,
        policy,
        tuple(history),
        tuple(actions),
        exposure,
        gain,
    )


def replay_amplitudes(p, drive):
    """One arbitrary design repeated in whole blocks at bounded signed gain."""
    L = len(p.target)
    require(len(drive) % L == 0, "Only integral copies of the replay block are permitted")
    factor = max(map(abs, p.target))
    ref = tuple(y / factor for y in p.target)
    out = []
    for i in range(0, len(drive), L):
        a = drive[i] / ref[0]
        require(
            abs(a) <= 1 and tuple(a * v for v in ref) == drive[i : i + L],
            "Outside the signed, peak-limited replay family",
        )
        out.append(a)
    require(
        p.gain is None or all(not v or abs(v) >= p.gain for v in out),
        "Outside the active amplitude range",
    )
    return tuple(out)


def abstract_replay(p):
    """Project from individual slots to the scalar block response."""
    size = len(p.target)
    peak = max(map(abs, p.target))
    history = tuple(replace(a, drive=replay_amplitudes(p, a.drive)) for a in p.history)
    return replace(
        p,
        history=history,
        target=(peak,),
        slots=p.slots // size,
        linear=size * p.linear,
        reset=0,
        family="all_signed",
        calibration=p.calibration * p.energy / (peak * peak),
        exposure=p.exposure * peak * peak / p.energy if p.exposure is not None else None,
    )


def from_rows(p, raw):
    choices = {a.key: a for a in p.catalogue if a.allowed}
    ids = {a.key for a in p.history} | {"target"}
    queries = []
    for row in items(raw, 16, allow_empty=True):
        fields(row, ("id", "drive"))
        key = label(row["id"])
        drive = signal(row["drive"], p.slots)
        require(
            p.exposure is None or dot(drive, drive) <= p.exposure,
            "Budgeted drive exceeds exposure cap",
        )
        require(key not in ids, "Duplicate request")
        if p.family == "listed":
            require(
                key in choices and choices[key].drive == drive, "Not a permitted listed waveform"
            )
            probe = choices[key]
        else:
            probe = p.proposed(key, drive)
        if p.family in ("polarity", "replay"):
            replay_amplitudes(p, drive)
        queries.append(probe)
        ids.add(key)
    return tuple(queries)


def rows(probes):
    return [dict(id=a.key, drive=a.drive) for a in probes]


def coefficients(p, port):
    """Exact discrete response of finite terminated lines and series resistance.

    round_trip is the number of slots per echo. Only echoes within the
    largest admitted record contribute. Each line is strictly passive at
    its termination, so every finite radius used for readout has a witness.
    """
    fields(port, ("series_ohm", "lines", "drift_ohm"))
    r = q(port["series_ohm"])
    require(r >= 0, "Negative series resistor")
    delta = tuple(map(q, items(port["drift_ohm"], p.slots, allow_empty=True)))
    require(not delta or len(delta) == p.slots, "Incomplete repeatable series variation")
    require(
        all(abs(v) <= p.drift and r + v >= 0 for v in delta),
        "Negative or excessive series variation",
    )
    result = [Q(0)] * p.slots
    result[0] = r
    for branch in items(port["lines"], p.slots, allow_empty=True):
        fields(branch, ("ohm", "load_ohm", "round_trip"))
        z, load = q(branch["ohm"]), q(branch["load_ohm"])
        step = natural(branch["round_trip"])
        require(z > 0 and load > 0 and step < p.slots, "Illegal delay or termination")
        result[0] += z
        reflect = (load - z) / (load + z)
        term = 2 * z
        for lag in range(step, p.slots, step):
            term *= reflect
            result[lag] += term
    return tuple(v * p.calibration for v in result), vector(
        [v * p.calibration for v in delta], p.slots
    )


def work(p, moments, probe):
    c, e = probe.features(p.slots)
    return dot(c, moments[0]) + dot(e, moments[1])


def measure(p, port, probe):
    return work(p, coefficients(p, port), probe)


def baseline(ohm):
    return dict(series_ohm=ohm, lines=[], drift_ohm=[])


def line(z, reflect, lag):
    return dict(ohm=z, load_ohm=z * (1 + reflect) / (1 - reflect), round_trip=lag)


def matches(p, moments, history):
    return all(abs(work(p, moments, row) - row.observed) <= row.noise for row in history)


def materialize(p, coeff, drift):
    """Realize a signed lag vector by a series bank with positive terminations.

    Every branch sets its first missing echo. Later echoes are corrected
    in increasing lag order. A negative remaining series resistor means
    this particular construction did not find a physical realization.
    """
    values = [w / p.calibration for w in coeff]
    branch = []
    for k in range(1, p.slots):
        if not values[k]:
            continue
        z = 2 * abs(values[k])
        reflect = Q(1 if values[k] > 0 else -1, 4)
        branch.append(line(z, reflect, k))
        values[0] -= z
        term = 2 * z
        for i in range(k, p.slots, k):
            term *= reflect
            values[i] -= term
    deviation = [x / p.calibration for x in drift] if any(drift) else []
    if values[0] + min([Q(0), *deviation]) < 0:
        return None
    doc = dict(series_ohm=values[0], lines=branch, drift_ohm=deviation)
    require(coefficients(p, doc) == (tuple(coeff), tuple(drift)), "Incorrect synthesis")
    return doc
