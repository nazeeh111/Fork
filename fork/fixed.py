"""Checked fixed-point implementation of a clocked margin separator.

The generated function is a passive readout over existing samples. It has no
device or control interface. It returns exclusions, never authorization.
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from .clocked import check_clock
from .io import Q, encode, fields, items, natural, plain, q, read, require, sha, write

FORMAT = "fork.fixed/1"
SCOPE = "Post-pilot codes within half a step of the reported voltage. Reject clipping and clock drift outside the stated budget. Reference and pilot are fixed. Only margin exclusions."
MENU = (1000, 500, 200, 100, 50, 20, 10, 5, 2, 1)
MAX = (1 << 63) - 1


def setup(spec, clock):
    filt = check_clock(spec, clock)["filter"]
    require(filt is not None, "A clocked filter proof is required")
    inputs = [q(spec[k]) * 1000 for k in ("rest_mv", "pilot_mv")]
    require(
        all(z.denominator == 1 and 0 <= z < (1 << 31) for z in inputs),
        "Use reference and pilot values representable in whole nonnegative microvolts",
    )
    return filt, [int(z) for z in inputs]


def generate(filt, inputs, quantum, full_scale):
    """Try the smallest coefficient precision in a specific dyadic family."""
    n = natural(quantum)
    require(
        n <= full_scale and natural(full_scale) < (1 << 31) and full_scale % n == 0,
        "Use a positive, representable integral number of ADC steps",
    )
    require(max(inputs) <= full_scale, "Pilot or reference outside instrument range")
    count = full_scale // n
    w = [q(a["weight"]) for a in filt["samples"]]
    center = inputs[0] * sum(w)
    err = n * sum(map(abs, w)) / 2
    for bits in range(31):
        B = 1 << bits
        a = [round(t * B) for t in w]
        if not all(a) or sum(map(abs, a)) * count > MAX:
            continue
        d = [Q(u, B) - v for u, v in zip(a, w, strict=True)]
        lower = center - err + full_scale * sum(min(0, k) for k in d)
        upper = center + err + full_scale * sum(max(0, k) for k in d)
        limit = ((1000 * q(filt["pass_upper_mv"]) - lower) * B / n).__floor__()
        failure = ((1000 * q(filt["fail_lower_mv"]) - upper) * B / n).__ceil__()
        if -MAX <= limit < failure <= MAX:
            return dict(
                quantum_uv=n,
                max_code=count,
                bits=bits,
                weights=a,
                pass_max=limit,
                fail_min=failure,
                maximum_absolute_accumulator=sum(map(abs, a)) * count,
            )
    return None


def verify_kernel(spec, clock, kernel, full_scale):
    """Check implications at the first forbidden integer on each side.

    Does not trust a rounding policy, optimizer result or floating evaluation.
    Thresholds are for S = minus the signed sum of integer codes.
    """
    filt, inputs = setup(spec, clock)
    fields(
        kernel,
        (
            "quantum_uv",
            "max_code",
            "bits",
            "weights",
            "pass_max",
            "fail_min",
            "maximum_absolute_accumulator",
        ),
    )
    b = natural(kernel["bits"], zero=True)
    step = natural(kernel["quantum_uv"])
    top = natural(kernel["max_code"])
    require(
        b <= 30 and top * step == natural(full_scale) < (1 << 31) and max(inputs) <= full_scale,
        "Invalid input range",
    )
    a = items(kernel["weights"], 32)
    w = [q(s["weight"]) for s in filt["samples"]]
    require(
        len(a) == len(w) and all(type(k) is int and 0 < abs(k) <= 2**30 for k in a),
        "Invalid coefficient",
    )
    bound = top * sum(map(abs, a))
    require(
        type(kernel["maximum_absolute_accumulator"]) is int
        and bound == kernel["maximum_absolute_accumulator"] <= MAX,
        "Possible signed accumulator overflow",
    )
    first, last = kernel["pass_max"], kernel["fail_min"]
    require(
        type(first) is type(last) is int and -MAX <= first < last <= MAX,
        "Overlapping integer decisions",
    )
    # For each sample extremize the discrepancy at the four corners of the
    # code and rounding rectangle. Permit either rounding result on a tie.
    low = high = Q(0)
    for r, i in zip(w, a, strict=True):
        corners = [
            r * (inputs[0] - step * code - e) + Q(i * step * code, 1 << b)
            for code in (0, top)
            for e in (Q(-step, 2), Q(step, 2))
        ]
        low += min(corners)
        high += max(corners)
    require(
        low + Q((first + 1) * step, 1 << b) > 1000 * q(filt["pass_upper_mv"]),
        "Integer test might exclude a clear pass",
    )
    require(
        high + Q((last - 1) * step, 1 << b) < 1000 * q(filt["fail_lower_mv"]),
        "Integer test might exclude a clear failure",
    )
    return dict(
        reference_uv=inputs[0], pilot_uv=inputs[1], ticks=[s["tick"] for s in filt["samples"]]
    )


def literal(value):
    return f"(-INT64_C({-value}))" if value < 0 else f"INT64_C({value})"


def header(identity, compiled):
    """Only certified integer literals and a digest enter this fixed source template."""
    key = sha(compiled)
    fn = "fork_filter_" + key[:16]
    k = compiled["kernel"]
    lines = [
        "/* Fork clock filter. Conditional margin exclusions only. No actuator access.",
        " * Contract " + key,
        f" * Tick period {compiled['period_ms']} ms. One code step = {k['quantum_uv']} uV.",
        " * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.",
        " * Three excludes both. Minus one means invalid data. No safety verdict. */",
        "#ifndef " + fn.upper() + "_H",
        "#define " + fn.upper() + "_H",
        "#include <stdint.h>",
        "#include <stddef.h>",
        "",
        f"static inline int {fn}(int32_t reference_uv, int32_t pilot_uv,",
        "    const uint32_t *ticks, const int32_t *codes, size_t n) {",
        f"    if (!ticks || !codes || n != {len(identity['ticks'])}u) return -1;",
        f"    if (reference_uv != {identity['reference_uv']} || pilot_uv != {identity['pilot_uv']}) return -1;",
        "    int64_t score = 0;",
    ]
    for i, (tick, a) in enumerate(zip(identity["ticks"], k["weights"], strict=True)):
        lines.extend(
            [
                f"    if (ticks[{i}] != {tick}u || codes[{i}] < 0 || codes[{i}] > {k['max_code']}) return -1;",
                f"    score -= {literal(a)} * (int64_t)codes[{i}];",
            ]
        )
    lines.extend(
        [
            f"    return (score > {literal(k['pass_max'])} ? 1 : 0)",
            f"         | (score < {literal(k['fail_min'])} ? 2 : 0);",
            "}",
            "#endif",
            "",
        ]
    )
    return fn, "\n".join(lines).encode("ascii")


def compile_clock(spec, clock, *, quantum_uv=None, full_scale_uv=5_000_000):
    filt, inputs = setup(spec, clock)
    candidates = (quantum_uv,) if quantum_uv is not None else MENU
    kernel = None
    for n in candidates:
        if quantum_uv is None and (n > full_scale_uv or full_scale_uv % n):
            continue
        kernel = generate(filt, inputs, n, full_scale_uv)
        if kernel:
            break
    require(kernel is not None, "Unresolved at this quantization. No integer filter issued.")
    signals = verify_kernel(spec, clock, kernel, full_scale_uv)
    contract = plain(
        dict(
            format=FORMAT,
            question=sha(spec),
            clock=sha(clock),
            period_ms=spec["period_ms"],
            full_scale_uv=full_scale_uv,
            kernel=kernel,
            signals=signals,
            scope=SCOPE,
        )
    )
    function, raw = header(signals, contract)
    return dict(contract=contract, function=function, header_sha256=sha256(raw).hexdigest()), raw


def check_fixed(spec, clock, doc, raw):
    fields(doc, ("contract", "function", "header_sha256"))
    c = doc["contract"]
    fields(
        c,
        ("format", "question", "clock", "period_ms", "full_scale_uv", "kernel", "signals", "scope"),
    )
    require(
        c["format"] == FORMAT
        and c["scope"] == SCOPE
        and c["question"] == sha(spec)
        and c["clock"] == sha(clock)
        and type(c["period_ms"]) is int
        and c["period_ms"] == spec["period_ms"],
        "Wrong fixed-point conditions",
    )
    identity = verify_kernel(spec, clock, c["kernel"], c["full_scale_uv"])
    require(encode(identity) == encode(c["signals"]), "Different timing or pilot")
    fn, expected = header(identity, c)
    require(
        doc["function"] == fn
        and raw == expected
        and sha256(raw).hexdigest() == doc["header_sha256"],
        "C implementation does not match certified arithmetic",
    )
    return c


def package(spec, clock, folder, *, create=False, quantum_uv=None, full_scale_uv=5_000_000):
    p = Path(folder)
    if create:
        doc, raw = compile_clock(spec, clock, quantum_uv=quantum_uv, full_scale_uv=full_scale_uv)
        write(p / "contract.json", doc)
        write(p / "filter.h", raw)
    doc = read(p / "contract.json")
    c = check_fixed(spec, clock, doc, (p / "filter.h").read_bytes())
    require(
        (quantum_uv is None or c["kernel"]["quantum_uv"] == quantum_uv)
        and c["full_scale_uv"] == full_scale_uv,
        "Instrument pin mismatch",
    )
    return doc
