"""Independent standard-library checker. The accelerator and simulator are never imported."""

from __future__ import annotations

import argparse
import json
import sys

from . import cover
from .io import Q, encode, fields, items, plain, q, read, require, sha
from .model import build, program
from .proof import point, replay

FORMAT = "fork.certificate/1"
NAMES = ("design", "claim", "evidence", "budget")


def display(x, *, up=False, digits=8):
    """Decimal outward rounding, avoiding a binary float conversion."""
    if x is None:
        return None
    a = q(x) if not isinstance(x, Q) else x
    n = (a * 10**digits).__ceil__() if up else (a * 10**digits).__floor__()
    m, r = divmod(abs(n), 10**digits)
    return ("-" if n < 0 else "") + str(m) + ("." + str(r).zfill(digits)).rstrip("0").rstrip(".")


def scenario(m, atoms):
    v = m.validate(atoms)
    return dict(
        value=[display(m.value(v)), display(m.value(v), up=True)],
        network=atoms,
        channels={k: display(y) for k, y in zip(m.channels, v, strict=True)},
    )


def facts(m, proofs):
    """Distinguish universal conclusions from the existence of bad realizations."""
    fields(proofs, ("prefix", "max", "min", "portfolio"))
    results = []
    require(
        len(items(proofs["prefix"], 32, allow_empty=True)) == len(m.stages) - 1,
        "Missing mechanism checks",
    )
    for stage, e in zip(m.stages[:-1], proofs["prefix"], strict=True):
        small = m.stage(stage)
        low, _, empty = replay(program(small, "feasible"), e)
        results.append(
            {
                "stage": stage,
                "status": "rejected" if empty else "compatible" if low is not None else "unknown",
            }
        )
    upper_point, upper, empty = replay(program(m, "max"), proofs["max"])
    lower_point, neg, empty_other = replay(program(m, "min"), proofs["min"])
    feasible = upper_point is not None or lower_point is not None
    lower = -neg if neg is not None else None
    assumptions = list(m.assumptions)
    if empty or empty_other:
        require(not feasible, "Contradictory certificates")
        mode = "inconsistent"
    elif feasible and upper is not None and upper <= m.limit:
        mode = "verified"
    elif feasible and lower is not None and lower > m.limit:
        mode = "falsified"
    elif upper_point is not None and upper_point > m.limit:
        mode = (
            "ambiguous" if lower_point is not None and -lower_point <= m.limit else "counterexample"
        )
    else:
        mode = "unresolved"
    results.append(
        {
            "stage": m.stages[-1],
            "status": "compatible"
            if feasible
            else "rejected"
            if mode == "inconsistent"
            else "unknown",
        }
    )
    worlds = {}
    for k, name in (("min", "best"), ("max", "worst")):
        if "witness" in proofs[k]:
            worlds[name] = scenario(m, proofs[k]["witness"][0])
    note = {
        "verified": "All admissible responses meet the limit. Existence checked.",
        "falsified": "All admissible responses violate the limit. Existence checked.",
        "inconsistent": "No admissible response fits the evidence. Review the setup and expand the mechanism envelope.",
        "ambiguous": "Passing and failing networks both fit. The physical outcome remains unknown.",
        "counterexample": "A failing network fits. No universal conclusion about the physical unit.",
        "unresolved": "No complete logical decision. A work limit or a boundary can leave a gap.",
    }
    gaps = {}
    if upper_point is not None and upper is not None:
        gaps["max"] = display(upper - upper_point, up=True)
    if lower_point is not None and neg is not None:
        gaps["min"] = display(neg - lower_point, up=True)
    plan = portfolio(m, proofs["portfolio"], mode)
    return plain(
        dict(
            status=mode,
            meaning=note[mode],
            design=m.design_id,
            condition=m.condition,
            source=m.source,
            scope="Conditional on the full submitted envelope, declared errors and common operating condition. No hardware authorization.",
            assumptions=assumptions,
            mechanisms=results,
            claim=dict(
                relation="<=",
                limit=str(m.limit),
                unit=m.unit,
                outer=[display(lower), display(upper, up=True)],
                gap_upper=gaps,
            ),
            witnesses=worlds,
            plan=plan,
        )
    )


def portfolio(m, doc, status):
    fields(doc, ("opponents", "selected", "separation"))
    selected = items(doc["selected"], 32, allow_empty=True)
    require(selected == sorted(set(selected)), "Expected a canonical test set")
    chosen = [m.action(k) for k in selected]
    combined = sum(a.cost for a in chosen)
    pairs = []
    objective = program(m, "pair")
    for w in items(doc["opponents"], 512, allow_empty=True):
        diff = point(objective, w)
        require(diff > m.resolution, "Pair does not exceed the resolution")
        pairs.append(tuple(m.predictions(x) for x in w))
    edges = tuple(cover.cut(pair, m.allowed) for pair in pairs)
    lower = cover.minimum(edges, m.allowed)
    alb, adapt, transcript = cover.strongest_transcript(m, pairs)
    proved = doc["separation"] is not None
    worst = None
    if proved:
        _, worst, empty = replay(program(m, "pair", selected), doc["separation"])
        require(
            empty or (worst is not None and worst <= m.resolution),
            "Chosen batch could leave a material crossing",
        )
        require(lower is not None and combined == lower[0], "Cheapest fixed cost not proved")
    else:
        require(not chosen, "No unproved proposal may be issued")
    armed = status in ("ambiguous", "counterexample", "unresolved")
    if not armed:
        require(not pairs and not proved, "Do not buy tests for a settled or inconsistent case")
        decision = "not_requested"
    elif lower is None:
        decision = "indistinguishable"
    elif lower[0] > m.budget:
        decision = "over_budget"
    elif proved:
        decision = "request" if chosen else "within_resolution"
    else:
        decision = "search_incomplete"
    notice = {
        "not_requested": "Read the claim status first.",
        "indistinguishable": "A material crossing has overlapping reports under every permitted test.",
        "over_budget": "The fixed-batch lower bound exceeds the remaining budget. Check the separate adaptive bound.",
        "within_resolution": "Even a crossing of the limit is already within the requested resolution. The claim may remain undecided.",
        "request": "Cheapest certified fixed batch. Run the proposed first test, ingest it and recheck before continuing.",
        "search_incomplete": "A numerical or search limit prevents certification. No minimum is claimed.",
    }
    request = None
    if decision == "request":
        require(bool(pairs), "Cannot justify a positive intervention without an opponent")
        act = cover.first(selected, pairs, m.allowed)
        bits = cover.gain(pairs[0], act)
        request = dict(
            action=act.key,
            cost=act.cost,
            channels={m.channels[i]: str(e) for i, e in act.errors},
            authorization=act.reason,
            information_bits=display(bits),
            expected_binary_error_reduction=display(
                bits / 2 if m.value(pairs[0][1]) > m.limit else Q(0)
            ),
            prior="Equal mass on the first two opposing witnesses, uniform independent readout errors. The hard bound uses no prior.",
        )
    return dict(
        status=decision,
        reason=notice[decision],
        resolution=str(m.resolution),
        interpretation="Upper bound on the width of any remaining interval crossing the limit, not a promise of a binary answer.",
        remaining=m.budget,
        spent=m.spent,
        cost_unit=m.price_unit,
        fixed_minimum=combined if proved else None,
        fixed_lower=lower[0] if lower is not None else "infinite",
        adaptive_lower=alb[0] if alb is not None else "infinite",
        adaptive_minimum=bool(proved and alb and alb[0] == combined),
        batch=selected,
        request=request,
        upper_crossing_width=display(worst, up=True),
        fixed_cuts=[sorted(c) for c in edges],
        adaptive_cuts=[sorted(c) for c in adapt],
        adversarial_reports={k: [display(x) for x in v] for k, v in transcript.items()},
        report_precision="Display values are rounded. Exact reports and overlaps are recomputed from witnesses.",
        excluded={
            a.key: a.reason if not a.permit else "Already observed"
            for a in m.menu
            if a not in m.allowed
        },
    )


def check(bundle, **pins):
    fields(bundle, ("format", "inputs", "input_sha256", "proof", "result", "certificate_sha256"))
    require(bundle["format"] == FORMAT, "Wrong certificate format")
    data = bundle["inputs"]
    fields(data, NAMES)
    require(sha(data) == bundle["input_sha256"], "Input digest mismatch")
    require(
        sha({k: v for k, v in bundle.items() if k != "certificate_sha256"})
        == bundle["certificate_sha256"],
        "Changed receipt",
    )
    require(set(pins) <= set(NAMES), "Unsupported input pin")
    for k, val in pins.items():
        require(encode(val) == encode(data[k]), f"Different {k} than the one you supplied")
    model = build(**data)
    verified = facts(model, bundle["proof"])
    require(
        encode(verified) == encode(bundle["result"]), "Decision, witness or cost does not replay"
    )
    return verified


def seal(data, proofs):
    raw = plain(data)
    doc = dict(
        format=FORMAT,
        inputs=raw,
        input_sha256=sha(raw),
        proof=plain(proofs),
        result=facts(build(**raw), proofs),
    )
    doc["certificate_sha256"] = sha(doc)
    return doc


def main():
    p = argparse.ArgumentParser(prog="fork-check", description=__doc__)
    p.add_argument("file")
    for name in NAMES:
        p.add_argument("--" + name)
    a = p.parse_args()
    try:
        pins = {key: read(getattr(a, key)) for key in NAMES if getattr(a, key)}
        bundle = read(a.file)
        result = check(bundle, **pins)
        print(
            json.dumps(
                dict(
                    check="accepted",
                    pins=sorted(pins),
                    id=bundle["certificate_sha256"],
                    status=result["status"],
                    plan=result["plan"]["status"],
                )
            )
        )
    except (
        KeyError,
        TypeError,
        ValueError,
        ArithmeticError,
        IndexError,
        OSError,
        RecursionError,
    ) as e:
        print("Rejected:", e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
