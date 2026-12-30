from __future__ import annotations

from copy import deepcopy
from functools import cache
from itertools import combinations, product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from fork.instrument_check import check
from fork.instruments import encode, interpret, plan
from fork.io import Q, q, sha
from fork.shape import solve

from .test_shape import spec


def channel(i, group=None, **extras):
    d = dict(
        id="c" + str(i),
        at=i,
        group=group or "g" + str(i),
        radius=3,
        quantum=1,
        early=0,
        late=0,
        extra_cost=0,
    )
    return {**d, **extras}


def menu(rows, k=1, u=0):
    return dict(format="fork.instruments/1", channels=rows, faults=k, erasures=u)


def report(z, values):
    return dict(
        format="fork.instrument-reports/1", certificate=sha(z), values=values, reference="synthetic"
    )


def game(actions, faults, erasures):
    """Enumerate the restricted two-world adaptive game with persistent flips.

    Each world preassigns a set of lying groups and an erasure set. Every
    legal strategy must settle this subgame even if it could collect finer
    reports in the original problem. Repeating a group cannot refine it.
    """
    groups = sorted({g for _, g in actions})
    universe = []
    for i in range(faults + 1):
        for broken in combinations(groups, i):
            for j in range(erasures + 1):
                for lost in combinations([g for g in groups if g not in broken], j):
                    for actual in (0, 1):
                        word = tuple(
                            2 if g in lost else actual ^ int(g in broken) for _, g in actions
                        )
                        universe.append((actual, word))

    @cache
    def solve_tree(rows):
        goals = {universe[v][0] for v in rows}
        if len(goals) < 2:
            return 0
        result = float("inf")
        for col, (cost, _) in enumerate(actions):
            parts = [tuple(v for v in rows if universe[v][1][col] == z) for z in range(3)]
            if rows in parts:
                continue
            result = min(result, cost + max(solve_tree(x) for x in parts))
        return result

    v = solve_tree(tuple(range(len(universe))))
    return v if v != float("inf") else "infinite"


class Instruments(TestCase):
    def test_exact_cut_and_permission(self):
        s = spec([50])
        a = s["actions"]
        a.append(dict(at="136/19", permitted=True, cost=1, reason="Boundary"))
        b = dict(s, actions=[a[-1]])
        self.assertEqual(solve(b)["result"]["plan"]["status"], "indistinguishable")
        b["actions"][0]["at"] = "136001/19000"
        self.assertEqual(solve(b)["result"]["plan"]["minimum"], 1)
        b["actions"][0]["permitted"] = False
        self.assertEqual(solve(b)["result"]["plan"]["minimum"], "infinite")
        r = plan(s, menu([channel(7, radius=0)], 0))
        self.assertEqual(r["result"]["minimum"], 7)
        r = plan(s, menu([channel(7, early="1/2", radius=0)], 0))
        self.assertEqual(r["result"]["minimum"], "infinite")
        self.assertEqual(encode(Q(-1, 2), {"step": 1}), 0)
        self.assertEqual(encode(Q(1, 2), {"step": 1}), 1)

    def test_same_fault_group(self):
        s = spec([50])
        s["budget"] = 100
        d = menu([channel(7), channel(8), channel(9, "g7")])
        r = plan(s, d)
        self.assertEqual(check(s, d, r)["status"], "indistinguishable")
        d["channels"].append(channel(9, id="backup", extra_cost=5))
        r = plan(s, d)
        with patch("fork.instruments.hull", side_effect=AssertionError):
            verdict = check(s, d, r)
        self.assertEqual(verdict["minimum"], 29)
        self.assertEqual(verdict["buy"], ["c7", "c8", "backup"])
        for which in ("buy", "minimum"):
            fake = deepcopy(r)
            fake["result"][which] = 0
            with self.assertRaises(ValueError):
                check(s, d, fake)
        s["budget"] = 28
        self.assertEqual(plan(s, d)["result"]["status"], "over_budget")
        s["actions"][-1]["permitted"] = False
        self.assertEqual(plan(s, d)["result"]["status"], "indistinguishable")

    def test_reports_with_erasures(self):
        s = spec([50])
        s["budget"] = 100
        d = menu([channel(7), channel(8), channel(9), channel(9, id="last", group="back")], 1, 1)
        z = plan(s, d)
        names = z["result"]["buy"]
        for true in (0, 1):
            for i, j in product(range(4), repeat=2):
                if i == j:
                    continue
                data = {
                    c: (None if n == i else 300 if true ^ (j == n) else 110)
                    for n, c in enumerate(names)
                }
                out = interpret(s, d, z, report(z, data))
                self.assertTrue(out["excluded"]["pass" if true else "failure"])
                self.assertFalse(out["excluded"]["failure" if true else "pass"])
        data = dict.fromkeys(names, None)
        self.assertEqual(interpret(s, d, z, report(z, data))["status"], "outside_fault_model")
        bad = report(z, dict.fromkeys(names, "1/2"))
        with self.assertRaises(ValueError):
            interpret(s, d, z, bad)
        with self.assertRaises(ValueError):
            interpret(s, d, z, report(z, {}))

    def test_complete_binary_game(self):
        rng = Random(71710)
        for _ in range(70):
            s = spec([50])
            s["budget"] = 100
            rows = [
                channel(8, id=f"x{j}", group=f"g{rng.randrange(6)}", extra_cost=rng.randint(0, 12))
                for j in range(rng.randint(1, 7))
            ]
            k, u = rng.randrange(2), rng.randrange(3)
            price = game([(x["extra_cost"] + 8, x["group"]) for x in rows], k, u)
            self.assertEqual(plan(s, menu(rows, k, u))["result"]["minimum"], price)

    def test_unequal_precisions(self):
        rng = Random(310)
        count = 0
        for _ in range(150):
            s = spec([58, 85, 104], limit=rng.randrange(145, 206), guard=rng.randrange(10, 45))
            s["history"][1]["error"] = rng.randrange(8, 30)
            d = menu(
                [
                    channel(
                        j,
                        radius=rng.randint(0, 40),
                        quantum=rng.choice([0, "1/3", 1, 30, 80]),
                        early="5/7",
                        late="2/3",
                    )
                    for j in range(4, 10)
                ],
                0,
            )
            r = plan(s, d)
            decision = check(s, d, r)
            if "channels" not in decision:
                continue
            count += 1
            for x in decision["channels"].values():
                if x["separates"]:
                    self.assertGreater(q(x["failure_lower"]), q(x["pass_upper"]))
            altered = deepcopy(r)
            altered["proof"]["passing"][-1][1] = "1000000"
            with self.assertRaises(ValueError):
                check(s, d, altered)
        self.assertGreater(count, 100)

    def test_invalid_and_irrelevant(self):
        s = spec([50])
        for d in [
            menu([channel(11)]),
            menu([channel(2, early=5)]),
            menu([channel(2, quantum=-1)]),
            menu([channel(7), channel(7)]),
            menu([], k=True),
        ]:
            with self.assertRaises(ValueError):
                plan(s, d)
        self.assertEqual(plan(spec([600]), menu([]))["result"]["minimum"], 0)
        self.assertEqual(plan(spec([600, 10]), menu([]))["result"]["status"], "review_evidence")
