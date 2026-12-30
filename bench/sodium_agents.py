"""Candidate scores for one observation under the licensed development bank.

The control forest learns all action rewards on counterfactual thresholds.
Every selector receives the same reference and first loaded value. No data
from the test cell are available during training.
"""

from __future__ import annotations

from collections import defaultdict
from itertools import pairwise
from math import log2
from random import Random

from fork.io import Q, require
from fork.policy import clip, select_empirical, single_read
from fork.shape import solve

from .arts import ACTIONS, learned_reward, shape_input

MENU = (0, *ACTIONS)
RANKS = ("D-opt", "Model MI", "Label MI", "Pair cut", "Rescaled Q")
RULES = (
    "Transport",
    "Pilot",
    "Guard",
    "Learned",
    "Forest",
    *RANKS,
    *(f"Index {j}" for j in ACTIONS),
)
CONDITIONS = ((2500000, 5000), (3200000, 5000), (2500000, 25000))


def best(scores):
    return max(MENU, key=lambda j: (scores[j], -j))


def context(ref, dx, lim, e):
    return ref, dx, e, lim, lim - dx, 1000 * lim // max(5000, dx), 1000 * e // max(5000, dx)


def reward(history, limit, e, j):
    d = single_read(history[0], e, 10, j or 1, history[(j or 1) - 1])
    return learned_reward(d, limit, history[-1], j)


def data(train):
    tasks = []
    for ref, delta in train.values():
        dx = delta[0]
        for e in (5000, 25000):
            levels = {dx + e * k for k in range(-2, 15)}
            levels.update(max(dx, 5000) * i // 8 for i in range(8, 25))
            for lmt in sorted(levels):
                if clip(single_read(dx, e, 10), lmt) != "ambiguous":
                    continue
                tasks.append(
                    (context(ref, dx, lmt, e), tuple(reward(delta, lmt, e, j) for j in MENU))
                )
    return tasks


def forest(train):
    """24 multioutput extremely randomized regression trees, SSE gain.

    Each feature gets one uniformly random integer cut at each node. With
    n data and m on the left, the improvement times n is the squared norm
    of n * left_sum - m * total_sum divided by m * (n-m).
    """
    tasks = data(train)
    rng = Random(944021)

    def grow(rows, depth):
        n = len(rows)
        total = tuple(map(sum, zip(*(x[1] for x in rows), strict=True)))
        choice = None
        score = 0
        if n >= 16 and depth < 8 and any(y != rows[0][1] for _, y in rows):
            for j in range(len(rows[0][0])):
                values = [x[j] for x, _ in rows]
                a, b = min(values), max(values)
                if a == b:
                    continue
                t = rng.randrange(a, b)
                part = [pair for pair in rows if pair[0][j] <= t]
                m = len(part)
                if m < 8 or n - m < 8:
                    continue
                side = map(sum, zip(*(row[1] for row in part), strict=True))
                gain = Q(
                    sum((n * s - m * v) ** 2 for s, v in zip(side, total, strict=True)), m * (n - m)
                )
                if gain > score:
                    choice = (j, t, part)
                    score = gain
        if choice is None:
            return dict(total=total, count=n)
        j, t, part = choice
        return dict(
            feature=j,
            threshold=t,
            left=grow(part, depth + 1),
            right=grow([z for z in rows if z[0][j] > t], depth + 1),
        )

    return dict(training_rows=len(tasks), trees=[grow(tasks, 0) for _ in range(24)])


def forest_scores(model, features):
    ans = dict.fromkeys(MENU, Q(0))
    for tree in model["trees"]:
        z = tree
        while "feature" in z:
            z = z["left" if features[z["feature"]] <= z["threshold"] else "right"]
        for action, val in zip(MENU, z["total"], strict=True):
            ans[action] += Q(val, z["count"])
    return ans


def bits(k, n):
    return -sum((v / n) * log2(v / n) for v in (k, n - k) if v)


def discrimination(locations, labels, e):
    """Integrate uniform sensor noise exactly over endpoints of overlapping boxes."""
    changes = defaultdict(lambda: [0, 0])
    for u, k in zip(locations, labels, strict=True):
        changes[u - e][k] += 1
        changes[u + e][k] -= 1
    vertices = sorted(changes)
    n = len(labels)
    bad = sum(labels)
    pairs = (n - bad) * bad
    entropy = about = 0.0
    survivors = Q(0)
    cover = Q(0)
    counts = [0, 0]
    for t, u in pairwise(vertices):
        for k in (0, 1):
            counts[k] += changes[t][k]
        active = sum(counts)
        if not active:
            continue
        mass = (u - t) * active / Q(2 * e * n)
        cover += mass
        entropy += float(mass) * bits(counts[1], active)
        about += float(mass) * log2(n / active)
        if pairs:
            survivors += mass * counts[0] * counts[1] / pairs
    require(cover == 1, "Noise integral lost probability")
    mean = sum(locations) / Q(n)
    var = sum((y - mean) ** 2 for y in locations) / n
    return (
        0.5 * log2(1 + 3 * float(var) / e**2),
        about,
        max(0, bits(bad, n) - entropy),
        float(1 - survivors) if pairs else 0.0,
    )


def response_scores(dx, limit, e, curves):
    responses = [[Q(v * max(dx, 5000), max(curve[0], 5000)) for v in curve] for curve in curves]
    labels = [int(sig[9] > limit) for sig in responses]
    scores = {k: {0: 0} for k in RANKS}
    for j in ACTIONS:
        signals = [sig[j - 1] for sig in responses]
        stats = discrimination(signals, labels, e)
        for k, v in zip(RANKS[:4], stats, strict=True):
            scores[k][j] = round((v - (j - 1) / 40) * 10**12)
        values = []
        for sig in responses:
            unit = sig[j - 1].denominator
            pred = single_read(dx * unit, e * unit, 10, j, int(unit * sig[j - 1]))
            values.append(learned_reward(pred, limit * unit, sig[9] * unit, j))
        # The pilot is undecided, so skipping has utility -40.
        scores["Rescaled Q"][j] = sum(values) + 40 * len(curves)
    return {k: best(z) for k, z in scores.items()}


def policies(pilot, trained, trees):
    ref, v = pilot
    dx = ref - v
    order = sorted(
        trained, key=lambda k: (abs(ref - trained[k][0]) + 5 * abs(dx - trained[k][1][0]), k)
    )
    keys = order[:12]
    curves = [trained[t][1] for t in keys]
    out = {}
    for f, e in CONDITIONS:
        limit = ref - f
        s = shape_input(pilot, f, e)
        s.update(
            condition="Hakadi indexed discharge",
            reference="CC0 Hakadi sodium-ion, relative to preceding voltage",
        )
        z = solve(s)["result"]
        if z["status"] != "ambiguous":
            choice = dict.fromkeys(RULES, 0)
        else:
            p = z["plan"]
            guess = best(
                {j: sum(reward(trained[k][1], trained[k][0] - f, e, j) for k in keys) for j in MENU}
            )
            vals = forest_scores(trees, context(ref, dx, limit, e))
            choice = dict(
                Transport=select_empirical(dx, limit, e, 10, ACTIONS, [d[:9] for d in curves])[0],
                Pilot=0,
                Guard=int(p["at"]) if p["status"] == "request" else 0,
                Learned=guess,
                Forest=best(vals),
            )
            choice.update(response_scores(dx, limit, e, curves))
            choice.update({f"Index {j}": j for j in ACTIONS})
        require(set(choice) == set(RULES), "Missing baseline")
        out[f"{f}-{e}"] = dict(prior=z["status"], choice=choice)
    return dict(pilot=pilot, neighbors=keys, questions=out)
