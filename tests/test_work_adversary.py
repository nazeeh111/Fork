"""Adversarial calls on complete programs and continuous signed block menus."""

from __future__ import annotations

from copy import deepcopy
from itertools import product
from random import Random
from unittest import TestCase

from fork.io import Q, read, sha
from fork.operations import dispatch
from fork.work import from_rows, parse
from fork.work_attack import attack, verify
from fork.work_check import check, covered, survive
from fork.work_codes import complementary
from fork.work_design import plan
from tools.work_cases import E
from tools.work_profile import contract, word


def attempt(z, rows):
    return dict(format="fork.work-attempt/1", certificate=sha(z), trials=rows)


class Obstruction(TestCase):
    def test_saturated_class(self):
        # Every ternary word fitting the cheap budget on the 2-slot target.
        spec = dict(
            contract("9"),
            target=[2, -1],
            guard_pj="1.9",
            limit_pj=20,
            max_slots=16,
            budget_slots=26,
            reset_slots=0,
            min_active_gain=1,
        )
        p = parse(spec)
        z = plan(spec)
        v = check(spec, z)
        self.assertEqual(v["fundamental"]["kind"], "polarity_echo")
        self.assertEqual(v["adaptive_lower_slots"], 12)
        for t in range(1, 6):
            for sign in product((-1, 0, 1), repeat=t):
                if not any(sign):
                    continue
                req = attempt(z, [word(p, "x", sign)])
                doc = attack(spec, z, req)
                self.assertEqual(verify(spec, z, req, doc)["cost_slots"], 2 * t)
        one = word(p, "x", [1, 0, 0, 0, -1])
        b = word(p, "x", [-1, 0, 0, 1])
        with self.assertRaises(ValueError):
            attack(spec, z, attempt(z, [one, b]))

    def test_nonuniform_mixed_histories(self):
        rng = Random(87234)
        for j in (2, 4, 8):
            s = dict(
                contract(str({2: 12, 4: 5, 8: Q(9, 4)}[j])),
                target=[4, -1, 0, 1],
                limit_pj=350,
                max_slots=64,
                reset_slots=7,
                budget_slots=1000,
                drift_ohm="1/1000",
            )
            p = parse(s)
            z = plan(s)
            lower = 2 * (j * 4 + 7)
            self.assertEqual(z["result"]["minimum_slots"], lower)
            for _ in range(8):
                words = []
                cost = 0
                while 11 + cost < lower:
                    t = rng.randint(1, min(16, (lower - 8 - cost) // 4))
                    controls = [rng.choice(["1/2", "-2/3", 0, 1, -1]) for _ in range(t)]
                    if not any(controls):
                        controls[0] = -1
                    words.append(word(p, "a", controls))
                    cost += 4 * t + 7
                req = attempt(z, words)
                v = attack(s, z, req)
                self.assertEqual(verify(s, z, req, v)["cost_slots"], cost)

    def test_reject_unpaid_or_forged(self):
        p = E / "prices/5"
        spec, z, r, d = [
            read(p / (k + ".json")) for k in ("spec", "certificate", "attempt", "attack")
        ]
        y = dispatch(dict(op="work-attack", args=dict(spec=spec, certificate=z, attempt=r)))
        self.assertEqual(y, d)
        self.assertEqual(
            dispatch(
                dict(
                    op="work-attack-check",
                    args=dict(spec=spec, certificate=z, attempt=r, document=d),
                )
            ),
            d["result"],
        )
        wrong = deepcopy(d)
        wrong["ports"]["passing"]["lines"][0]["round_trip"] = 1
        with self.assertRaises(ValueError):
            verify(spec, z, r, wrong)
        with self.assertRaises(ValueError):
            from_rows(parse(spec), [word(parse(spec), "tiny", ["1/5", 0])])
        signed = deepcopy(r)
        signed["trials"][0]["drive"][0] = "1/3"
        signed_attack = dict(y, attempt=sha(signed))
        with self.assertRaises(ValueError):
            verify(spec, z, signed, signed_attack)

    def test_member_not_limited_to_two_templates(self):
        spec = contract("5")
        p = parse(spec)
        z = plan(spec)
        signs = [1, 1, -1, 1, -1, 1, 1, "-1/2"]
        w = word(p, "t", signs)
        entry = from_rows(p, [w])[0]
        req = attempt(z, [w])
        solution = attack(spec, z, req)
        rivals = survive(p, solution["ports"], p.guard)
        self.assertTrue(covered(p, rivals, entry))
        self.assertEqual(solution["ports"]["passing"]["lines"][0]["round_trip"], 112)
        self.assertEqual(solution["result"]["target_pj"], ["285", "295"])

    def test_more_lengths_and_gaps(self):
        from fork.work import correlations

        for n in (2, 4, 10, 16, 20, 40, 80):
            a, b = complementary(n)
            self.assertEqual(
                [x + y for x, y in zip(correlations(a, n), correlations(b, n), strict=True)],
                [2 * n] + [0] * (n - 1),
            )
        s = contract("3")
        d = plan(s, refine=False)["result"]
        self.assertIsNone(d["minimum_slots"])
        self.assertEqual((d["adaptive_lower_slots"], d["sufficient_slots"]), (212, 276))
        self.assertEqual(plan(s)["result"]["minimum_slots"], 244)
