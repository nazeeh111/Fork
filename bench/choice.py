"""Common decision slate. Selectors can see no assessment measurement outside the baseline."""

from __future__ import annotations

import math
from random import Random

import numpy as np

from fork.model import build, program
from fork.model import values as values_for
from fork.search import Stats, arrays, initial, solve_lp

NAMES = (
    "Fork",
    "No query",
    "Random",
    "D-optimal",
    "Goal c-optimal",
    "Pair discrimination",
    "Minimax grid",
    "Model falsification",
    "Decision edge cut",
    "Learned Q",
    "Single fit",
)


def stack(inputs):
    m = build(**inputs)
    p = inputs["design"]["plant"]
    freq = np.array([float(v) for k, v in sorted(p["tones_hz"].items())])
    ids = [i for i, y, e in m.evidence]
    y = np.array([float(y) for _, y, e in m.evidence])
    return m, freq, ids, y


def one_pole(freq, idx, y):
    """Constrained profile least squares, followed by a local log-Jacobian."""
    import scipy.optimize as so

    best = None
    for pole in np.geomspace(0.01, 1e5, 36):
        r = 1 / (1 + 1j * freq / pole)
        a = np.zeros((2 * len(freq), 3))
        a[::2, 0] = 1
        a[1::2, 1] = freq / 1000
        a[::2, 2] = r.real
        a[1::2, 2] = r.imag
        params, residual = so.nnls(a[idx], y)
        if best is None or residual < best[0]:
            deriv = 1j * (freq / pole) * r**2 * params[-1]
            jac = np.column_stack((a * params, np.column_stack((deriv.real, deriv.imag)).ravel()))
            best = residual, a @ params, jac
    return best[1:]


def grid_width(m, key, stats):
    """Finite-grid conditional diameter. A score for ordering, never an enclosure."""
    sites = {g: initial(g, 24) for g in m.groups}
    _, A, b, c = arrays(program(m, "pair", [key]), sites)
    r = solve_lp(-c, A, b, stats)
    if r.success:
        return max(0, -r.fun)
    return 0 if r.status == 2 else 1e12


def features(model, freq, idx, y, receipt, training):
    allowed = tuple(a for a in model.allowed if a.cost <= model.budget)
    stats = Stats()
    w = np.asarray(model.claim, dtype=float)
    single, j = one_pole(freq, idx, y)
    sigma = float(model.evidence[0][2]) / math.sqrt(3)
    base = j[idx].T @ j[idx] / sigma**2 + np.eye(4) * 1e-6
    c = j.T @ w
    witnesses = receipt["result"]["witnesses"]
    dev_x, dev_y, dev_gain = training
    d = np.sum(((dev_x - y) / np.maximum(dev_x.std(axis=0), 0.32)) ** 2, axis=1)
    # A local policy trained on logged action rewards for the development cells.
    kernel = np.exp(-0.5 * (d - d.min()) / max(0.02, float(np.partition(d, 6)[6]) / 3))
    posterior = kernel / kernel.sum()
    y_class = dev_y @ w + float(model.offset) > float(model.limit)
    different = y_class[:, None] != y_class[None, :]
    pair_weight = posterior[:, None] * posterior[None, :] * different
    table = {}
    for a in allowed:
        channels = [i for i, e in a.errors]
        eps = np.array([float(e) for i, e in a.errors])
        unit = np.maximum(eps, 1e-8)
        x = j[channels] / (unit[:, None] / math.sqrt(3))
        info = base + x.T @ x

        def hit(key, columns=channels):
            return np.asarray(model.predictions(witnesses[key]["network"]), dtype=float)[columns]

        left = hit("best")
        right = hit("worst")
        y_bins = np.floor(dev_y[:, channels] / (2 * unit) + 0.5)
        histories, bin_id = np.unique(y_bins, axis=0, return_inverse=True)
        bin_id = bin_id.reshape(-1)
        probs = np.bincount(bin_id, weights=posterior, minlength=len(histories))
        # Expected weight of decision edges left wholly inside the observed bin.
        keep = bin_id[:, None] == bin_id[None, :]
        residual = float((pair_weight * keep * probs[bin_id, None]).sum())
        table[a.key] = {
            "D-optimal": float(np.linalg.slogdet(info)[1]),
            "Goal c-optimal": -float(c @ np.linalg.solve(info, c)),
            "Pair discrimination": float(np.linalg.norm((left - right) / unit)),
            "Minimax grid": -grid_width(model, a.key, stats),
            "Model falsification": float(
                max(np.linalg.norm((v - single[channels]) / unit) for v in (left, right))
            ),
            "Decision edge cut": float(pair_weight.sum() - residual) / a.cost,
            "Learned Q": float(posterior @ dev_gain[a.key]),
        }
    return table, stats.lp_calls


def choices(inputs, receipt, training, seed):
    m, f, ids, observations = stack(inputs)
    r = receipt["result"]
    all_choices = dict.fromkeys(NAMES)
    if r["status"] != "ambiguous":
        return all_choices, {}, 0
    table, lp = features(m, f, ids, observations, receipt, training)
    req = r["plan"]["request"]
    all_choices["Fork"] = req["action"] if req else None
    if table:
        all_choices["Random"] = Random(seed).choice(sorted(table))
        for name in NAMES[3:-1]:
            all_choices[name] = min(
                table, key=lambda key: (-round(table[key][name], 10), m.action(key).cost, key)
            )
        all_choices["Single fit"] = all_choices["D-optimal"]
    return all_choices, table, lp


def guess(inputs):
    m, f, idx, y = stack(inputs)
    fitted, _ = one_pole(f, idx, y)
    return float(m.offset) + float(fitted @ np.asarray(m.claim, dtype=float))


def training_data(dev, make, observe):
    """Offline fitted rewards use a 24-cell scale grid, disjoint training labels only."""
    stats = Stats()
    x = []
    responses = []
    scores = {}
    for rec in dev:
        inputs = make(rec)
        m, _, _, given = stack(inputs)
        x.append(given)
        obs = observe(rec, m.channels)
        responses.append(obs)
        sites = {g: initial(g, 24) for g in m.groups}
        p = program(m, "max")
        cols, A, b, c = arrays(p, sites)
        base = np.array([list(map(float, values_for(g, t))) for g, t in cols]).T
        for a in m.allowed:
            if a.cost > m.budget:
                continue
            ids = [i for i, e in a.errors]
            z = base[ids]
            err = np.asarray([float(e) for i, e in a.errors])
            y = obs[ids]
            a1 = np.vstack((A, z, -z))
            b1 = np.r_[b, y + err, -y + err]
            top, bottom = solve_lp(-c, a1, b1, stats), solve_lp(c, a1, b1, stats)
            reward = 0
            if top.success and bottom.success:
                lo = bottom.fun + float(m.offset)
                hi = -top.fun + float(m.offset)
                cert = bool(hi <= float(m.limit) or lo > float(m.limit))
                truth = obs @ np.asarray(m.claim, dtype=float) + float(m.offset)
                reward = float(
                    cert and (hi <= float(m.limit)) == (truth <= float(m.limit))
                ) - float(cert and not (lo - 1e-6 <= truth <= hi + 1e-6))
            scores.setdefault(a.key, []).append(reward - 0.01 * a.cost)
    return (
        np.array(x),
        np.array(responses),
        {k: np.array(v) for k, v in scores.items()},
    ), stats.lp_calls
