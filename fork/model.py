"""Model-independent measure cones, bounded observations and claim compilation."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

from .io import Q, fields, items, label, natural, q, require, words
from .poly import at, combine, nonnegative, ratio


@dataclass(frozen=True)
class Group:
    name: str
    stage: int
    cap: Q
    lo: Q
    hi: Q
    kernels: tuple
    mode: str = "generic"
    quality: Q = 0


@dataclass(frozen=True)
class Action:
    key: str
    cost: int
    errors: tuple
    permit: bool
    reason: str


@dataclass(frozen=True)
class Model:
    design_id: str
    channels: tuple[str, ...]
    groups: tuple[Group, ...]
    claim: tuple[Q, ...]
    offset: Q
    limit: Q
    resolution: Q
    unit: str
    condition: str
    assumptions: tuple[str, ...]
    evidence: tuple
    menu: tuple[Action, ...]
    budget: int
    spent: int
    price_unit: str
    used: tuple[str, ...]
    source: str

    @property
    def stages(self):
        return tuple(sorted({g.stage for g in self.groups}))

    def stage(self, level):
        return replace(self, groups=tuple(g for g in self.groups if g.stage <= level))

    @property
    def allowed(self):
        return tuple(a for a in self.menu if a.permit and a.key not in self.used)

    def action(self, key):
        for a in self.allowed:
            if a.key == key:
                return a
        raise ValueError("Unknown, forbidden or spent action")

    def value(self, vector):
        return self.offset + dot(self.claim, vector)

    def predictions(self, atoms):
        """Check feasibility and compute the full signed response exactly."""
        return response(self.groups, len(self.channels), atoms)

    def validate(self, atoms):
        v = self.predictions(atoms)
        require(all(abs(v[i] - y) <= e for i, y, e in self.evidence), "Witness violates evidence")
        return v


def dot(a, b):
    return sum((x * y for x, y in zip(a, b, strict=True) if x), Q(0))


@lru_cache(maxsize=8192)
def values(g, t):
    return tuple(at(k, t) for k in g.kernels)


def response(groups, n, atoms):
    out = [Q(0)] * n
    names = {g.name: g for g in groups}
    mass = {g.name: Q(0) for g in groups}
    for row in items(atoms, 1024, allow_empty=True):
        require(type(row) is list and len(row) == 3 and row[0] in names, "Malformed atom")
        g = names[row[0]]
        t, w = q(row[1]), q(row[2])
        require(g.lo <= t <= g.hi and w > 0, "Atom outside range or nonpositive")
        mass[g.name] += w
        require(mass[g.name] <= g.cap, "Block mass exceeded")
        for i, v in enumerate(values(g, t)):
            if v:
                out[i] += w * v
    return tuple(out)


def compose(g, weights):
    return combine(tuple((w, k) for w, k in zip(weights, g.kernels, strict=True) if w))


def vector(channels, mapping):
    require(
        isinstance(mapping, dict) and mapping and mapping.keys() <= set(channels),
        "Check named channels",
    )
    return tuple(q(mapping.get(k, 0)) for k in channels)


def generic(plant, claim):
    fields(plant, ("kind", "channels", "blocks"))
    ch = tuple(label(k) for k in items(plant["channels"], 100))
    groups = []
    for raw in items(plant["blocks"], 32):
        fields(raw, ("id", "stage", "span", "cap", "response"))
        low, high = map(q, raw["span"])
        require(type(raw["span"]) is list and 0 <= low <= high, "Use a nonnegative latent interval")
        mapping = raw["response"]
        require(
            type(mapping) is dict and mapping and mapping.keys() <= set(ch),
            "Expected response channels",
        )
        kernels = []
        for key in ch:
            pair = items(mapping.get(key, [[0], [1]]), 2)
            n, d = pair
            kernels.append(ratio(tuple(map(q, items(n, 65))), tuple(map(q, items(d, 65)))))
        groups.append(
            Group(
                label(raw["id"]),
                natural(raw["stage"], zero=True),
                q(raw["cap"]),
                low,
                high,
                tuple(kernels),
            )
        )
    return ch, tuple(groups), linear(ch, claim)


def linear(channels, claim):
    fields(claim, ("format", "kind", "limit", "resolution", "weights", "unit"), ("offset",))
    require(claim["kind"] == "linear", "A rational adapter requires a linear claim")
    return vector(channels, claim["weights"]), q(claim.get("offset", 0)), words(claim["unit"])


def build(design, claim, evidence, budget):
    fields(design, ("format", "id", "condition", "assumptions", "plant"))
    fields(
        evidence,
        ("format", "condition", "source", "reference", "observations", "trials"),
        ("approval",),
    )
    fields(budget, ("format", "unit", "limit", "actions"))
    for name, doc in (
        ("design", design),
        ("claim", claim),
        ("evidence", evidence),
        ("budget", budget),
    ):
        require(doc["format"] == f"fork.{name}/1", "Unsupported " + name + " format")
    plant = design["plant"]
    if plant["kind"] == "rational":
        channels, groups, (weights, offset, unit) = generic(plant, claim)
    elif plant["kind"] == "impedance":
        from .ports import impedance

        channels, groups, (weights, offset, unit) = impedance(plant, claim)
    else:
        raise ValueError("Unsupported adapter")
    require(len(set(channels)) == len(channels), "Repeated channel name")
    require(
        len({g.name for g in groups}) == len(groups) and min(g.stage for g in groups) == 0,
        "Distinct blocks starting at stage 0 required",
    )
    for g in groups:
        require(g.cap > 0 and len(g.kernels) == len(channels), "Check block capacity")
        for _, d in g.kernels:
            require(
                nonnegative(d, g.lo, g.hi, strict=True),
                "Denominator not proved positive everywhere",
            )
    require(
        any(weights) and q(claim["resolution"]) > 0,
        "Require a nonconstant objective and positive resolution",
    )
    condition = words(design["condition"])
    require(
        evidence["condition"] == condition, "Evidence belongs to a different physical condition"
    )
    source = evidence["source"]
    require(source in ("synthetic", "archive", "permissioned"), "Unknown provenance")
    words(evidence["reference"])
    if source == "permissioned":
        from .ingest import attestation

        require(
            "approval" in evidence,
            "Real evidence requires a local permission, calibration and raw digest",
        )
        attestation(evidence["approval"])
    else:
        require("approval" not in evidence, "Approval only applies to permissioned evidence")
    menu = []
    for raw in items(budget["actions"], 32, allow_empty=True):
        fields(raw, ("id", "cost", "error", "permitted", "reason"))
        errors = raw["error"]
        require(
            isinstance(errors, dict) and errors and errors.keys() <= set(channels),
            "Unknown measurement channel",
        )
        err = tuple((channels.index(k), q(e)) for k, e in sorted(errors.items()))
        require(
            min(e for _, e in err) >= 0 and type(raw["permitted"]) is bool,
            "Invalid error or authorization",
        )
        menu.append(
            Action(
                label(raw["id"]), natural(raw["cost"]), err, raw["permitted"], words(raw["reason"])
            )
        )
    menu.sort(key=lambda a: a.key)
    require(len(set(a.key for a in menu)) == len(menu), "Repeated measurement ID")
    observations = []
    for obs in items(evidence["observations"], 128, allow_empty=True):
        fields(obs, ("channel", "value", "error"))
        i = channels.index(obs["channel"])
        e = q(obs["error"])
        require(e >= 0, "Negative evidence radius")
        observations.append((i, q(obs["value"]), e))
    spent = 0
    used = []
    for trial in items(evidence["trials"], 32, allow_empty=True):
        fields(trial, ("action", "values", "reference"), ("approval",))
        if source == "permissioned":
            require("approval" in trial, "Each physical trial needs acceptance")
            attestation(trial["approval"])
        else:
            require("approval" not in trial, "Unexpected approval for offline data")
        words(trial["reference"])
        key = trial["action"]
        hits = [a for a in menu if a.key == key and a.permit]
        require(len(hits) == 1 and key not in used, "Forbidden, missing or reused experiment")
        a = hits[0]
        require(
            isinstance(trial["values"], dict)
            and set(trial["values"]) == {channels[i] for i, _ in a.errors},
            "Trial must provide exactly the requested measurements",
        )
        observations.extend((i, q(trial["values"][channels[i]]), e) for i, e in a.errors)
        spent += a.cost
        used.append(key)
    cap = natural(budget["limit"], zero=True)
    require(spent <= cap, "Recorded experiment cost exceeds budget")
    return Model(
        label(design["id"]),
        channels,
        groups,
        weights,
        offset,
        q(claim["limit"]),
        q(claim["resolution"]),
        unit,
        condition,
        tuple(words(v) for v in items(design["assumptions"], 32)),
        tuple(observations),
        tuple(menu),
        cap - spent,
        spent,
        words(budget["unit"]),
        tuple(used),
        source,
    )


@dataclass(frozen=True)
class Program:
    """A physical world or a pair of them. Constraints are row · response <= bound."""

    groups: tuple
    rows: tuple
    rhs: tuple
    objective: tuple
    offset: Q
    n: int
    worlds: int


def program(model, kind, selected=()):
    require(kind in ("max", "min", "pair", "feasible"), "Unknown proof type")
    pair = kind == "pair"
    worlds = 2 if pair else 1
    n = len(model.channels)
    zero = (Q(0),) * n
    rows = []
    limits = []

    def add(row, b):
        rows.append(tuple(row))
        limits.append(b)

    for j in range(worlds):
        for i, v, e in model.evidence:
            for sign in (-1, 1):
                row = [Q(0)] * (worlds * n)
                row[n * j + i] = Q(sign)
                add(row, sign * v + e)
    w = model.claim
    inv = tuple(-x for x in w)
    c = model.limit - model.offset
    if pair:
        add(w + zero, c)
        add(zero + inv, -c)
        for key in selected:
            for i, e in model.action(key).errors:
                for sign in (-1, 1):
                    row = [Q(0)] * (2 * n)
                    row[i], row[i + n] = Q(sign), Q(-sign)
                    add(row, 2 * e)
        obj, off = inv + w, Q(0)
    elif kind == "feasible":
        obj, off = zero, Q(0)
    else:
        obj, off = (w, model.offset) if kind == "max" else (inv, -model.offset)
    return Program(model.groups, tuple(rows), tuple(limits), obj, off, n, worlds)
