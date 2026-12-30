"""Reproduce the four integer-geometry checks for the selected HPPC pilot."""

from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

from fork.adc import feasible_codes, from_pair
from fork.code_tree import check_tree
from fork.integer_score import FORMAT, check_score, header, replay, sensor, support
from fork.io import Q, plain, q, read, require, sha, write
from fork.model import dot
from fork.stream import problem

from .cases import ROOT

CASE = "tn10-p13"
R = ROOT / "results"
HOME = R / "short"
INSTRUMENT = dict(quantum_uv=1000, full_scale_uv=5_000_000)


def make(spec):
    x = sensor(spec, [2, 5], **INSTRUMENT)

    def cut(direction, side, dual, times=1):
        p = support(x, direction, side)
        prices = list(map(q, dual))
        return dict(
            vector=direction,
            multiple=times,
            proof=dict(prices=prices, caps=[0], upper=p.offset + dot(p.rhs, prices)),
        )

    def word(a, b, contact, mode, strength):
        return dict(codes=[a, b], network=[["relax", 0, contact], ["relax", mode, strength]])

    proof = plain(
        dict(
            question=sha(spec),
            ticks=[2, 5],
            weights=[-1, 2],
            threshold=3256,
            pass_cuts=[cut([1, -2], 1, ["0.3751", 0, "1.3751"])],
            fail_cuts=[cut([0, 1], -1, ["11/15", 0, "4/15"], 8), cut([-11, 14], -1, [0, 0, 3])],
            pass_words=[
                word(3332, 3294, "609.9", "0.5", "62.1"),
                word(3336, 3296, "624.251", "0.5672", "47.74"),
            ],
            fail_words=[word(3335, 3295, "655.57", 1, "16.83")],
        )
    )
    return dict(format=FORMAT, proof=proof, result=replay(spec, proof, **INSTRUMENT))


def exhaustive(fn, raw):
    code = (
        raw.decode()
        + f"""
#include <stdio.h>
int main(void) {{
    const uint32_t t[]={{2,5}};
    const int32_t invalid[]={{-1,3296}};
    if ({fn}(4029570,3352580,t,invalid,2)!=-1) return 9;
    unsigned int count=0;
    for (int i=0;i<=5000;++i) {{
        for(int k=0;k<=5000;++k) {{
            const int32_t x[]={{i,k}};
            /* Compare by the equivalent threshold on the second code. */
            int expected=k >= (3257+i)/2 ? 2 : 1;
            int got={fn}(4029570,3352580,t,x,2);
            if (got!=expected) return 1;
            count+=1;
        }}
    }}
    printf("%u",count);
    return 0;
}}
"""
    )
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "test.c").write_text(code)
        for opt in ("-O0", "-O2"):
            subprocess.run(
                ["cc", "-std=c99", opt, "-Werror", "-Wall", "-Wextra", "test.c", "-o", "test"],
                cwd=p,
                check=True,
                timeout=120,
            )
            out = subprocess.run(
                [p / "test"], cwd=p, capture_output=True, text=True, check=True, timeout=120
            )
            require(out.stdout == "25010001", "Incomplete grid")
            print("C99", opt, out.stdout, "code pairs", flush=True)


def run(folder=HOME, *, generate=False, native=False):
    case = read(R / "clock/plans" / (CASE + ".json"))
    source = case["clock"]
    spec = case["spec"]
    digital = read(R / "digital" / CASE / "receipt.json")
    initial = (R / "digital" / CASE / "filter.h").read_bytes()
    comparison = read(R / "code-tree" / CASE / "tree.json")
    r = check_tree(spec, source, digital, initial, comparison)
    require(r["relaxation_overlap"] and r["earliest_tick"] == 5, "Missing lattice benefit")
    # All ticks before 5 already share one integer transcript. With just tick
    # 5 available, the original single-observation obstruction also admits
    # a genuine common 1 mV code at the final sample.
    c = sensor(spec, [2, 5], **INSTRUMENT)[0]
    w = next(x["witness"] for x in source["proof"]["defeats"] if x["ticks"] == [5])
    values = from_pair(problem(c, 1, [5]), w)
    lo, hi = feasible_codes(c, Q(1), 5000, values)[0]
    require(
        lo <= 3290 <= hi and len(digital["lower"]["codes"]) == 3, "Missing fixed count lower bound"
    )
    cert = make(spec)
    result = check_score(spec, cert, **INSTRUMENT)
    require(result["unique_minimum"], "Not a unique smallest affine rule")
    fn, program = header(spec, cert)
    # Archive example, no outcome was used as a guard-class label.
    reading = read(R / "clock/readings.json")["rows"][CASE]["readings"]
    measured = read(R / "clock/score.json")["rows"][CASE]["mv"]
    a, b = [round(q(reading[str(t)])) for t in (2, 5)]
    score = 2 * b - a
    status = "failure_margin_excluded" if score >= 3256 else "pass_margin_excluded"
    example = dict(
        source=CASE,
        guard_mv=100,
        condition=spec["condition"],
        reading_mv=reading,
        rounded=[a, b],
        score=score,
        status=status,
        measured_endpoint_mv=measured,
        minimum_tick=5,
        minimum_fixed_reads=2,
        common_code_at_tick5=3290,
        all_pairs=5001**2,
        exact_claim=read(R / "clock/readings.json")["rows"][CASE]["status"],
    )
    for name, value in (
        ("spec.json", spec),
        ("certificate.json", cert),
        ("reading.json", example),
        ("filter.h", program),
    ):
        path = folder / name
        if generate:
            write(path, value)
        require(
            (path.read_bytes() if isinstance(value, bytes) else read(path)) == value,
            "Changed score artifact",
        )
    if native:
        exhaustive(fn, program)
    print("Integer margin rule", result["unique_minimum"], "score", score, "endpoint", measured)
    return example


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--generate", action="store_true")
    p.add_argument("--native", action="store_true")
    a = p.parse_args()
    run(generate=a.generate, native=a.native)
