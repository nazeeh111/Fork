"""Check short integer score inequalities against an entire relaxation cone.

Each facet is first bounded over all physical responses. Its value on the
sensor's alphabet is integral, permitting outward integer cuts and positive
combinations. A second proof uses explicit code words to rule out alternatives.
"""

from __future__ import annotations

from itertools import product
from math import gcd

from .fixed import MAX, literal
from .io import Q, encode, fields, items, natural, plain, q, require, sha
from .model import Group, Program, response
from .proof import bound
from .step import Step

FORMAT = "fork.integer-score/1"


def sensor(spec, ticks, quantum_uv, full_scale_uv):
    c = Step(spec)
    require(
        not c.trivial
        and natural(quantum_uv) <= natural(full_scale_uv) < 1 << 31
        and full_scale_uv % quantum_uv == 0,
        "Invalid instrument",
    )
    require(
        len(items(ticks, 12)) >= 1
        and ticks == sorted(set(ticks))
        and all(1 < natural(k) < c.n for k in ticks),
        "Invalid clock",
    )
    require(
        all(
            (q(spec[k]) * 1000).denominator == 1 and 0 <= q(spec[k]) * 1000 <= full_scale_uv
            for k in ("rest_mv", "pilot_mv")
        ),
        "Unrepresentable pilot",
    )
    keys = [1, *ticks, c.n]
    g = Group("relax", 0, c.h, Q(0), Q(1), tuple(((1,) * k, (1,)) for k in keys))
    unit = Q(quantum_uv, 1000)
    return c, g, unit, q(spec["pilot_error_mv"]) + unit / 2, full_scale_uv // quantum_uv


def row(v, n):
    require(
        len(items(v, n)) == n and all(type(x) is int and abs(x) <= 10**7 for x in v) and any(v),
        "Expected integer coefficients",
    )
    return v


def support(setup, w, sign):
    c, g, u, e, _ = setup
    n = len(g.kernels)
    row(w, n - 2)
    objective = (Q(0), *(-q(v) / u for v in w), Q(0))
    offset = (c.rest * sum(w) + e * sum(map(abs, w))) / u
    zero = (0,) * (n - 1)
    return Program(
        (g,),
        ((-1, *zero), (1, *zero), (*zero, sign)),
        (-c.l, c.h, c.p if sign == 1 else -c.f),
        objective,
        offset,
        n,
        1,
    )


def cuts(setup, proof, target, sign):
    total = [0] * len(target)
    right = 0
    facets = []
    for r in items(proof, 32):
        fields(r, ("vector", "proof", "multiple"))
        t = natural(r["multiple"])
        p = support(setup, r["vector"], sign)
        v = bound(p, r["proof"])
        b = v.__floor__()
        total = [x + t * y for x, y in zip(total, r["vector"], strict=True)]
        right += t * b
        facets.append(dict(vector=r["vector"], continuous=str(v), integer=b, multiple=t))
    nonzero = next(i for i, x in enumerate(target) if x)
    d = Q(-total[nonzero], sign * target[nonzero])
    require(
        d > 0 and all(x == -sign * d * y for x, y in zip(total, target, strict=True)),
        "Wrong combination",
    )
    return dict(
        facets=facets,
        obtained=total,
        combined_rhs=right,
        divisor=str(d),
        bound=int((right / d).__floor__()),
    )


def words(setup, records, sign):
    c, g, u, e, top = setup
    valid = []
    for item in items(records, 64):
        fields(item, ("codes", "network"))
        v = response((g,), len(g.kernels), item["network"])
        require(
            c.l <= v[0] <= c.h and (v[-1] <= c.p if sign == 1 else v[-1] >= c.f),
            "Not in the stated margin class",
        )
        code = items(item["codes"], 12)
        require(
            len(code) == len(v) - 2
            and all(
                type(a) is int and 0 <= a <= top and abs(c.rest - b - a * u) <= e
                for a, b in zip(code, v[1:-1], strict=True)
            ),
            "Impossible code sequence",
        )
        valid.append(code)
    return valid


def limits(v, passed, failed):
    def weighted(x):
        return sum(a * b for a, b in zip(v, x, strict=True))

    return max(map(weighted, failed)) + 1, min(map(weighted, passed))


def replay(spec, doc, *, quantum_uv, full_scale_uv):
    fields(
        doc,
        (
            "question",
            "ticks",
            "weights",
            "threshold",
            "pass_cuts",
            "fail_cuts",
            "pass_words",
            "fail_words",
        ),
    )
    require(doc["question"] == sha(spec), "Different pulse question")
    s = sensor(spec, doc["ticks"], quantum_uv, full_scale_uv)
    w = row(doc["weights"], len(doc["ticks"]))
    k = doc["threshold"]
    norm = sum(map(abs, w))
    require(type(k) is int and -MAX <= k <= MAX and norm * s[-1] <= MAX, "Unsafe accumulator width")
    a = cuts(s, doc["pass_cuts"], w, 1)
    b = cuts(s, doc["fail_cuts"], w, -1)
    require(b["bound"] < k <= -a["bound"], "Score is insufficient")
    passed = words(s, doc["pass_words"], 1)
    failed = words(s, doc["fail_words"], -1)
    low, high = limits(w, passed, failed)
    require(low <= k <= high, "Words disagree with the proof")
    checked = 0
    contenders = []
    if (2 * norm + 1) ** len(w) <= 200000:
        for z in product(range(-norm, norm + 1), repeat=len(w)):
            if 0 < sum(map(abs, z)) <= norm and gcd(*z) >= 1:
                checked += 1
                lft, rgt = limits(z, passed, failed)
                if lft <= rgt:
                    contenders.append([list(z), lft, rgt])
    return plain(
        dict(
            pass_constraint=a,
            fail_constraint=b,
            absolute_weight_sum=norm,
            challengers_tested=checked,
            unique_minimum=contenders == [[w, k, k]],
            quantum_uv=quantum_uv,
            max_code=s[-1],
            scope="Only the given sample indices and integer-affine scores. At or above threshold excludes the failure margin. Below excludes the pass margin. No zero-margin or actuation guarantee.",
        )
    )


def check_score(spec, certificate, *, quantum_uv=1000, full_scale_uv=5000000):
    fields(certificate, ("format", "proof", "result"))
    require(certificate["format"] == FORMAT, "Unknown score format")
    expected = replay(
        spec, certificate["proof"], quantum_uv=quantum_uv, full_scale_uv=full_scale_uv
    )
    require(encode(expected) == encode(certificate["result"]), "Score claims do not follow")
    return expected


def header(spec, certificate, *, quantum_uv=1000, full_scale_uv=5000000):
    r = check_score(spec, certificate, quantum_uv=quantum_uv, full_scale_uv=full_scale_uv)
    d = certificate["proof"]
    fn = "fork_score_" + sha(certificate)[:16]
    top = r["max_code"]
    ticks = d["ticks"]
    rest, pilot = (int(q(spec[name]) * 1000) for name in ("rest_mv", "pilot_mv"))
    text = [
        f"/* Fork grid score. Tick {spec['period_ms']} ms. Step {quantum_uv} uV.",
        " * 1 excludes the pass margin, 2 excludes the failure margin.",
        " * -1 means invalid data. Never use as a zero-margin release gate. */",
        "#ifndef " + fn.upper() + "_H",
        "#define " + fn.upper() + "_H",
        "#include <stdint.h>",
        "#include <stddef.h>",
        f"static inline int {fn}(int32_t reference_uv, int32_t pilot_uv,",
        "    const uint32_t *ticks, const int32_t *codes, size_t n) {",
        f"    if (!ticks || !codes || n != {len(ticks)}u) return -1;",
        f"    if (reference_uv != {rest} || pilot_uv != {pilot}) return -1;",
    ]
    for i, j in enumerate(ticks):
        text.append(
            f"    if (ticks[{i}] != {j}u || codes[{i}] < 0 || codes[{i}] > {top}) return -1;"
        )
    terms = " + ".join(
        f"{literal(v)} * (int64_t)codes[{j}]" for j, v in enumerate(d["weights"]) if v
    )
    text.extend(
        [
            f"    const int64_t score = {terms};",
            f"    return score >= {literal(d['threshold'])} ? 2 : 1;",
            "}",
            "#endif",
            "",
        ]
    )
    return fn, "\n".join(text).encode()
