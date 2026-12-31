"""Local operations for a design agent. No network, device or shell dispatch."""

from __future__ import annotations

from copy import deepcopy

from .check import check, display
from .engine import verify
from .io import fields, plain, q, require, sha, words
from .model import build, program
from .proof import replay


def request(receipt, *, passive=False):
    """Evidence request for a separate custodian, not an instrument program."""
    decision = check(receipt)
    plan = decision["plan"]
    require(type(passive) is bool, "Expected a boolean passive flag")
    req = plan["request"]
    if passive:
        from .openport import challenge

        view = challenge(receipt, materialize=False)["result"]
        cost = view.get("minimax", {})
        require(
            cost.get("status") == "available" and cost.get("batch"), "No affordable passive request"
        )
        model = build(**receipt["inputs"])
        first = model.action(cost["batch"][0])
        req = dict(
            action=first.key,
            cost=first.cost,
            authorization=first.reason,
            channels={model.channels[i]: str(e) for i, e in first.errors},
        )
    require(req is not None, "There is no certified affordable request")
    plant = receipt["inputs"]["design"]["plant"]
    data = dict(
        format="fork.request/1",
        parent=receipt["certificate_sha256"],
        source=decision["source"],
        condition=decision["condition"],
        action=req["action"],
        error=req["channels"],
        cost=req["cost"],
        unit=plan["cost_unit"],
        mode="proposal_only",
        review=req["authorization"],
    )
    if passive:
        data.update(
            basis="all_passive",
            batch=cost["batch"],
            total_cost=cost["minimum"],
            worst_crossing_width=cost["width"],
            resolution=plan["resolution"],
            reason="This is the first test in a worst-case optimal width guarantee after dropping all source mechanism caps. It may leave the exact threshold undecided.",
        )
    if plant["kind"] == "impedance":
        data.update(
            frequencies_hz={k: plant["tones_hz"][k.rsplit(".", 1)[0]] for k in req["channels"]},
            convention="mOhm, imaginary part with exp(+jwt), no sign flip",
        )
    return plain(data)


def validate_observation(req, obs):
    fields(
        obs,
        ("format", "parent", "action", "source", "condition", "reference", "values", "acceptance"),
    )
    require(obs["format"] == "fork.observation/1", "Wrong response format")
    for k in ("parent", "condition", "source", "action"):
        require(obs[k] == req[k], f"Request mismatch on {k}")
    values = obs["values"]
    require(
        type(values) is dict and set(values) == set(req["error"]),
        "Provide all and only requested channels",
    )
    for v in values.values():
        q(v)
    ref = words(obs["reference"])
    if obs["source"] == "permissioned":
        from .ingest import attestation

        attestation(obs["acceptance"])
        return dict(action=req["action"], values=values, reference=ref, approval=obs["acceptance"])
    else:
        require(obs["acceptance"] is None, "No grant for an offline replay")
    return dict(action=req["action"], values=values, reference=ref)


def next_inputs(receipt, obs, *, passive=False):
    """One immutable step. Keep the authorization and raw record with the custodian."""
    req = request(receipt, passive=passive)
    data = deepcopy(receipt["inputs"])
    evidence = data["evidence"]
    trial = validate_observation(req, obs)
    trial["reference"] = f"{trial['reference'][:200]} | {sha(obs)}"
    evidence["trials"].append(trial)
    return data


def update(receipt, obs, *, passive=False, **options):
    data = next_inputs(receipt, obs, passive=passive)
    doc = verify(**data, **options)
    check(doc, **data)
    return doc


def check_step(parent, observation, child, *, passive=False):
    """Check the complete transition, including the charge, without solving."""
    return check(child, **next_inputs(parent, observation, passive=passive))


def revision(receipt):
    """Sufficient derating and obstruction for a proportional RMS envelope, in basis points."""
    result = check(receipt)
    data = receipt["inputs"]
    m = build(**data)
    require(data["claim"]["kind"] == "loss" and m.limit > 0, "Expected an RMS loss limit")
    lo, hi, empty = replay(program(m, "max"), receipt["proof"]["max"])
    require(
        not empty and lo is not None and hi is not None,
        "Need a feasible witness and verified upper bound",
    )

    def safe_bound(v):
        if v <= m.limit:
            return 10000
        a, b = 0, 10000
        while a + 1 < b:
            mid = (a + b) // 2
            if v * mid**2 <= m.limit * 10000**2:
                a = mid
            else:
                b = mid
        return a

    safe = safe_bound(hi)
    possible = safe_bound(lo)
    design = deepcopy(data["design"])
    plant = design["plant"]
    plant["load_rms_A"] = {k: str(q(a) * safe / 10000) for k, a in plant["load_rms_A"].items()}
    return dict(
        format="fork.revision/1",
        parent=receipt["certificate_sha256"],
        basis_points=safe,
        upper_basis_points=possible,
        largest_proved=safe == possible,
        certified_loss_ceiling_mW=display(hi * safe**2 / 10000**2, up=True),
        original_status=result["status"],
        design=design,
        qualification="Applies only if changing current preserves the one-port and its operating condition. Check throughput and every other constraint separately.",
    )


def dispatch(message):
    """Small, side-effect-free line protocol for engineering agents."""
    fields(message, ("op", "args"))
    args = message["args"]
    require(isinstance(args, dict), "Expected named arguments")
    operation = message["op"]
    if operation == "history-models":
        from . import history_models

        fields(
            args,
            ("spec", "ask", "base", "setup", "decision"),
            ("menu", "report", "returns", "prior"),
        )
        return history_models(**args)
    if operation in ("revisit", "revisit-check"):
        from . import check_revisit, revisit

        names = ("spec", "ask", "base", "fixture")
        extra = ("menu", "report", "prior", "returns")
        if operation == "revisit":
            fields(args, names, (*extra, "previous"))
            return revisit(**args)
        fields(args, (*names, "document"), extra)
        return check_revisit(**args)
    if operation in ("carryover", "carryover-check"):
        from .carryover import check as check_carryover

        names = ("spec", "ask", "base", "probes")
        extra = ("menu", "report", "returns")
        if operation == "carryover":
            from .carryover_search import run as verify_carryover

            fields(args, names, (*extra, "previous"))
            return verify_carryover(**args)
        fields(args, (*names, "document"), extra)
        return check_carryover(**args)
    if operation in ("tradeoffs", "tradeoffs-check"):
        from . import tradeoffs

        names = ("spec", "ask", "menu")
        if operation == "tradeoffs":
            fields(args, names)
            return tradeoffs.run(**args)
        fields(args, (*names, "document"))
        return tradeoffs.check(**args)
    if operation in ("qualify", "qualify-check"):
        from . import check_qualification as verify_qualification
        from . import qualify as qualify_load

        if operation == "qualify":
            fields(args, ("spec", "ask"), ("menu", "report", "previous"))
            return qualify_load(**args)
        fields(
            args,
            ("spec", "ask", "document"),
            (
                "menu",
                "report",
            ),
        )
        return verify_qualification(**args)
    if operation in ("calibrate", "calibrate-check", "calibrate-read", "calibrate-attack"):
        from .calibration import check as calibrate_check
        from .calibration import observe, opponent
        from .calibration_search import propose as calibrate

        keys = ("spec", "certificate", "ask")
        recipe = {
            "calibrate": (calibrate, keys),
            "calibrate-check": (calibrate_check, (*keys, "document")),
            "calibrate-read": (observe, (*keys, "document", "report")),
            "calibrate-attack": (opponent, (*keys, "document", "command_ma")),
        }
        fn, expected = recipe[operation]
        fields(args, expected)
        return fn(**args)
    if operation in (
        "trace",
        "trace-check",
        "trace-update",
        "trace-update-check",
        "retime",
        "retime-check",
    ):
        from .trace_flow import dispatch as dispatch_trace

        return dispatch_trace(operation, args)
    if operation in ("work-attack", "work-attack-check"):
        from .work_attack import attack
        from .work_attack import verify as verify_attack

        keys = ("spec", "certificate", "attempt")
        if operation == "work-attack":
            fields(args, keys)
            return attack(**args)
        fields(args, (*keys, "document"))
        return verify_attack(**args)
    if operation in ("work-stress", "work-stress-check"):
        from .work_stress import check as check_stress_work
        from .work_stress import stress

        keys = ("spec", "certificate", "record", "answer", "slope")
        if operation == "work-stress":
            fields(args, keys)
            return stress(**args)
        fields(args, (*keys, "document"))
        return check_stress_work(**args)
    if operation in ("work", "work-check", "work-read", "work-read-check"):
        from .work_check import check as work_check
        from .work_check import check_readout
        from .work_design import plan as work_plan
        from .work_design import readout

        if operation == "work":
            fields(args, ("spec",), ("example",))
            return work_plan(**args)
        if operation == "work-check":
            fields(args, ("spec", "certificate"))
            return work_check(**args)
        if operation == "work-read":
            fields(args, ("spec", "certificate", "record"), ("port",))
            return readout(**args)
        fields(args, ("spec", "certificate", "record", "answer"))
        return check_readout(**args)
    if operation in (
        "shape",
        "shape-check",
        "shape-advice",
        "shape-update",
        "shape-update-check",
        "instruments",
        "instruments-check",
        "instruments-read",
    ):
        from .instrument_check import check as instrument_check
        from .instruments import interpret
        from .instruments import plan as price_menu
        from .observation import advance, advise, verify_update
        from .shape import solve
        from .shape_check import check as shape_check

        fn, keys = {
            "shape": (solve, ("spec",)),
            "shape-check": (shape_check, ("spec", "certificate")),
            "shape-advice": (advise, ("spec", "prior")),
            "shape-update": (advance, ("spec", "certificate", "sample")),
            "shape-update-check": (verify_update, ("spec", "certificate", "sample", "child")),
            "instruments": (price_menu, ("spec", "menu")),
            "instruments-check": (instrument_check, ("spec", "menu", "certificate")),
            "instruments-read": (interpret, ("spec", "menu", "certificate", "reports")),
        }[operation]
        fields(args, keys)
        return fn(*(args[k] for k in keys))
    if operation in ("pulse-plan", "pulse-plan-check", "pulse", "pulse-check"):
        from .pulse import endpoint, plan
        from .step import check_endpoint, check_plan

        if operation == "pulse-plan":
            fields(args, ("spec",))
            return plan(**args)
        if operation == "pulse-plan-check":
            fields(args, ("spec", "document"))
            return check_plan(**args)
        if operation == "pulse":
            fields(args, ("spec",), ("sample",))
            return endpoint(**args)
        fields(args, ("spec", "receipt"), ("sample",))
        return check_endpoint(**args)
    if operation in ("pulse-decide", "pulse-decide-check"):
        from .obligations import choose
        from .obligations import verify as check_decision

        if operation == "pulse-decide":
            fields(args, ("spec",))
            return choose(**args)
        fields(args, ("spec", "document"))
        return check_decision(**args)
    if operation in (
        "monitor",
        "monitor-check",
        "monitor-read",
        "clock",
        "clock-check",
        "clock-monitor",
    ):
        from .clocked import check_clock, plan_clock
        from .stream import check_stream, evaluate
        from .watch import monitor

        if operation == "monitor":
            fields(args, ("spec",), ("scale",))
            return monitor(**args)
        if operation == "monitor-read":
            fields(args, ("spec", "doc", "stream"))
            return evaluate(**args)
        if operation == "clock":
            fields(args, ("spec", "stream"))
            return plan_clock(**args)
        fields(args, ("spec", "doc"))
        if operation == "clock-monitor":
            from .clocked import as_monitor

            return as_monitor(args["spec"], args["doc"])
        return (check_clock if operation == "clock-check" else check_stream)(**args)
    if operation in ("compile", "compile-check"):
        from .fixed import check_fixed, compile_clock

        if operation == "compile":
            fields(args, ("spec", "clock"), ("quantum_uv", "full_scale_uv"))
            doc, raw = compile_clock(**args)
            return dict(document=doc, header=raw.decode("ascii"))
        fields(args, ("spec", "clock", "document", "header"))
        require(isinstance(args["header"], str), "Expected C header text")
        return check_fixed(args["spec"], args["clock"], args["document"], args["header"].encode())
    if operation in ("quantize", "quantize-check"):
        from .replan import generate, validate

        options = ("quantum_uv", "full_scale_uv")
        if operation == "quantize":
            fields(args, ("spec", "clock"), options)
            return generate(**args)
        fields(args, ("spec", "clock", "bundle"), options)
        return validate(**args)
    if operation == "score-check":
        from .integer_score import check_score

        fields(args, ("spec", "certificate"), ("quantum_uv", "full_scale_uv"))
        return check_score(**args)
    if operation == "verify":
        fields(args, ("design", "claim", "evidence", "budget"), ("support", "random_state"))
        return verify(**args)
    if operation == "check":
        fields(args, ("receipt",), ("design", "claim", "evidence", "budget"))
        return check(args["receipt"], **{k: v for k, v in args.items() if k != "receipt"})
    if operation in ("expand", "expand-check"):
        from .expand import expand, replay

        if operation == "expand":
            fields(args, ("receipt", "radius"))
            return expand(**args)
        fields(args, ("receipt", "radius", "child"))
        return replay(**args)
    if operation == "request":
        fields(args, ("receipt",), ("passive",))
        return request(**args)
    if operation == "revise":
        fields(args, ("receipt",))
        return revision(args["receipt"])
    if operation in ("boundary", "boundary-check"):
        from .openport import challenge, verify_challenge

        if operation == "boundary":
            fields(args, ("receipt",), ("materialize",))
            return challenge(**args)
        fields(args, ("receipt", "artifact"))
        return verify_challenge(**args)
    if operation == "compile-price":
        from .contact import compile_price

        fields(args, ("receipt", "radius"))
        return compile_price(**args)
    if operation in ("frontier", "frontier-check"):
        from .frontier import check_frontier, frontier

        if operation == "frontier":
            fields(args, ("receipt",), ("radius",))
            return frontier(**args)
        fields(args, ("receipt", "artifact"), ("radius",))
        return check_frontier(**args)
    if operation == "capture":
        from .ingest import ingest

        fields(args, ("design", "spec", "sweep"))
        require(isinstance(args["sweep"], str), "Supply UTF-8 sweep text")
        return ingest(args["design"], args["spec"], args["sweep"].encode())
    if operation in ("identify", "identify-check"):
        from .identify import check_identification, identify

        if operation == "identify":
            fields(args, ("receipt",))
            return identify(**args)
        fields(args, ("receipt", "document"))
        return check_identification(**args)
    if operation in ("hidden", "hidden-check"):
        from .foster import check_hidden, hidden

        if operation == "hidden":
            fields(args, ("receipt", "tone", "limit"), ("margin",))
            return hidden(**args)
        fields(args, ("receipt", "artifact"))
        return check_hidden(**args)
    if operation in ("shunt", "shunt-check"):
        from .shunt import check_qualification, qualify

        if operation == "shunt":
            fields(args, ("receipt", "catalog"))
            return qualify(**args)
        fields(args, ("receipt", "catalog", "doc"))
        return check_qualification(**args)
    if operation == "step-check":
        fields(args, ("parent", "observation", "child"), ("passive",))
        return check_step(**args)
    if operation in ("margin", "margin-check"):
        from .margin import check_margin, margin

        if operation == "margin":
            fields(args, ("design", "claim", "evidence", "budget"), ("kind",))
            return margin(**args)
        fields(args, ("document",), ("design", "claim", "evidence", "budget"))
        return check_margin(**args)
    if operation in ("harden", "harden-check"):
        from .repair import check_harden, harden

        if operation == "harden":
            fields(args, ("receipt", "radius"))
            return harden(**args)
        fields(args, ("receipt", "artifact"), ("radius",))
        return check_harden(**args)
    if operation in ("stress", "stress-check"):
        from .stress import check_stress, stress

        if operation == "stress":
            fields(args, ("receipt",), ("kind", "materialize", "sparse"))
            return stress(**args)
        fields(args, ("receipt", "artifact"))
        return check_stress(**args)
    if operation == "update":
        fields(args, ("receipt", "observation"), ("passive",))
        return update(args["receipt"], args["observation"], passive=args.get("passive", False))
    raise ValueError("Unsupported operation")
