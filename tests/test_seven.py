"""Control attacks on records falling between the elementary price bounds."""

from __future__ import annotations

from itertools import combinations_with_replacement, product
from random import Random
from unittest import TestCase

from fork.io import Q, q, read, sha
from fork.work import abstract_replay, coefficients, dot, parse, replay_amplitudes, work
from fork.work_attack import attack, verify
from fork.work_check import check
from fork.work_six import applies, perturb
from tools.seven import FOLDER, search, sign_check, support
from tools.work_profile import contract, word


class Seven(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = contract("3")
        cls.z = read(FOLDER / "certificate.json")
        cls.p = parse(cls.s)
        cls.virtual = abstract_replay(cls.p)

    def test_short_and_rational_programs(self):
        z = check(self.s, self.z)
        self.assertEqual(z["minimum_slots"], 244)
        self.assertEqual(z["fundamental"]["six_block"]["pairs"], sign_check())
        self.assertEqual(q(support(self.s, self.z)["noise"]), search()[1])
        self.assertTrue(z["fixed_batch_radius_sharp"])
        self.assertLess(q(z["estimator"]["radius_pj"]), 3)
        self.assertEqual(
            check(self.s, read(FOLDER / "unrefined.json"))["adaptive_lower_slots"], 212
        )

    def test_end_to_end_challenges(self):
        for case in ("six-six", "six-seven", "sparse"):
            d = read(FOLDER / case / "attempt.json")
            z = read(FOLDER / case / "attack.json")
            self.assertEqual(z, attack(self.s, self.z, d))
            self.assertEqual(verify(self.s, self.z, d, z)["target_pj"], ["287", "293"])
        x = dict(
            format="fork.work-attempt/1", certificate=sha(self.z), trials=self.z["proof"]["batch"]
        )
        with self.assertRaises(ValueError):
            attack(self.s, self.z, x)
        a = dict(x, trials=[word(self.p, "a", ["1/2", 0, 0, 1, -1, -1, "2/3"])])
        self.assertEqual(
            verify(self.s, self.z, a, attack(self.s, self.z, a))["target_pj"], ["287", "293"]
        )

    def check_pair(self, words):
        p = self.virtual
        pair = perturb(p, words)
        for key, expected in (("passing", 287), ("failing", 293)):
            m = coefficients(p, pair[key])
            self.assertEqual(work(p, m, p.desired), expected)
            # Direct causal convolution, independent of the lag identity.
            for w in words:
                v = sum(w[i] * w[j] * m[0][i - j] for i in range(len(w)) for j in range(i + 1))
                self.assertLessEqual(abs(v - p.center * dot(w, w)), p.error(len(w)))

    def test_six_blocks_continuum(self):
        # All relative polarity choices anchored at +1. Test unequal
        # amplitudes and exact zeros in addition to the algebraic proof.
        rng = Random(97141)
        corners = [(1, *w) for w in product((1, -1), repeat=5)]
        for a, b in combinations_with_replacement(corners, 2):

            def jitter(values):
                return [x * rng.choice((Q(1, 2), Q(1), Q(8, 9))) for x in values]

            self.check_pair([jitter(a), jitter(b), [Q(-1)]])
        for n in range(6, 15):
            self.check_pair([[Q(1, 2), *([Q(1)] * (n - 2)), Q(-1, 2)]])
        w = [Q(1, 2), Q(1), Q(0), Q(1), Q(1), Q(-1, 2)]
        self.check_pair([w, w[::-1], [Q(1)]])
        self.check_pair([[Q(1, 2), *[Q(-1)] * 4, Q(1, 2)], [Q(1, 2), *[Q(1)] * 5, Q(1, 2)]])

    def test_lower_bound_rejects_changed_assumptions(self):
        for change in (
            dict(min_active_gain="1/3"),
            dict(guard_pj=4),
            dict(limit_pj=120),
            dict(reset_slots=17),
            dict(max_slots=96),
        ):
            other = parse(dict(self.s, **change))
            self.assertFalse(applies(abstract_replay(other), 16, other.reset))
            with self.assertRaises(ValueError):
                check(dict(self.s, **change), dict(self.z, question=sha(dict(self.s, **change))))
        p = parse(dict(self.s, min_active_gain="4/5"))
        with self.assertRaises(ValueError):
            replay_amplitudes(p, tuple(map(q, self.z["proof"]["batch"][1]["drive"])))
