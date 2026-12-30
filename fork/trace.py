"""One-port qualification from synchronous current and voltage histories.

Each signed current level in mA is held for one full slot. The observation
is the slot mean voltage drop in mV at the same port. Measurements and
proposals start at rest. No circuit topology or order is fixed here.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from .io import Q, fields, items, label, natural, q, require, words
from .spectral import dot, moments, poly_mix

FORMAT = "fork.trace/1"
PROOF = "fork.trace-proof/1"
MAX = 128
COORD = 1 << 30
OHM = 10**12


@dataclass(frozen=True)
class Bound:
    row: tuple
    upper: Q


@dataclass(frozen=True)
class Fixture:
    peak: Q
    signed: bool
    noise: Q
    delivery: Q
    length: int
    reset: int
    budget: int
    approved: bool
    grid: Q
    jump: Q


@dataclass(frozen=True)
class Problem:
    limit: Q
    guard: Q
    metric: str
    load: tuple
    slots: int
    cap: Q
    origin: str
    history: tuple
    nominal: tuple
    references: tuple
    targets: tuple
    fixture: Fixture
    period: Q
    impulses: tuple = ()

    @property
    def passing(self):
        return self.history + tuple(Bound(x, self.limit - self.guard) for x in self.targets)

    def failing(self, index):
        return (
            *self.history,
            Bound(tuple(-v for v in self.targets[index]), -self.limit - self.guard),
        )

    def uncertainty(self, length):
        return self.fixture.noise + (2 * length - 1) * self.cap * self.fixture.delivery

    def value(self, model):
        return max(dot(x, model) for x in self.targets)


def scalar(x):
    v = q(x)
    require(
        abs(v) <= 10**12 and v.denominator <= 10**12, "Use physical units with up to 12 decimals"
    )
    return v


def current(x):
    return tuple(scalar(v) for v in items(x, MAX))


def voltage(x, i):
    # Slot average response. T_0 has coefficient one and the later lags two.
    return (x[i], *tuple(2 * v for v in reversed(x[:i])))


def claim(load, spec, period):
    fields(spec, ("metric", "limit", "guard"), ("slot",))
    kind = spec["metric"]
    b, g = map(scalar, (spec["limit"], spec["guard"]))
    require(b > g > 0, "Use a positive guard below the loss ceiling")
    require(("slot" in spec) == (kind == "sample_mv"), "Only sample_mv takes a slot number")
    if kind == "sample_mv":
        j = natural(spec["slot"]) - 1
        require(j < len(load), "Requested slot exceeds the load horizon")
        result = (voltage(load, j),)
    elif kind == "peak_mv":
        result = tuple(voltage(load, j) for j in range(len(load)))
    elif kind == "work_pj":
        result = (poly_mix((v * period / 1000, voltage(load, j)) for j, v in enumerate(load)),)
    else:
        raise ValueError("Choose peak_mv, sample_mv or work_pj")
    return kind, b, g, result


def fixture(raw):
    fields(
        raw,
        (
            "peak_ma",
            "signed",
            "error_mv",
            "delivery_ma",
            "max_slots",
            "reset_slots",
            "budget_slots",
            "permitted",
            "reason",
        ),
        ("quantum_ma", "jump_ma"),
    )
    words(raw["reason"])
    require(
        type(raw["permitted"]) is bool and type(raw["signed"]) is bool,
        "State the explicit permission and polarity",
    )
    peak, e, d = map(scalar, (raw["peak_ma"], raw["error_mv"], raw["delivery_ma"]))
    grid = scalar(raw.get("quantum_ma", 0))
    jump = scalar(raw["jump_ma"]) if "jump_ma" in raw else 2 * peak
    n = natural(raw["max_slots"])
    require(
        peak > 0 and 0 <= grid <= peak and jump > 0 and e >= 0 and 0 <= d < peak and n <= MAX,
        "Check current, length, delivery and readout limits",
    )
    return Fixture(
        peak,
        raw["signed"],
        e,
        d,
        n,
        natural(raw["reset_slots"], zero=True),
        natural(raw["budget_slots"], zero=True),
        raw["permitted"],
        grid,
        jump,
    )


def maximum_current(row):
    """Use the exact pulse endpoint after parse has checked the acquired box."""
    if "acquired" in row:
        return q(row["acquired"]["interval_ma"][1])
    return max(map(abs, current(row["current_ma"]))) + q(
        row.get("impulse_error_ma", row.get("current_error_ma", 0))
    )


def restrictions(design):
    history = []
    caps = []
    impulses = []
    for a in items(design["history"], 16, allow_empty=True):
        fields(
            a,
            ("id", "reference", "current_ma", "drop_mv", "error_mv"),
            ("current_error_ma", "impulse_error_ma", "approval", "acquired"),
        )
        if design["source"] == "permissioned":
            from .ingest import attestation

            require("approval" in a, "Permission and calibration required")
            attestation(a["approval"])
        else:
            require("approval" not in a, "Mixed measurement provenance")
        words(a["reference"])
        name = label(a["id"])
        x = current(a["current_ma"])
        y = items(a["drop_mv"], MAX)
        require(len(x) == len(y) and any(u is not None for u in y), "Match the two capture columns")
        e, d = scalar(a["error_mv"]), scalar(a.get("current_error_ma", 0))
        require(e >= 0 and d >= 0, "Negative measurement allowance")
        uncertainty = scalar(a.get("impulse_error_ma", 0))
        if "impulse_error_ma" in a:
            require(
                "current_error_ma" not in a and 0 <= uncertainty < x[0] and not any(x[1:]),
                "The bounded impulse has one positive held slot followed by exact zero",
            )
        use_interval = bool(uncertainty) or "acquired" in a
        if "acquired" in a:
            from .scope import boxes

            require(
                "impulse_error_ma" in a and all(v is not None for v in y),
                "Need a complete reduced impulse",
            )
            left, right, ranges = boxes(a, x[0], uncertainty, y, e)
        elif uncertainty:
            left, right = x[0] - uncertainty, x[0] + uncertainty
            ranges = tuple(None if z is None else (scalar(z) - e, scalar(z) + e) for z in y)
        if use_interval:
            impulses.append((name, left, right, ranges))
        amount = Q(0)
        for i, v in enumerate(x):
            if y[i] is not None:
                loc = scalar(y[i])
                radius = e
                if use_interval:
                    # Single-coordinate projection only. Each executable
                    # witness must additionally admit ONE common amplitude.
                    vmin, vmax = ranges[i]
                    lower = x[0] * min(vmin / left, vmin / right)
                    upper = x[0] * max(vmax / left, vmax / right)
                    loc, radius = (lower + upper) / 2, (upper - lower) / 2
                loss = (2 * i + 1) * d
                headroom = abs(v) - 2 * amount - loss
                if headroom > 0:
                    caps.append(((abs(loc) + radius) / headroom, f"{name} slot {i + 1}"))
                history.append((name, i + 1, voltage(x, i), loc, radius, loss))
            amount += abs(v)
    require(len(history) <= 256, "Use at most 256 reported voltages per job")
    if "mass_cap_ohm" in design:
        cap = scalar(design["mass_cap_ohm"])
        require(cap >= 0, "Negative first coefficient")
        caps.append((cap, "declared bound"))
    require(caps, "Need an initial isolated measured step or a justified mass_cap_ohm")
    cap, origin = min(caps)
    require(cap <= 10**9, "Rescale a very large impedance")
    outer = []
    nominal = []
    references = []
    for name, j, row, loc, e, loss in history:
        for sign in (1, -1):
            a = tuple(sign * u for u in row)
            nominal.append(Bound(a, sign * loc + e))
            outer.append(Bound(a, sign * loc + e + cap * loss))
            references.append((name, j, "upper" if sign == 1 else "lower"))
    return cap, origin, tuple(outer), tuple(nominal), tuple(references), tuple(impulses)


def parse(spec):
    fields(
        spec,
        (
            "format",
            "id",
            "source",
            "reference",
            "condition",
            "slot_ns",
            "load_ma",
            "claim",
            "history",
            "fixture",
        ),
        ("mass_cap_ohm",),
    )
    require(
        spec["format"] == FORMAT and spec["source"] in ("permissioned", "archive", "synthetic"),
        "Unknown synchronous response contract",
    )
    label(spec["id"])
    words(spec["reference"])
    words(spec["condition"])
    dt = scalar(spec["slot_ns"])
    require(dt > 0, "Positive slot duration required")
    load = current(spec["load_ma"])
    require(any(load), "The proposed load is zero")
    f = fixture(spec["fixture"])
    metric, b, g, targets = claim(load, spec["claim"], dt)
    cap, origin, h, n, refs, impulses = restrictions(spec)
    keys = [a["id"] for a in spec["history"]]
    require(len(keys) == len(set(keys)), "Duplicate capture key")
    length = max(len(load), f.length, *(len(v.row) for v in h))
    return Problem(b, g, metric, load, length, cap, origin, h, n, refs, targets, f, dt, impulses)


def permitted(p, drive):
    f = p.fixture
    require(f.approved and 1 <= len(drive) <= f.length and any(drive), "Test is not authorized")
    require(
        all(-f.peak * (1 if f.signed else 0) <= v <= f.peak for v in drive),
        "Test violates current limits",
    )
    require(
        not f.grid or all((v / f.grid).denominator == 1 for v in drive),
        "Drive is off the instrument grid",
    )
    require(
        all(abs(a - b) <= f.jump for a, b in pairwise((Q(0), *drive, Q(0)))),
        "Command step exceeds jump limit",
    )


def unpack(p, data):
    """An integral encoding gives identical finite witnesses on every host."""
    if type(data) is dict:
        from .spectral import ceiling

        if "lag_ohm" in data:
            from .toeplitz import complete

            fields(data, ("lag_ohm",))
            port = complete(data["lag_ohm"], p.slots)
        else:
            fields(data, ("fir_ohm",))
            h = tuple(q(i) for i in items(data["fir_ohm"], p.slots))
            require(
                ceiling(tuple(-v for v in h)) <= 0,
                "Impulse witness has no nonnegative density proof",
            )
            port = (h[0], *(x / 2 for x in h[1:]), *([Q(0)] * (p.slots - len(h))))
        require(
            port[0] <= p.cap and all(dot(x.row, port) <= x.upper for x in p.nominal),
            "Impulse witness contradicts the historical readings",
        )
        impulse_drives(p, port)
        return port
    rows = items(data, 2 * MAX + 2, allow_empty=True)
    atoms = []
    last = -COORD - 1
    for pair in rows:
        c, m = items(pair, 2)
        require(
            type(c) is int and type(m) is int and last < c <= COORD and 0 < m <= 10**9 * OHM,
            "Expected ordered integral mode coordinates and positive mass",
        )
        atoms.append((Q(c, COORD), Q(m, OHM)))
        last = c
    port = moments(atoms, p.slots)
    require(
        port[0] <= p.cap and all(dot(x.row, port) <= x.upper for x in p.nominal),
        "Proposed resonators violate the evidence at nominal delivered currents",
    )
    impulse_drives(p, port)
    return port


def impulse_drives(p, port):
    """Verify a single delivered amplitude over the whole impulse history."""
    out = {}
    for name, lo, hi, drops in p.impulses:
        for j, y in enumerate(drops):
            if y is None:
                continue
            h = port[j] * (2 if j else 1)
            if not h:
                require(y[0] <= 0 <= y[1], "A zero coefficient cannot explain this reading")
                continue
            a, b = y[0] / h, y[1] / h
            lo, hi = max(lo, min(a, b)), min(hi, max(a, b))
        require(lo <= hi, "No single pulse amplitude is compatible with all reported voltages")
        out[name] = lo
    return out


def components(port):
    return (port[0], *(2 * x for x in port[1:]))


def response(drive, port):
    return tuple(dot(voltage(drive, i), port) for i in range(len(drive)))
