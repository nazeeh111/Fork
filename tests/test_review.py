"""The two verified programs need not return the same bit inside the guard."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from fork.code_tree import check_tree, code_header
from fork.integer_score import check_score, header
from fork.io import q, read
from fork.step import Step
from tools.cases import ROOT


class GuardExample(TestCase):
    @classmethod
    def setUpClass(cls):
        e = ROOT / "examples/codes"
        s = ROOT / "results/short"
        cls.pilot = read(e / "spec.json")
        d = read(e / "digital/proof.json")
        cls.args = (
            cls.pilot,
            read(e / "clock.json"),
            d["digital"],
            d["fallback"].encode(),
            d["tree"],
        )
        cls.cert = read(s / "certificate.json")
        cls.values = [3345, 3329, 3317, 3300]

    def test_gap_and_non_equivalence(self):
        c = Step(self.pilot)

        def d(k):
            return q("665.21") + q("11.78") * k

        self.assertTrue(c.l <= d(1) <= c.h)
        self.assertTrue(
            all(abs(c.rest - d(k) - r) <= q("5.5") for k, r in enumerate(self.values, 2))
        )
        self.assertEqual(c.rest - d(16), q("3175.88"))
        self.assertTrue(c.p < d(16) < c.f)
        tree = check_tree(*self.args)["program"]

        def active(z):
            if "tick" in z:
                return {z["tick"]} | active(z["left"]) | active(z["right"])
            return {j for j, w in enumerate(z["weights"], 2) if w}

        self.assertEqual(active(tree), {2, 5})
        while "tick" in tree:
            tree = tree["left" if self.values[tree["tick"] - 2] <= tree["cut"] else "right"]
        score = -sum(u * v for u, v in zip(tree["weights"], self.values, strict=True))
        self.assertLessEqual(score, tree["pass_max"])
        check_score(self.pilot, self.cert)
        self.assertEqual(2 * self.values[-1] - self.values[0], 3255)
        self.assertLess(3255, self.cert["proof"]["threshold"])

    @skipUnless(shutil.which("cc"), "Needs a local C99 compiler")
    def test_host_outputs(self):
        meta, a = code_header(*self.args)
        fn, b = header(self.pilot, self.cert)
        source = (
            a
            + b
            + f"""
int main(void) {{
    uint32_t full[4]={{2,3,4,5}}, pair[2]={{2,5}};
    int32_t all[4]={{3345,3329,3317,3300}}, two[2]={{3345,3300}};
    if ({meta["function"]}(4029570,3352580,full,all,4)!=2) return 1;
    if ({fn}(4029570,3352580,pair,two,2)!=1) return 2;
    return 0;
}}
""".encode()
        )
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "check.c").write_bytes(source)
            subprocess.run(
                ["cc", "-O2", "-std=c99", "-Werror", "check.c", "-o", "review"],
                cwd=tmp,
                check=True,
                timeout=120,
            )
            subprocess.run([path / "review"], cwd=tmp, check=True, timeout=30)
