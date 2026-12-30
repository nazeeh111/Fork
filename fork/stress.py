"""Minimum size of an omitted series mechanism that can overturn a claim.

Keep every reported value and radius. A new passive one-port in series is
allowed, with arbitrary topology and order. The norm is the largest absolute
real or imaginary component *at the listed tones*, in milliohms.
"""

from __future__ import annotations

from pathlib import Path

from .check import check, display
from .io import Q, encode, fields, items, natural, plain, q, require, sha, write
from .margin import system
from .model import build, dot
from .openport import circuit, decode_tanks, display_quality, encode_tanks, evaluate, synthesize
from .proof import bound

FORMAT = "fork.series-stress/1"


def data(receipt):
    check(receipt)
    spec = receipt["inputs"]
    port = spec["design"]["plant"]
    require(port["kind"] == "impedance", "Requires a physical one-port")
    return build(**spec), tuple(q(x) for _, x in sorted(port["tones_hz"].items()))


def coefficients(program, dual):
    """Compute the support of a passive rectangular perturbation at unit budget."""
    beta = bound(program, dual)
    prices = tuple(q(v) for v in dual["prices"])
    residual = (
        tuple(-dot(prices, col) for col in zip(*program.rows, strict=True))
        if prices
        else (Q(0),) * program.n
    )
    alpha = sum(max(z, 0) if j % 2 == 0 else abs(z) for j, z in enumerate(residual))
    return beta, alpha, residual


def witness(m, p, kind, attack):
    fields(attack, ("base", "addition_mohm"))
    base = m.predictions(attack["base"])
    h = tuple(map(q, items(attack["addition_mohm"], len(m.channels))))
    require(
        len(h) == len(m.channels) and (not any(h) or min(h[::2]) > 0),
        "Need an interior passive interpolant or zero",
    )
    total = tuple(x + y for x, y in zip(base, h, strict=True))
    require(
        all(dot(row, total) <= limit for row, limit in zip(p.rows, p.rhs, strict=True)),
        "Proposed augmented port violates measurements or task",
    )
    val = m.value(total)
    if kind == "breach":
        require(val > m.limit, "Equality is not a breach")
    return max(map(abs, h)), val, total


def verdict(m, kind, doc):
    fields(doc, (), ("dual", "attack"))
    p = system(m, kind)
    lower = Q(0)
    upper = None
    value = None
    excluded = False
    scale = None
    sensitive = {}
    if "dual" in doc:
        beta, alpha, v = coefficients(p, doc["dual"])
        if beta < 0:
            if alpha == 0:
                excluded = True
            else:
                lower = -beta / alpha
        scale = str(alpha)
        sensitive = {k: display(z) for k, z in zip(m.channels, v, strict=True) if z}
    if "attack" in doc:
        upper, value, _ = witness(m, p, kind, doc["attack"])
        require(not excluded and lower <= upper, "Incompatible attack and bound")
    return dict(
        target=kind,
        status="excluded_for_all_sizes"
        if excluded
        else "nominally_possible"
        if upper == 0
        else "bracketed"
        if upper is not None and lower > 0
        else "example_only"
        if upper is not None
        else "lower_only"
        if lower > 0
        else "unresolved",
        infimum_mohm=["infinite" if excluded else display(lower), display(upper, up=True)],
        attack_claim=[display(value), display(value, up=True)] if value is not None else None,
        unit=m.unit,
        lower_exact="infinite" if excluded else str(lower),
        sensitivity=sensitive,
        support_exact=scale,
        scope="Any passive series correction with finite impedance at these tones. Radius is the maximum absolute real or imaginary entry over listed tones only. A lower bound excludes smaller corrections. It does not bound peaks between tones, drift, or a changed interconnection.",
    )


def check_stress(receipt, artifact):
    m, hz = data(receipt)
    fields(artifact, ("format", "parent", "kind", "proof", "result", "realization", "sha256"))
    require(
        artifact["format"] == FORMAT
        and artifact["parent"] == receipt["certificate_sha256"]
        and artifact["sha256"] == sha({k: v for k, v in artifact.items() if k != "sha256"}),
        "Series test identity mismatch",
    )
    verified = verdict(m, artifact["kind"], artifact["proof"])
    require(encode(verified) == encode(artifact["result"]), "Series test conclusion changed")
    if artifact["realization"] is not None:
        realization = artifact["realization"]
        fields(realization, ("tanks_hex", "max_q"))
        tanks = decode_tanks(realization["tanks_hex"])
        require(
            evaluate(tanks, hz) == tuple(map(q, artifact["proof"]["attack"]["addition_mohm"]))
            and realization["max_q"] == display_quality(tanks),
            "Added circuit failed exact replay",
        )
    return verified


def compact(m, hz, p, kind, orc, reference, receipt):
    """Look for a short realization near the best radius, without assuming it suffices."""
    import numpy as np

    from .openport import Tank
    from .search import arrays, atoms, relax, solve_lp

    freq = [f for f, w in zip(hz, m.claim[::2], strict=True) if w]
    if not freq or len(freq) > 4:
        return None
    for key in ("min", "max"):
        for row in receipt["proof"][key].get("witness", [[]])[0]:
            for g in m.groups:
                if g.name == row[0]:
                    orc.sites[g].add(q(row[1]))
    cols, a, b, c = arrays(p, orc.sites)
    rhs = b.copy()
    rhs[: len(p.rows)] -= 2e-7
    rhs[len(p.rows) :] *= 1 - 2e-8
    for quality in (1, 2, 4, 8, 12, 16, 22, 32, 48, 64, 96):
        tanks = tuple(Tank(f, Q(1), Q(quality), Q(quality), Q(1)) for f in freq)
        v = evaluate(tanks, hz)
        col = np.r_[[float(dot(row, v)) for row in p.rows], np.zeros(len(p.groups))]
        r = solve_lp(np.r_[c * 0, 1.0], np.column_stack((a, col)), rhs, orc.stats)
        if not r.success:
            continue
        weight = relax(r.x[-1], 10**13)
        if weight <= 0:
            continue
        candidate = plain(
            dict(base=atoms(p, cols, r.x[:-1])[0], addition_mohm=[u * weight for u in v])
        )
        try:
            value = witness(m, p, kind, candidate)[0]
        except ValueError:
            continue
        if value <= reference * Q(101, 100):
            return candidate, tuple(t._replace(weight=weight) for t in tanks)
    return None


def stress(receipt, *, kind="breach", materialize=False, sparse=False, steps=12, grid=24):
    """Price an extra passive mechanism. HiGHS proposes, the exact kernel decides."""
    import numpy as np

    from .search import Oracle, arrays, atoms, pricing, relax, solve_lp

    require(
        type(materialize) is bool and max(natural(steps), natural(grid)) <= 256,
        "Invalid search controls",
    )
    m, hz = data(receipt)
    p = system(m, kind)
    orc = Oracle(m, steps=steps, grid=grid)
    proof = {}
    best = None
    lower = Q(0)
    for name in ("min", "max"):
        if "witness" not in receipt["proof"][name]:
            continue
        init = {"base": receipt["proof"][name]["witness"][0], "addition_mohm": [0] * p.n}
        try:
            witness(m, p, kind, init)
        except ValueError:
            continue
        proof["attack"] = init
        best = Q(0)
        break
    # One nonnegative real variable and two parts of the signed imaginary
    # variable for each frequency. Bound all three by the common radius.
    expansion = np.column_stack((np.eye(p.n), -np.eye(p.n)[:, 1::2]))
    d = expansion.shape[1]
    for _ in range(steps):
        if best == 0:
            break
        cols, a, b, c = arrays(p, orc.sites)
        rows = np.asarray(p.rows, dtype=float).reshape(-1, p.n)
        side = np.vstack((rows @ expansion, np.zeros((len(p.groups), d))))
        top = np.column_stack((a, side, np.zeros(len(b))))
        bottom = np.column_stack((np.zeros((d, len(c))), np.eye(d), -np.ones(d)))
        mat = np.vstack((top, bottom))
        rhs = np.r_[b, np.zeros(d)]
        target = np.r_[np.zeros(len(c) + d), 1.0]
        # Move away from electrical and decision boundaries. If this fails
        # the unshifted solve may still provide a global separating dual.
        interior = rhs.copy()
        interior[: len(p.rows)] -= 2e-7
        interior[len(p.rows) : len(b)] *= 1 - 2e-8
        keep = np.zeros((p.n // 2, len(target)))
        keep[np.arange(len(keep)), len(c) + np.arange(0, p.n, 2)] = -1
        full = np.vstack((mat, keep))
        interior = np.r_[interior, -np.ones(len(keep)) * 1e-7]
        r = solve_lp(target, full, interior, orc.stats)
        if not r.success:
            r = solve_lp(target, mat, rhs, orc.stats)
        if not r.success:
            # A certificate for emptiness with the extra channels free can
            # sometimes be obtained by relaxing only the original data rows.
            slack = np.zeros(len(rhs))
            slack[: len(p.rows)] = -1
            r = solve_lp(np.r_[target * 0, 1], np.column_stack((mat, slack)), rhs, orc.stats)
            if not r.success:
                break
        else:
            u = r
            # Prefer well-conditioned passive realizations among near-minimizers.
            if materialize and r.fun > 1e-7:
                rhs2 = np.r_[interior, target @ r.x + max(1e-7, 1e-6 * r.fun)]
                mat2 = np.column_stack(
                    (np.vstack((full, target)), np.r_[np.zeros(len(mat)), np.ones(len(keep)), 0.0])
                )
                polished = solve_lp(np.r_[target * 0, -1.0], mat2, rhs2, orc.stats)
                if polished.success:
                    u = polished
            h = expansion @ u.x[len(c) : len(c) + d]
            sample = plain(
                dict(
                    base=atoms(p, cols, u.x[: len(c)])[0],
                    addition_mohm=[relax(v, 10**13) for v in h],
                )
            )
            try:
                radius = witness(m, p, kind, sample)[0]
                if best is None or radius < best:
                    best = radius
                    proof["attack"] = sample
            except ValueError:
                pass
        try:
            dual, new = pricing(p, r.ineqlin.marginals, False, orc.sites)
            beta, alpha, _ = coefficients(p, dual)
        except (ValueError, ArithmeticError):
            break
        if beta < 0 and alpha == 0:
            proof["dual"] = plain(dual)
            break
        if beta < 0 and -beta / alpha > lower:
            lower = -beta / alpha
            proof["dual"] = plain(dual)
        if not new or (best is not None and best - lower <= Q(1, 20000)):
            break
        for g, t in new:
            orc.sites[g].add(min(g.hi, max(g.lo, Q(format(float(t), ".13g")))))
    realization = None
    require(type(sparse) is bool, "Expected a boolean sparse request")
    if (materialize or sparse) and best and len(hz) <= 18:
        short = compact(m, hz, p, kind, orc, best, receipt) if sparse else None
        if short:
            proof["attack"], tanks = short
        else:
            tanks = synthesize(hz, proof["attack"]["addition_mohm"])
        realization = dict(tanks_hex=encode_tanks(tanks), max_q=display_quality(tanks))
    doc = dict(
        format=FORMAT,
        parent=receipt["certificate_sha256"],
        kind=kind,
        proof=proof,
        result=verdict(m, kind, proof),
        realization=realization,
    )
    doc["sha256"] = sha(doc)
    check_stress(receipt, doc)
    return doc


def join(first, second):
    """Connect two numeric positive-element networks in series."""
    if first == ["Vshort port 0 0"]:
        return second
    if not second:
        return first
    names = {}
    result = []
    for side, seq in enumerate((first, second)):
        for row in seq:
            name, a, b, value = row.split()

            def map_node(node, side=side):
                if side == 0 and node == "port":
                    return "port"
                if side == 1 and node == "0":
                    return "0"
                key = "joint" if node in ("port", "0") else (side, node)
                return names.setdefault(key, "p" + str(len(names) + 1))

            result.append(f"{name[0]}{len(result) + 1} {map_node(a)} {map_node(b)} {value}")
    return result


def export(receipt, artifact, directory, simulate=False):
    from .spice import deck, measure, network

    check_stress(receipt, artifact)
    m, hz = data(receipt)
    p = system(m, artifact["kind"])
    require("attack" in artifact["proof"], "Missing explicit attack")
    attack = artifact["proof"]["attack"]
    radius, _, v = witness(m, p, artifact["kind"], attack)
    comp = []
    if radius:
        require(artifact["realization"] is not None, "Use stress --materialize")
        comp = circuit(decode_tanks(artifact["realization"]["tanks_hex"]))
    parts = join(network(m, attack["base"]), comp)
    write(Path(directory) / "combined.cir", deck(parts, hz).encode())
    if not simulate:
        return
    simulated = measure(parts, hz)
    residual = max(abs(float(u) - z) for u, z in zip(v, simulated, strict=True))
    require(residual < 1e-4, "Roundoff too large for SPICE cross-check")
    write(
        Path(directory) / "crosscheck.json",
        dict(
            max_error_mohm=residual,
            simulated_claim=float(m.value(tuple(map(q, simulated)))),
            unit=m.unit,
        ),
    )
