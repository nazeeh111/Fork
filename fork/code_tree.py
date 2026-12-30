"""Resolve a remaining one-clock ADC gap by a proof over integer transcripts.

A relaxation leaf is certified by ordinary continuum dual prices. A split
checks both integer children. A discovered common code path is a constructive
lower bound, with no need to finish an infeasibility proof on other paths.
"""

from __future__ import annotations

from math import lcm
from types import SimpleNamespace

from .adc import check_digital, feasible_codes, from_pair, integers, quantized
from .fixed import MAX, literal
from .io import Q, encode, fields, items, natural, plain, q, require, sha
from .proof import bound
from .step import Step

FORMAT = "fork.code-tree/1"


def leaf(c, step, quantum, ranges, cert):
    """Derive an exact integer score for this box from its infeasibility proof."""
    p = quantized(c, step, quantum, ranges)
    bound(p, cert, empty=True)
    prices = tuple(map(q, cert["prices"]))
    a, b = [q(x) * c.h for x in cert["caps"]]
    for i in range(3):
        a += p.rhs[i] * prices[i]
        b += p.rhs[i + 3] * prices[i + 3]
    suffix = 6 + 2 * (step - 1)
    for j in range(suffix, len(prices)):
        value = prices[j] * p.rhs[j]
        if (j - suffix) % 4 < 2:
            a += value
        else:
            b += value
    weights = tuple(x - y for x, y in zip(prices[6:suffix:2], prices[7:suffix:2], strict=True))
    err = (q(c.spec["pilot_error_mv"]) + quantum / 2) * sum(map(abs, weights))
    scale = lcm(*(x.denominator for x in weights))
    offset = c.rest * sum(weights)
    lo = ((a + err - offset) * scale / quantum).__floor__()
    hi = ((-b - err - offset) * scale / quantum).__ceil__()
    w = [int(x * scale) for x in weights]
    require(-MAX <= lo < hi <= MAX, "Filter must fit signed integers")
    return dict(weights=w, pass_max=lo, fail_min=hi)


def base(spec, source, adc, raw, quantum_uv, full_scale_uv):
    r = check_digital(spec, source, adc, raw, quantum_uv=quantum_uv, full_scale_uv=full_scale_uv)
    tick = r["earliest_tick_lower"]
    require(r["by_tick"] == tick + 1, "Expected a single-tick gap")
    return Step(spec), tick, Q(quantum_uv, 1000), full_scale_uv // quantum_uv


def solve(spec, source, adc, raw, *, quantum_uv=1000, full_scale_uv=5_000_000, max_nodes=512):
    from .search import Oracle

    c, tick, quantum, top = base(spec, source, adc, raw, quantum_uv, full_scale_uv)
    require(natural(max_nodes) <= 2048, "Code tree budget exceeded")
    seen = 0
    barrier = None
    witness = None

    def walk(box, depth):
        nonlocal seen, witness, barrier
        if seen >= max_nodes or depth >= 80:
            return None
        seen += 1
        p = quantized(c, tick, quantum, box)
        r = Oracle(SimpleNamespace(groups=p.groups), grid=42, steps=16).solve(p, feasibility=True)
        if "empty" in r:
            return {"empty": r["empty"]}
        if "witness" not in r:
            return None
        knots = from_pair(p, r["witness"])
        if depth == 0:
            barrier = r["witness"]
        choices = feasible_codes(c, quantum, top, knots)
        split = next(((j, b) for j, (a, b) in enumerate(choices, 2) if a > b), None)
        if split is None:
            witness = dict(codes=integers(choices), networks=r["witness"])
            return None
        j, cut = split
        low, high = box.get(j, (0, top))
        if not low <= cut < high:
            return None
        left = walk({**box, j: (low, cut)}, depth + 1)
        if witness is not None:
            return None
        right = walk({**box, j: (cut + 1, high)}, depth + 1)
        if left is None or right is None:
            return None
        return dict(tick=j, cut=cut, left=left, right=right)

    proof = dict(tree=walk({}, 0), obstruction=witness, relaxed=barrier)
    outcome = replay(c, tick, quantum, top, proof)
    return dict(format=FORMAT, parent=sha(adc), proof=proof, result=outcome)


def replay(c, tick, quantum, top, proof):
    fields(proof, ("tree", "obstruction", "relaxed"))

    def separation(w):
        return from_pair(quantized(c, tick, quantum), w)

    count = 0

    def verify_tree(node, ranges, depth):
        nonlocal count
        count += 1
        require(count <= 2048 and depth < 80 and isinstance(node, dict), "Invalid code tree")
        if "empty" in node:
            fields(node, ("empty",))
            k = leaf(c, tick, quantum, ranges, node["empty"])
            require(sum(map(abs, k["weights"])) * top <= MAX, "Possible signed overflow")
            return k
        fields(node, ("tick", "cut", "left", "right"))
        j = natural(node["tick"])
        cut = natural(node["cut"], zero=True)
        a, b = ranges.get(j, (0, top))
        require(2 <= j <= tick and a <= cut < b, "Missing integer branch")
        left = verify_tree(node["left"], {**ranges, j: (a, cut)}, depth + 1)
        right = verify_tree(node["right"], {**ranges, j: (cut + 1, b)}, depth + 1)
        return dict(tick=j, cut=cut, left=left, right=right)

    if proof["relaxed"] is not None:
        knots = separation(proof["relaxed"])
        eps = q(c.spec["pilot_error_mv"]) + quantum / 2
        require(
            all(
                max(Q(0), c.rest - lo - eps) <= min(top * quantum, c.rest - hi + eps)
                for lo, hi in knots
            ),
            "Relaxed report out of range",
        )
    status = "incomplete"
    clock = None
    program = None
    if proof["tree"] is not None:
        require(proof["obstruction"] is None, "Cannot assert two answers")
        program = verify_tree(proof["tree"], {}, 0)
        status = "separated"
        clock = tick
    elif proof["obstruction"] is not None:
        obj = proof["obstruction"]
        fields(obj, ("codes", "networks"))
        spans = feasible_codes(c, quantum, top, separation(obj["networks"]))
        vals = items(obj["codes"], 32)
        require(
            len(vals) == len(spans)
            and all(type(v) is int and a <= v <= b for v, (a, b) in zip(vals, spans, strict=True)),
            "Different digital ambiguity",
        )
        status = "obstructed"
        clock = tick + 1
    return plain(
        dict(
            status=status,
            earliest_tick=clock,
            relaxation_overlap=proof["relaxed"] is not None,
            nodes=count,
            program=program,
            quantum_uv=quantum * 1000,
            max_code=top,
            scope="First admissible tick for separating the two margins using the given quantizer and all prior codes. The question and original deadline proof stay pinned.",
        )
    )


def check_tree(spec, source, adc, raw, doc, *, quantum_uv=1000, full_scale_uv=5_000_000):
    c, tick, unit, top = base(spec, source, adc, raw, quantum_uv, full_scale_uv)
    fields(doc, ("format", "parent", "proof", "result"))
    require(doc["format"] == FORMAT and doc["parent"] == sha(adc), "Different ADC case")
    r = replay(c, tick, unit, top, doc["proof"])
    require(encode(r) == encode(doc["result"]), "Code-tree result altered")
    return r


def code_header(spec, source, adc, raw, doc, *, quantum_uv=1000, full_scale_uv=5_000_000):
    result = check_tree(
        spec, source, adc, raw, doc, quantum_uv=quantum_uv, full_scale_uv=full_scale_uv
    )
    require(result["status"] == "separated", "No earlier digital tree was proved")
    unit = adc["integer"]["contract"]["signals"]
    ticks = list(range(2, result["earliest_tick"] + 1))
    max_code = result["max_code"]
    fn = "fork_tree_" + sha(doc)[:16]
    lines = [
        f"/* Fork code tree. One tick = {spec['period_ms']} ms, one code = {quantum_uv} uV.",
        " * Bit 0 excludes the pass margin. Bit 1 excludes the failure margin.",
        " * Minus one means invalid input. No actuator access or safety verdict. */",
        f"#ifndef {fn.upper()}_H",
        f"#define {fn.upper()}_H",
        "#include <stddef.h>",
        "#include <stdint.h>",
        f"static inline int {fn}(int32_t reference_uv, int32_t pilot_uv,",
        "    const uint32_t *ticks, const int32_t *codes, size_t n) {",
        f"    if (!ticks || !codes || n != {len(ticks)}u) return -1;",
        f"    if (reference_uv != {unit['reference_uv']} || pilot_uv != {unit['pilot_uv']}) return -1;",
    ]
    for i, j in enumerate(ticks):
        lines.append(
            f"    if (ticks[{i}] != {j}u || codes[{i}] < 0 || codes[{i}] > {max_code}) return -1;"
        )

    def emit(node, indent):
        if "tick" in node:
            lines.append(indent + f"if (codes[{node['tick'] - 2}] <= {node['cut']}) {{")
            emit(node["left"], indent + "    ")
            lines.append(indent + "} else {")
            emit(node["right"], indent + "    ")
            lines.append(indent + "}")
        else:
            lines.append(indent + "int64_t score = 0;")
            for i, w in enumerate(node["weights"]):
                if w:
                    lines.append(indent + f"score -= {literal(w)} * (int64_t)codes[{i}];")
            lines.append(indent + f"return (score > {literal(node['pass_max'])} ? 1 : 0)")
            lines.append(indent + f"     | (score < {literal(node['fail_min'])} ? 2 : 0);")

    emit(result["program"], "    ")
    lines.extend(["}", "#endif", ""])
    meta = dict(
        function=fn, contract=dict(signals=dict(unit, ticks=ticks), kernel=dict(max_code=max_code))
    )
    return meta, "\n".join(lines).encode()
