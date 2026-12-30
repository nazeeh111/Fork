"""The exact price of a hidden passive series port on a common resistive path.

The result covers an entire continuum of model-error budgets, including the
switching points. All adaptive lower bounds use the same report transcript.
See research/frontier.md. No numerical optimization is used here.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import groupby
from pathlib import Path

from .io import Q, encode, plain, q, require, sha, write
from .model import Model
from .stress import data, join


@dataclass(frozen=True)
class PathModel:
    m: Model
    frequencies: tuple
    a: Q
    b: Q
    center: Q
    load: tuple
    pilot: tuple
    trace: Q
    script: tuple


def parse(parent):
    m, hz = data(parent)
    require(parent["inputs"]["claim"]["kind"] == "loss", "Expected RMS dissipation")
    modes = [g.mode for g in m.groups]
    require(
        modes.count("R") == 1 and modes.count("L") <= 1 and set(modes) <= {"R", "L"},
        "Only a common R, optional L, and a bounded unknown series port",
    )
    rmax = next(g.cap for g in m.groups if g.mode == "R")
    lmax = next((g.cap for g in m.groups if g.mode == "L"), Q(0))
    intervals = [[None, None] for _ in hz]
    active = tuple((i // 2, w) for i, w in enumerate(m.claim) if w)
    min_l = Q(0)
    for i, v, e in m.evidence:
        j = i // 2
        if i % 2:
            min_l = max(min_l, (v - e) * 1000 / hz[j])
            lmax = min(lmax, (v + e) * 1000 / hz[j])
        else:
            require(
                not m.claim[i],
                "In this theorem the real workload coordinates are held out from the pilot",
            )
            l0, h0 = intervals[j]
            intervals[j] = [
                v - e if l0 is None else max(l0, v - e),
                v + e if h0 is None else min(h0, v + e),
            ]
    a = max([Q(0)] + [x for x, y in intervals if x is not None])
    b = min([rmax] + [y for x, y in intervals if y is not None])
    require(
        0 < a <= b and min_l <= lmax,
        "The nominal pilot must allow a common contact in a positive interval and a common lead",
    )
    c = (a + b) / 2
    require(
        abs(m.limit - (m.offset + c * sum(m.claim))) * 2 <= m.resolution,
        "Threshold must lie within half the requested resolution of the nominal center",
    )
    script = []
    for f, (lo, hi) in zip(hz, intervals, strict=True):
        script.extend((c if lo is None else min(hi, max(lo, c)), f * min_l / 1000))
    return PathModel(m, hz, a, b, c, active, tuple(intervals), min_l, tuple(script))


def start(t):
    return (t.b - t.a, (None,) * len(t.load))


def transition(t, state, action):
    c, w = state
    caps = list(w)
    target = {2 * j: k for k, (j, _) in enumerate(t.load)}
    for i, e in action.errors:
        if i % 2:
            continue
        c = min(c, 2 * e)
        if i in target:
            k = target[i]
            caps[k] = 2 * e if caps[k] is None else min(2 * e, caps[k])
    return c, tuple(caps)


def reduced(t):
    states = {start(t): (0, ())}
    for a in t.m.allowed:
        for old, (cost, ids) in list(states.items()):
            z = transition(t, old, a)
            v = cost + a.cost, (*ids, a.key)
            if z not in states or v < states[z]:
                states[z] = v
        require(len(states) <= 65536, "Precision state limit")
    return states


def value(t, state, rho):
    c, w = state
    return sum(
        weight * (c + 2 * rho if cap is None else min(cap, c + 2 * rho))
        for cap, (_, weight) in zip(w, t.load, strict=True)
    )


def coverage(t, state):
    """Largest radius this state covers. None means it fails even at zero."""
    c, w = state
    bound = t.m.resolution
    if value(t, state, Q(0)) > bound:
        return None
    # Find the water level h at which sum weight min(cap,h) reaches the limit.
    mass = sum(v for _, v in t.load)
    remaining = bound
    finite = sorted(
        (cap, weight) for cap, (_, weight) in zip(w, t.load, strict=True) if cap is not None
    )
    for cap, weight in finite:
        if remaining < cap * mass:
            break
        mass -= weight
        remaining -= weight * cap
    if mass == 0:
        return "infinite"
    return (remaining / mass - c) / 2


def path(t, batch):
    state = start(t)
    for key in batch:
        state = transition(t, state, t.m.action(key))
    return state


def compare(t, v):
    if v == "infinite":
        return (1, Q(0))
    return (0, v)


def schedule(t, states):
    choices = sorted([(cost, keys, s) for s, (cost, keys) in states.items()])
    lower = None
    steps = []
    for cost, group in groupby(choices, key=lambda row: row[0]):
        best = None
        actions = ()
        for _, keys, state in group:
            cap = coverage(t, state)
            if cap is not None and (best is None or compare(t, cap) > compare(t, best)):
                best, actions = cap, keys
        if best is None or (lower is not None and compare(t, best) <= compare(t, lower)):
            continue
        through = "infinite" if best == "infinite" else min(best, t.a)
        steps.append(
            dict(
                after=lower,
                through=through,
                minimum=cost,
                batch=list(actions),
                affordable=cost <= t.m.budget,
                status="priced",
            )
        )
        if best == "infinite":
            return steps
        lower = through
        if through == t.a:
            steps.append(
                dict(
                    after=through,
                    through="infinite",
                    minimum=None,
                    lower=cost,
                    status="outside_anchor_range",
                )
            )
            return steps
    steps.append(dict(after=lower, through="infinite", minimum="infinite", status="impossible"))
    return steps


def example(t, rho, batch):
    """Exhibit one opposing pair on the common transcript for a specific cheaper plan."""
    state = path(t, batch)
    c, caps = state
    rho = min(rho, t.a)
    d = rho + c
    rlo = t.center - rho - c / 2
    rhi = t.center + c / 2
    wc = {
        i: c + 2 * rho if e is None else min(e, c + 2 * rho)
        for (i, _), e in zip(t.load, caps, strict=True)
    }
    worlds = []
    for r, sign in [(rlo, -1), (rhi, 1)]:
        correction = []
        outputs = []
        for j, hz in enumerate(t.frequencies):
            goal = t.center + sign * wc[j] / 2 if j in wc else t.script[2 * j]
            y = max(r, min(r + rho, goal))
            correction.append(y - r)
            outputs.extend((y, hz * t.trace / 1000))
        require(
            0 <= r <= next(g.cap for g in t.m.groups if g.mode == "R")
            and all(0 <= v <= rho for v in correction),
            "Element outside stated range",
        )
        require(
            all(abs(outputs[i] - v) <= e for i, v, e in t.m.evidence),
            "Common branch missed the pilot",
        )
        require(
            all(
                abs(outputs[i] - t.script[i]) <= e
                for key in batch
                for i, e in t.m.action(key).errors
            ),
            "Missing shared report",
        )
        worlds.append(
            dict(resistance_mohm=r, series_real_mohm=correction, task_mW=t.m.value(outputs))
        )
    left, right = worlds
    gap = right["task_mW"] - left["task_mW"]
    require(
        rhi - rlo == d
        and gap == value(t, state, rho)
        and gap > t.m.resolution
        and left["task_mW"] < t.m.limit < right["task_mW"],
        "No material crossing",
    )
    return dict(
        defeated=list(batch),
        cost=sum(t.m.action(k).cost for k in batch),
        radius_used=rho,
        width_mW=gap,
        low=left,
        high=right,
    )


def frontier(receipt, *, radius=None):
    t = parse(receipt)
    states = reduced(t)
    steps = schedule(t, states)
    detail = None
    if radius is not None:
        rho = q(radius)
        require(rho >= 0, "Use a nonnegative missing-impedance allowance")
        active = next(z for z in steps if z["through"] == "infinite" or rho <= z["through"])
        minimum = active["minimum"]
        detail = dict(radius_mohm=rho, selection=active, cheaper_counterexample=None)
        if active["status"] == "priced":
            state = path(t, active["batch"])
            detail["width_upper_mW"] = value(t, state, rho)
            require(detail["width_upper_mW"] <= t.m.resolution, "Invalid chosen portfolio")
        if minimum is not None and minimum != 0:
            candidates = [
                (value(t, s, min(rho, t.a)), cost, keys)
                for s, (cost, keys) in states.items()
                if minimum == "infinite" or cost < minimum
            ]
            _, _, keys = min(candidates)
            detail["cheaper_counterexample"] = example(t, rho, keys)
    raw = plain(
        dict(
            format="fork.price-frontier/1",
            parent=receipt["certificate_sha256"],
            stages=steps,
            query=detail,
            cost_unit=t.m.price_unit,
            task_resolution_mW=t.m.resolution,
            unmodeled_port="Any stationary passive series one-port. Each component at each named tone is bounded in absolute value by the radius in mOhm. Ideal LC allowed.",
            objective="Minimum worst-case cost for every remaining threshold crossing to be within resolution. Includes deterministic adaptive policies.",
            nominal_interval_mohm=[t.a, t.b],
            anchor_mohm=t.center,
            trace_mohm_at_1khz=t.trace,
            states=len(states),
            frequencies_hz=t.frequencies,
            adversarial_script={t.m.channels[i]: v for i, v in enumerate(t.script)},
            endpoint_rule="The first row includes zero. Each other row excludes its left endpoint. A finite right endpoint belongs to its row.",
        )
    )
    raw["sha256"] = sha(raw)
    return raw


def check_frontier(receipt, artifact, *, radius=None):
    saved = artifact["query"]
    value = None if saved is None else saved["radius_mohm"]
    expected = frontier(receipt, radius=value if radius is None else radius)
    require(encode(expected) == encode(artifact), "Different portfolio, radius or counterexample")
    return expected


def export(receipt, artifact, folder, *, simulate=False):
    from .foster import build as synth
    from .foster import components
    from .spice import deck, measure, network

    t = parse(receipt)
    check_frontier(receipt, artifact)
    ex = artifact["query"] and artifact["query"]["cheaper_counterexample"]
    require(ex, "Specify a radius with a cheaper opposing batch")
    hz = t.frequencies
    order = sorted(range(len(hz)), key=lambda j: hz[j])
    root = Path(folder)
    checks = {}
    for label in ("low", "high"):
        case = ex[label]
        correction = list(map(q, case["series_real_mohm"]))
        params = {"R": q(case["resistance_mohm"]), "L": t.trace}
        atoms = [[g.name, 1, str(params[g.mode])] for g in t.m.groups if params[g.mode] > 0]
        pieces = network(t.m, atoms)
        if any(correction):
            extra = synth([hz[i] for i in order], [u for i in order for u in (correction[i], 0)])
            write(root / (label + "-series.json"), extra)
            pieces = join(pieces, components(extra))
        write(root / (label + ".cir"), deck(pieces, hz).encode())
        if simulate:
            v = tuple(map(q, measure(pieces, hz)))
            x = t.m.predictions(atoms)
            err = max(
                abs(v[k] - x[k] - (0 if k % 2 else correction[k // 2])) for k in range(len(x))
            )
            require(err < q(".0001"), "Rounded element values do not reproduce the pair")
            checks[label] = dict(max_error_mohm=float(err), mW=float(t.m.value(v)))
    if simulate:
        write(root / "replay.json", checks)
    return checks
