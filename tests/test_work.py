"""Peak, exposure, matching portfolios and outside-band mechanisms."""

from __future__ import annotations

from copy import deepcopy
from importlib.util import find_spec
from itertools import combinations, product
from random import Random
from unittest import TestCase, skipUnless
from unittest.mock import patch

from fork import check_work, work_plan
from fork.io import Q, q, read
from fork.operations import dispatch
from fork.work import (
    baseline,
    coefficients,
    correlations,
    dot,
    from_rows,
    line,
    materialize,
    measure,
    parse,
)
from fork.work_check import check_readout, covered, survive
from fork.work_codes import complementary, counterpart, example, tensor
from fork.work_design import readout
from fork.work_linear import maximize
from fork.work_spice import integrate, netlist
from fork.work_stress import check as check_stress
from fork.work_stress import response, stress
from tools.work_cases import E, problem


def bundle(name="pass"):
    return tuple(
        read(E / (f + ".json"))
        for f in ("spec", "certificate", name + "/reports", name + "/readout")
    )


class Work(TestCase):
    def test_lag_identity_with_aperiodic_tails(self):
        rng = Random(314755)
        for n in range(1, 15):
            a = tuple(Q(rng.randint(-10, 10), 7) for _ in range(n))
            impulse = [Q(rng.randint(-50, 50)) for _ in range(n)]
            y = [sum(a[j] * impulse[i - j] for j in range(i + 1)) for i in range(n)]
            self.assertEqual(dot(y, a), dot(correlations(a, n), impulse))
            for count in (2, 4, 16):
                r, s = complementary(count)
                energies = [correlations(tensor(z, a), n * count) for z in (r, s)]
                self.assertEqual(
                    tuple(x + y for x, y in zip(*energies, strict=True)),
                    tuple(2 * count * t for t in correlations(a, n * count)),
                )
        for j in (1, 2):
            x = example(j)
            match = counterpart(x)
            self.assertEqual(correlations(match, len(x)), correlations(x, len(x)))
            self.assertEqual(max(map(abs, match)), 1)
        self.assertIsNone(counterpart((3, 1, 4)))
        self.assertIsNone(counterpart(example(), cap=1))

    def test_synthesis(self):
        p = parse(problem())
        for y in (-1, 1):
            vals = tuple(
                Q(5) if k == 0 else Q(y, 200) if k in (1, 2, 7, 33, 103) else Q(0)
                for k in range(p.slots)
            )
            varying = (Q(0),) * p.slots
            device = materialize(p, vals, varying)
            self.assertEqual(coefficients(p, device), (vals, varying))
        with self.assertRaises(ValueError):
            coefficients(p, dict(baseline(1), lines=[line(Q(1), Q(-2), 1)]))
        self.assertEqual(
            integrate(b"".join(f"{j} {j} {j}\n".encode() for j in range(13)), 12), (576e12, 13)
        )

    def test_new_search_and_independent_replay(self):
        spec, z, r, answer = bundle()
        self.assertEqual(work_plan(spec), z)
        with patch("fork.work_design.solve", side_effect=AssertionError):
            m = check_work(spec, z)
            self.assertEqual(m["minimum_slots"], 392)
            self.assertEqual(m["estimator"]["radius_pj"], "299/1000")
            self.assertTrue(m["globally_minimum_radius"])
            self.assertEqual(check_readout(spec, z, r, answer)["status"], "verified")
        self.assertEqual(readout(spec, z, r), answer)
        altered = deepcopy(z)
        altered["proof"]["weights"]["flat-4a"] = "1/9"
        with self.assertRaises(ValueError):
            check_work(spec, altered)
        altered = deepcopy(z)
        altered["proof"]["batch"][1]["drive"][42] = 0
        with self.assertRaises(ValueError):
            check_work(spec, altered)
        with self.assertRaises(ValueError):
            check_work(dict(spec, drift_ohm=2), z)
        with self.assertRaises(ValueError):
            check_work(dict(spec, budget_slots=391), z)
        for err in ["wrong", {"flat-4a": 0}, {"flat-4a": -100, "flat-4b": 200}]:
            fake = dict(r, work_pj=err)
            with self.assertRaises(ValueError):
                check_readout(spec, z, fake, answer)
        self.assertEqual(
            readout(spec, z, dict(r, work_pj={"flat-4a": -100, "flat-4b": 200}))["result"][
                "status"
            ],
            "unresolved",
        )
        self.assertEqual(check_readout(*bundle("fail"))["status"], "falsified")

    def test_lower_pair_for_every_shorter_policy(self):
        spec, z, *_ = bundle()
        p = parse(spec)
        rivals = [survive(p, d, p.guard) for d in z["result"]["fundamental"]["pairs"]]
        self.assertEqual(len(rivals), 2)
        rng = Random(1)
        for n in [1, 2, 97, 194, 195, 196]:
            for x, y in product((-1, 0, 1, Q(1, 2)), repeat=2):
                probe = p.proposed(
                    "wave",
                    tuple(
                        [rng.choice((-1, 1)) for _ in range(max(0, n - 2))]
                        + ([x, y] if n > 1 else [1])
                    ),
                )
                hits = sum(covered(p, d, probe) for d in rivals)
                self.assertGreaterEqual(hits, 2 if n < 196 else 1)
        for a in from_rows(p, z["proof"]["batch"]):
            self.assertEqual(sum(covered(p, d, a) for d in rivals), 1)

    def test_drift_and_activity_limits(self):
        spec = problem()
        v = work_plan(dict(spec, drift_ohm="1/9000"))["result"]
        self.assertEqual((v["status"], v["minimum_slots"]), ("indistinguishable", "infinite"))
        self.assertEqual(v["fundamental"]["uniform_radius_lower_pj"], "3/10")
        v = work_plan(dict(spec, drift_ohm="1/10000"))["result"]
        self.assertEqual((v["status"], v["minimum_slots"]), ("request", 392))
        v = work_plan(dict(spec, max_squared_sum="49/4"))["result"]
        self.assertEqual(v["status"], "indistinguishable")
        self.assertEqual(v["fundamental"]["uniform_radius_lower_pj"], "1013/250")
        r = work_plan(dict(spec, budget_slots=391))["result"]
        self.assertEqual((r["status"], r["buy"]), ("over_budget", []))
        with self.assertRaises(ValueError):
            from_rows(parse(dict(spec, max_squared_sum=1)), [dict(id="q", drive=[1, 1])])
        with self.assertRaises(ValueError):
            from_rows(parse(dict(spec, family="replay")), [dict(id="q", drive=[1, 1])])
        x = work_plan(dict(spec, family="replay"))["result"]
        self.assertEqual(q(x["fundamental"]["uniform_radius_lower_pj"]), 16 * q("0.299"))

    def test_rank_and_finite_optimization(self):
        # An action must be excluded even when its cost is the lowest.
        s = dict(
            problem(),
            family="listed",
            history=[],
            max_slots=4,
            target=[1, 2],
            limit_pj=40,
            guard_pj=10,
            actions=[
                dict(id=f"x{j}", drive=d, permitted=j != 0, reason="synthetic", extra_slots=0)
                for j, d in enumerate(([0.5, 1], [1], [1, 1], [-1, 1]))
            ],
        )
        v = work_plan(s)
        z = check_work(s, v)
        used = z["buy"]
        self.assertNotIn("x0", used)
        self.assertIn(z["status"], ("request", "unresolved"))
        if used:
            p = parse(s)
            rivals = [survive(p, d, p.guard) for d in v["proof"]["attacks"]]
            allowed = [a for a in p.catalogue if a.allowed]
            choices = []
            for n in range(4):
                for batch in combinations(allowed, n):
                    if all(any(not covered(p, w, a) for a in batch) for w in rivals):
                        choices.append(sum(a.cost for a in batch))
            self.assertLessEqual(min(choices), z["adaptive_lower_slots"])
        altered = deepcopy(s)
        altered["actions"][1]["drive"] = [True]
        with self.assertRaises(ValueError):
            work_plan(altered)
        with self.assertRaises(ValueError):
            work_plan(dict(s, source="permissioned", history=problem()["history"]))
        no_action = work_plan(dict(s, actions=[]))
        self.assertEqual(no_action["result"]["status"], "indistinguishable")
        unlimited = work_plan(
            dict(
                s,
                family="all_signed",
                actions=[],
                history=[
                    dict(id="q", drive=["1/2", 1], work_pj=10, error_pj="1/100", reference="known")
                ],
            )
        )
        self.assertEqual(unlimited["result"]["minimum_slots"], 0)

    def test_knee_and_revision(self):
        args = bundle()
        s, c, r, z = args
        d = stress(*args, slope=10)
        result = check_stress(*args, d, slope=10)
        self.assertTrue(
            result["opposition"] and result["setting_sharp"] and all(result["sharp_base"])
        )
        self.assertEqual(result["interval_pj"], ["115137/500", "248497/1000"])
        self.assertLessEqual(q(result["upper_at_setting_pj"]), 245)
        self.assertGreater(q(result["upper_next_pj"]), 245)
        self.assertEqual(result["basis_points"], 9932)
        p = parse(s)
        self.assertEqual(response(p), Q(141, 80))
        self.assertEqual(response(p, Q(1, 4)), 0)
        self.assertEqual(stress(*args, slope="unbounded")["result"]["basis_points"], 2500)
        self.assertEqual(stress(*args, slope="28256/3525")["result"]["status"], "verified")
        with self.assertRaises(ValueError):
            check_stress(*args, d, slope=0)
        broken = deepcopy(d)
        broken["proof"]["high"]["series_ohm"] = 10
        with self.assertRaises(ValueError):
            check_stress(*args, broken, slope=10)
        self.assertEqual(
            check_stress(*bundle("fail"), stress(*bundle("fail"), slope=2), slope=2)["status"],
            "falsified",
        )
        for action in from_rows(p, c["proof"]["batch"]):
            self.assertTrue(all(abs(v) <= 1 for v in action.drive))
        self.assertEqual(measure(p, result["port"], p.desired), q(result["base_witness_pj"]))
        self.assertIn(b"Bdead", netlist(s, result["port"], p.desired, slope=10))
        with self.assertRaises(ValueError):
            netlist(s, result["port"], p.desired, slope="1\n!bad")
        forged = deepcopy(r)
        forged["work_pj"]["flat-4a"] = "500"
        with self.assertRaises(ValueError):
            check_stress(s, c, forged, z, d, slope=10)

    def test_agent(self):
        s, c, r, z = bundle()
        a = dict(spec=s, certificate=c, record=r, answer=z, slope=10)
        obj = dispatch(dict(op="work-stress", args=a))
        self.assertTrue(
            dispatch(dict(op="work-stress-check", args=dict(a, document=obj)))["opposition"]
        )
        self.assertEqual(
            dispatch(dict(op="work-check", args=dict(spec=s, certificate=c))), c["result"]
        )
        self.assertEqual(
            dispatch(dict(op="work-read", args=dict(spec=s, certificate=c, record=r))), z
        )

    @skipUnless(find_spec("scipy"), "Additional numerical reference")
    def test_independent_lp(self):
        from warnings import catch_warnings, simplefilter

        from scipy.optimize import linprog

        rng = Random(3325)
        for _ in range(110):
            m, n = rng.randint(1, 7), rng.randint(1, 7)
            a = [[Q(rng.randint(-4, 4)) for _ in range(n)] for _ in range(m)]
            c = [Q(rng.randint(-4, 4)) for _ in range(n)]
            b = [rng.randint(0, 6) for _ in range(m)]
            point, dual, _ = maximize(a, b, c)
            with catch_warnings():
                simplefilter("ignore")
                ref = linprog(
                    [-x for x in c],
                    A_ub=[*a, *[[-v for v in r] for r in a]],
                    b_ub=b + b,
                    bounds=(None, None),
                    method="highs-ds",
                    # x=0 is always feasible. Keep unbounded rays in view.
                    options={"threads": 1, "presolve": False},
                )
            self.assertTrue(all(abs(dot(r, point)) <= v for r, v in zip(a, b, strict=True)))
            if dual is None:
                self.assertTrue(all(dot(r, point) == 0 for r in a))
                self.assertEqual(ref.status, 3)
                self.assertGreater(dot(c, point), 0)
            else:
                self.assertTrue(ref.success)
                self.assertAlmostEqual(float(dot(c, point)), -ref.fun)
