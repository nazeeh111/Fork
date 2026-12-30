"""A one-frequency design oracle for a parallel decoupling bank.

The two models share the same measurements, known series path, load tone and
candidate part tolerances. One drops ALL structural restrictions on the source.
Neither result is a multitone loss, regulator stability or transient certificate.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path

from .check import display
from .io import Q, encode, fields, items, label, natural, plain, q, require, sha, words, write
from .model import program
from .openport import circuit, constraints, evaluate, synthesize
from .proof import replay
from .stress import data, join

FORMAT = "fork.shunt-verification/1"


@dataclass(frozen=True)
class Task:
    m: object
    hz: tuple
    index: int
    series: Q
    current: Q
    limit: Q
    choices: tuple

    def problem(self, normal):
        x, y = normal
        w = [Q(0)] * len(self.m.channels)
        w[self.index : self.index + 2] = x, y
        return program(replace(self.m, claim=tuple(w), offset=self.series * x), "max")

    def z(self, world):
        v = self.m.validate(world)
        return self.series + v[self.index], v[self.index + 1]


def parse(receipt, catalog):
    m, hz = data(receipt)
    fields(catalog, ("format", "tone", "limit_mVrms", "cost_unit", "options"))
    require(
        catalog["format"] == "fork.shunts/1" and receipt["inputs"]["claim"]["kind"] == "loss",
        "Expected a loss case and a shunt catalog",
    )
    plant = receipt["inputs"]["design"]["plant"]
    tone = label(catalog["tone"])
    index = m.channels.index(tone + ".re")
    require(
        all(i not in (index, index + 1) for i, _, _ in m.evidence),
        "This sharp passive comparison requires an unobserved tone",
    )
    b = constraints(m)
    require(
        all(lo is None or u is None or lo <= u for lo, u in b)
        and all(u is None or u > 0 for _, u in b[::2]),
        "Need a nonempty strictly passive data box",
    )
    current = q(plant["load_rms_A"][tone])
    limit = q(catalog["limit_mVrms"])
    require(current > 0 and limit > 0, "Need positive current and ripple limit")
    words(catalog["cost_unit"])
    choices = []
    for part in items(catalog["options"], 48):
        fields(part, ("id", "cost", "form"), ("esr_mohm", "xc_mohm"))
        name = label(part["id"])
        cost = natural(part["cost"], zero=True)
        if part["form"] == "open":
            require(len(part) == 3, "No components in an open branch")
            box = None
        else:
            require(part["form"] == "series-RC", "Use open or series-RC shunts")
            r1, r2 = map(q, items(part["esr_mohm"], 2))
            x1, x2 = map(q, items(part["xc_mohm"], 2))
            require(
                0 < r1 <= r2 and 0 < x1 <= x2,
                "Positive ESR and capacitive reactance intervals required",
            )
            box = (r1, r2, -x2, -x1)
        choices.append((cost, name, box))
    require(len({name for _, name, _ in choices}) == len(choices), "Duplicate part")
    return Task(
        m, hz, index, q(plant.get("series_mohm", 0)), current, limit, tuple(sorted(choices))
    )


def norm2(z):
    x, y = z
    return x * x + y * y


def corners(box):
    if box is None:
        return (None,)
    a, b, c, d = box
    return tuple(sorted(set(product((a, b), (c, d)))))


def loss2(z, w):
    """Squared terminal impedance after a parallel interconnection."""
    if w is None:
        return norm2(z)
    return norm2(z) * norm2(w) / norm2((w[0] + z[0], w[1] + z[1]))


def condition(w, k, r0):
    """Nonpositive exactly when the passive half plane meets the requested cap everywhere."""
    return (k + r0) * norm2(w) - k * k * (r0 + w[0])


def escape(w, k, r0):
    """Find a finite, strictly dissipative port breaking a rejected passive condition."""
    if w is None:
        return r0 + k + 1, Q(0)
    require(condition(w, k, r0) > 0, "No passive counterexample")
    a = norm2(w) - k * k
    if a < 0:
        y = k * k * w[1] / a
        x = r0 + k
        for _ in range(4096):
            if loss2((x, y), w) > k * k:
                return x, y
            x = (x + r0) / 2
    else:
        x, y = r0 + k, -w[1]
        for _ in range(4096):
            if loss2((x, y), w) > k * k:
                return x, y
            y *= 2
    raise ArithmeticError("Explicit passive example search exhausted")


def voltage(value2, up=True, digits=5):
    """Round the square root outward to millivolts."""
    s = 10**digits
    a = math.isqrt(int(value2 * s * s))
    if up and a * a < value2 * s * s:
        a += 1
    return display(Q(a, s), digits=digits)


def rootsup(w, r0, current):
    if w is None:
        return "infinite"
    # Smallest k with (k+r0)|w|² <= k²(r+r0).
    value = norm2(w)
    d = value**2 + 4 * (w[0] + r0) * value * r0
    sqrt_d = q(voltage(d, True, 8))
    return display(current * (value + sqrt_d) / (2 * (w[0] + r0)), up=True, digits=5)


def clip(poly, u, h):
    def level(z):
        return u[0] * z[0] + u[1] * z[1] - h

    result = []
    for a, b in zip(poly, poly[1:] + poly[:1], strict=True):
        ca, cb = level(a), level(b)
        if ca <= 0:
            result.append(a)
        if ca * cb < 0:
            t = ca / (ca - cb)
            result.append(tuple(x + t * (y - x) for x, y in zip(a, b, strict=True)))
    return list(dict.fromkeys(result))


def polygon(normals, r0):
    d = dict(normals)
    if not {(1, 0), (0, 1), (0, -1)} <= d.keys():
        return []
    a, b = r0, d[(1, 0)]
    c, e = -d[(0, -1)], d[(0, 1)]
    require(a <= b and c <= e, "Contradictory support box")
    v = [(a, c), (b, c), (b, e), (a, e)]
    for u, h in normals:
        v = clip(v, u, h)
    require(v, "Empty support polygon")
    return v


def quadratic_bounds(vertices, w, k):
    """Extrema of |z|²|w|² - k²|z+w|² on the outer polygon."""
    if w is None:
        a, b, c, d = Q(1), Q(0), Q(0), -k * k
    else:
        a, b, c, d = norm2(w) - k * k, -2 * k * k * w[0], -2 * k * k * w[1], -k * k * norm2(w)

    def value(z):
        return a * norm2(z) + b * z[0] + c * z[1] + d

    candidates = list(map(value, vertices))
    # A concave maximum can only be on an edge, since its unconstrained
    # center has x<0. A convex minimum may be in the interior. Including its
    # value even when exterior gives a sound lower bound.
    if a > 0:
        candidates.append(d - (b * b + c * c) / (4 * a))
    if a:
        for u, v in zip(vertices, vertices[1:] + vertices[:1], strict=True):
            x, y = v[0] - u[0], v[1] - u[1]
            den = 2 * a * (x * x + y * y)
            if not den:
                continue
            t = -(x * (2 * a * u[0] + b) + y * (2 * a * u[1] + c)) / den
            if 0 < t < 1:
                candidates.append(value((u[0] + t * x, u[1] + t * y)))
    return min(candidates), max(candidates)


def enclosure(vertices, box, k):
    """Bilinear interpolation of corner values plus an exact curvature bound."""
    bounds = [quadratic_bounds(vertices, w, k) for w in corners(box)]
    scatter = Q(0) if box is None else ((box[1] - box[0]) ** 2 + (box[3] - box[2]) ** 2) / 4
    maxnorm = max(map(norm2, vertices))
    return min(x for x, y in bounds) - max(Q(0), maxnorm - k * k) * scatter, max(
        y for x, y in bounds
    ) + k * k * scatter


def polygon_upper(vertices, box, current, fallback):
    # In mV, rounded upwards. Search only for provable ceilings. A coarse
    # enclosure may be weaker than the passivity-only bound.
    if not vertices:
        return fallback
    a, b = 0, 1
    while b < 10**8 and enclosure(vertices, box, Q(b) / current)[1] > 0:
        b *= 2
    if b >= 10**8:
        return fallback
    while a + 1 < b:
        m = (a + b) // 2
        if enclosure(vertices, box, Q(m) / current)[1] <= 0:
            b = m
        else:
            a = m
    return str(b) if fallback == "infinite" else str(min(Q(b), q(fallback)))


def select(results, key):
    hits = [r for r in results if r[key]["status"] == "verified"]
    if not hits:
        return None
    first = hits[0]
    proved = all(
        r[key].get("witness") or r[key]["status"] == "falsified"
        for r in results
        if r["cost"] < first["cost"]
    )
    return dict(id=first["id"], cost=first["cost"], minimum_proved=proved)


def facts(t, proof):
    rays = []
    samples = []
    for idx, entry in enumerate(items(proof, 64, allow_empty=True)):
        fields(entry, ("normal", "certificate"))
        normal = tuple(map(q, items(entry["normal"], 2)))
        require(len(normal) == 2 and any(normal), "Need nonzero support direction")
        v, h, empty = replay(t.problem(normal), entry["certificate"])
        require(not empty, "The submitted model is inconsistent")
        if h is not None:
            rays.append((normal, h))
        if v is not None:
            world = entry["certificate"]["witness"][0]
            samples.append((idx, t.z(world)))
    vertices = polygon(rays, t.series) if samples else []
    rows = []
    k = t.limit / t.current
    for cost, name, box in t.choices:
        ws = corners(box)
        open_bound = max(
            (rootsup(w, t.series, t.current) for w in ws),
            key=lambda s: math.inf if s == "infinite" else q(s),
        )
        bad = None if box is None else max(ws, key=lambda w: condition(w, k, t.series))
        unsafe = bad is None or condition(bad, k, t.series) > 0
        example = None
        if unsafe:
            z = escape(bad, k, t.series)
            require(
                z[0] > t.series and loss2(z, bad) > k * k,
                "Invalid unrestricted passive counterexample",
            )
            example = dict(
                z_total_mohm=z,
                shunt_mohm=bad,
                mVrms_lower=voltage(t.current**2 * loss2(z, bad), False),
            )
        unrestricted = dict(
            status="counterexample" if unsafe else "verified",
            supremum_mVrms_upper=open_bound,
            witness=example,
        )
        shown = None
        exmax = None
        if samples:
            v, idx, w, z = max(
                ((loss2(z, w), idx, w, z) for idx, z in samples for w in ws),
                key=lambda item: item[0],
            )
            exmax = voltage(t.current**2 * v, False)
            if v > k * k:
                shown = dict(ray=idx, shunt_mohm=w, mVrms_lower=exmax)
        verdict = "counterexample" if shown else "unresolved"
        if vertices:
            lower, upper = enclosure(vertices, box, k)
            if upper <= 0 or not unsafe:
                require(not shown, "Conflicting filter bounds")
                verdict = "verified"
            elif lower > 0:
                verdict = "falsified"
        elif samples and not unsafe:
            require(not shown, "Conflicting passive result")
            verdict = "verified"
        rows.append(
            dict(
                id=name,
                cost=cost,
                bounded=dict(
                    status=verdict,
                    largest_witness_mVrms_lower=exmax,
                    ceiling_mVrms=polygon_upper(vertices, box, t.current, open_bound)
                    if samples
                    else None,
                    witness=shown,
                ),
                passive=unrestricted,
            )
        )
    return plain(
        dict(
            tone_hz=t.hz[t.index // 2],
            limit_mVrms=t.limit,
            load_Arms=t.current,
            series_mohm=t.series,
            vertices=len(vertices),
            cases=rows,
            bounded_selection=select(rows, "bounded"),
            passive_selection=select(rows, "passive"),
            scope="Only the specified RMS tone and shunt tolerance boxes. One common stationary small-signal source and known series resistance. Source currents change. Check dissipation, other tones, startup, transients and stability separately.",
        )
    )


def qualify(receipt, catalog, *, grid=24, steps=10):
    from .search import Oracle

    t = parse(receipt, catalog)
    require(max(natural(grid), natural(steps)) <= 256, "Work limits too high")
    oracle = Oracle(t.m, steps=steps, grid=grid)
    # Warm starts are never accepted as support certificates.
    f = t.hz[t.index // 2]
    for g in t.m.groups:
        if g.lo < f < g.hi:
            oracle.sites[g].add(f)
    proof = []
    if receipt["result"]["status"] != "inconsistent":
        for u in [
            (1, 0),
            (0, 1),
            (0, -1),
            (-1, 0),
            (1, 1),
            (1, -1),
            (-1, 1),
            (-1, -1),
            (1, 2),
            (1, -2),
            (-1, 2),
            (-1, -2),
        ]:
            d = oracle.solve(t.problem(u))
            proof.append(dict(normal=list(u), certificate=d))
    doc = dict(
        format=FORMAT,
        parent=receipt["certificate_sha256"],
        catalog=catalog,
        proof=proof,
        result=facts(t, proof),
    )
    doc["sha256"] = sha(doc)
    check_qualification(receipt, catalog, doc)
    return doc


def check_qualification(receipt, catalog, doc):
    fields(doc, ("format", "parent", "catalog", "proof", "result", "sha256"))
    require(
        doc["format"] == FORMAT
        and doc["parent"] == receipt["certificate_sha256"]
        and sha({k: v for k, v in doc.items() if k != "sha256"}) == doc["sha256"],
        "Filter identity mismatch",
    )
    require(encode(doc["catalog"]) == encode(catalog), "Different catalog")
    result = facts(parse(receipt, catalog), doc["proof"])
    require(encode(result) == encode(doc["result"]), "Shunt selection changed")
    return result


def realized_source(t, doc, row, regime):
    from .spice import network

    example = row[regime]["witness"]
    if regime == "bounded":
        atom = doc["proof"][example["ray"]]["certificate"]["witness"][0]
        return network(t.m, atom), t.z(atom), None
    z = tuple(map(q, example["z_total_mohm"]))
    b = constraints(t.m)
    f = []
    v = []
    for i, hz in enumerate(t.hz):
        j = 2 * i
        if j == t.index:
            f.append(hz)
            v.extend((z[0] - t.series, z[1]))
        elif b[j][1] is not None or b[j + 1][1] is not None:
            f.append(hz)
            v.extend(
                (
                    Q(1) if b[j][1] is None else sum(b[j]) / 2,
                    Q(0) if b[j + 1][1] is None else sum(b[j + 1]) / 2,
                )
            )
    tanks = synthesize(f, v)
    require(evaluate(tanks, f) == tuple(v), "Unrestricted witness does not interpolate the data")
    from .openport import display_quality, encode_tanks

    return (
        circuit(tanks),
        z,
        dict(
            frequencies_hz=f,
            port_mohm=v,
            tanks_hex=encode_tanks(tanks),
            max_q=display_quality(tanks),
        ),
    )


def export(receipt, catalog, doc, directory, simulate=False):
    """Build actual circuit pairs at one tone. Replay all pilot samples independently."""
    from .spice import deck, measure, number

    result = check_qualification(receipt, catalog, doc)
    t = parse(receipt, catalog)
    freq = t.hz[t.index // 2]
    out = {}
    for row in result["cases"]:
        for regime in ("bounded", "passive"):
            w = row[regime]["witness"]
            if not w:
                continue
            base, z, extra = realized_source(t, doc, row, regime)
            branch = w["shunt_mohm"]
            component = tuple(map(q, branch)) if branch else None
            name = row["id"] + "-" + regime
            root = Path(directory)
            if extra:
                write(root / (name + "-tanks.json"), extra)
            combined = base
            if t.series:
                lead = ["R1 port 0 " + number(float(t.series) / 1000)]
                combined = lead if base == ["Vshort port 0 0"] else join(lead, base)
            if component:
                r, x = component
                combined += [
                    "R9001 port p9001 " + number(float(r) / 1000),
                    "C9001 p9001 0 " + number(1000 / (-math.tau * float(freq * x))),
                ]
            write(root / (name + ".cir"), deck(combined, [freq]).encode())
            if simulate:
                hz = sorted({t.hz[i // 2] for i, _, _ in t.m.evidence} | {freq})
                seen = measure(base, hz)
                gap = max(
                    [0.0]
                    + [
                        abs(seen[2 * hz.index(t.hz[i // 2]) + i % 2] - float(y)) - float(e)
                        for i, y, e in t.m.evidence
                    ]
                )
                require(gap < 1e-4, "Simulator missed the pilot tolerance")
                replay_y = measure(combined, [freq])
                voltage_mv = math.hypot(*replay_y) * float(t.current)
                analytic = math.sqrt(float(loss2(z, component))) * float(t.current)
                require(
                    abs(voltage_mv - analytic) < 1e-4 and voltage_mv > float(t.limit),
                    "Floating-point circuit replay cannot confirm a violation",
                )
                out[name] = dict(
                    mVrms=voltage_mv,
                    absolute_error_mV=abs(voltage_mv - analytic),
                    pilot_excess_mohm=gap,
                )
    if simulate:
        write(Path(directory) / "crosscheck.json", out)
    return out
