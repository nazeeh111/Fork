"""Verify an engineering claim under explicit assumptions and a local probe budget."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys

from . import __version__
from .check import NAMES, check, display
from .io import encode, loads, plain, read, sha, write
from .operations import dispatch, request, revision, update

ERRORS = (
    csv.Error,
    subprocess.SubprocessError,
    ValueError,
    KeyError,
    IndexError,
    TypeError,
    OSError,
    ArithmeticError,
    RecursionError,
    RuntimeError,
    ImportError,
)


def unit_for(n, unit):
    return "credit" if n == 1 and unit == "credits" else unit


def summarize(receipt):
    decision = receipt["result"]
    c = decision["claim"]
    p = decision["plan"]
    limit = (
        display(c["limit"]) if display(c["limit"]) == display(c["limit"], up=True) else c["limit"]
    )
    result = [
        f"{decision['status'].upper()}  {decision['design']}  ·  {decision['source']}",
        f"  Limit {c['relation']} {limit} {c['unit']}   |   outer bounds {c['outer'][0] or '?'} to {c['outer'][1] or '?'}",
        f"  {decision['meaning']}",
        "  Evidence  "
        + "  →  ".join(str(d["stage"]) + " " + d["status"] for d in decision["mechanisms"]),
    ]
    for name, world in decision["witnesses"].items():
        result.append(
            f"  {name:<6} {world['value'][0]} {c['unit']}   {len(world['network'])} active modes"
        )
    result.append(f"  Plan   {p['status']}  ·  {p['reason']}")
    if p["request"]:
        req = p["request"]
        result.append(
            f"  Next   {req['action']}  ·  cost {req['cost']} {unit_for(req['cost'], p['cost_unit'])}   ·  {req['information_bits']} {'bit' if req['information_bits'] == '1' else 'bits'} on the opposing pair"
        )
        result.append(
            f"  Batch  {', '.join(p['batch'])}   ·  crossing width <= {p['upper_crossing_width'] or 'none'} {c['unit']}"
        )
    if p["status"] != "not_requested":
        result.append(
            f"  Cost   fixed lower {p['fixed_lower']}   adaptive lower {p['adaptive_lower']}   remaining {p['remaining']} {p['cost_unit']}"
        )
    data = receipt["inputs"]
    if data["design"]["plant"]["kind"] == "impedance" and data["claim"]["kind"] == "loss":
        result.append(
            "  Use fork boundary on this receipt to test what depends on the component assumptions."
        )
    result += ["  " + decision["scope"], "  " + receipt["certificate_sha256"]]
    return "\n".join(result)


SHAPE = {
    "shape": ("Bound a concave response and price a clear distinction", ("spec",)),
    "shape-check": ("Replay sharp endpoints, conflicts and costs", ("spec", "certificate")),
    "shape-advice": ("Estimate yield from a separate development table", ("spec", "prior")),
    "shape-update": ("Bind a measured point and recheck", ("spec", "certificate", "sample")),
    "shape-update-check": (
        "Check an acquisition and its new price",
        ("spec", "certificate", "sample", "child"),
    ),
    "instruments": ("Price a fault-tolerant set of sensors", ("spec", "menu")),
    "instruments-check": (
        "Check sensor codes, group exclusions and cost",
        ("spec", "menu", "certificate"),
    ),
    "instruments-read": (
        "Check reported codes for excluded margins",
        ("spec", "menu", "certificate", "reports"),
    ),
}


def shape_command(a):
    result = dispatch(dict(op=a.cmd, args={k: read(getattr(a, k)) for k in SHAPE[a.cmd][1]}))
    if a.out:
        write(a.out, result)
    if a.json or a.cmd not in ("shape", "shape-check", "instruments", "instruments-check"):
        print(json.dumps(result, sort_keys=True))
        return int(
            getattr(a, "gate", False) and result.get("result", result)["status"] != "verified"
        )
    v = result.get("result", result)
    z = v.get("base", v)
    print(z["status"].upper(), " ·  nondecreasing concave response, bounded errors")
    if z["status"] == "inconsistent":
        print(
            "  Conflict at",
            ", ".join(z["conflicting_indices"]),
            "  minimum additional error",
            z["minimum_additional_error"],
            read(a.spec)["unit"],
        )
        print("  Preserve the original tolerance and review the evidence.")
    else:
        print(
            f"  Recorded interval  [{z['recorded'][0]}, {z['recorded'][1]}] {z['unit']}   limit <= {z['limit']}"
        )
        if z["sufficient_history"]:
            print("  Sufficient history", ", ".join(z["sufficient_history"]["times"]) or "origin")
        action = v if "base" in v else v["plan"]
        print("  Clear margins", action["status"], " · minimum", action["minimum"], "credits")
        if action.get("buy"):
            print("  Request  " + ", ".join(action["buy"]))
        elif action.get("at") is not None:
            print("  Request at", action["at"], " · strictly after", action["strictly_after"])
        print("  A clear-margin distinction alone does not decide the threshold.")
    print("  Receipt", sha(result) if "proof" in result else sha(read(a.certificate)))
    return int(getattr(a, "gate", False) and z["status"] != "verified")


WORK = {
    "work-attack": (
        "Build two passive circuits that defeat a cheaper proposal",
        ("spec", "certificate", "attempt"),
    ),
    "work-attack-check": (
        "Check the common transcript and opposing work values",
        ("spec", "certificate", "attempt", "document"),
    ),
    "work-stress": (
        "Challenge a readout with a passive out-of-range nonlinearity",
        ("spec", "certificate", "record", "answer"),
    ),
    "work-stress-check": (
        "Replay the passive counterexample and design setting",
        ("spec", "certificate", "record", "answer", "document"),
    ),
    "work": ("Design a peak-limited experiment for finite input work", ("spec",)),
    "work-check": ("Replay signed pulse identities and lower bounds", ("spec", "certificate")),
    "work-read": (
        "Decide the original net-work limit from measured energies",
        ("spec", "certificate", "record"),
    ),
    "work-read-check": (
        "Check the observed work proof",
        ("spec", "certificate", "record", "answer"),
    ),
}


def work_command(a):
    if a.cmd == "work-spice":
        from .work_spice import export

        result = export(
            read(a.spec),
            read(a.certificate),
            read(a.port),
            a.directory,
            run=a.simulate,
            slope=a.slope,
        )
        print(json.dumps(result, sort_keys=True))
        return 0
    params = {k: read(getattr(a, k)) for k in WORK[a.cmd][1]}
    for k in ("port", "example"):
        if getattr(a, k, None):
            params[k] = read(getattr(a, k))
    if a.cmd.startswith("work-stress"):
        params["slope"] = a.slope
    result = dispatch(dict(op=a.cmd, args=params))
    if a.out:
        write(a.out, result)
    z = result.get("result", result)
    if a.json:
        print(json.dumps(result, sort_keys=True))
    elif a.cmd.startswith("work-attack"):
        print("AMBIGUOUS   ·   one common experimental transcript")
        print("  Proposed cost", z["cost_slots"], "slots   target work", *z["target_pj"], "pJ")
        print("  " + z["scope"])
    elif a.cmd.startswith("work-stress"):
        print(z["status"].upper(), " ·  response beyond the test range")
        print("  Excess contribution", z["work_per_ohm_pj"], "pJ per ohm")
        if z["opposition"]:
            print(
                "  Same permitted signals, opposite verdicts",
                z["base_witness_pj"],
                "or",
                z["expanded_witness_pj"],
                "pJ",
            )
        print("  Conditional current scaling", z["basis_points"] / 100, "%")
        print("  " + z["scope"])
    elif a.cmd.startswith("work-read"):
        print(z["status"].upper(), " ·  finite net input work")
        if z["status"] == "unresolved":
            print("  " + z["reason"])
        else:
            lo, hi = z["interval_pj"]
            print(f"  Interval  [{lo}, {hi}] pJ   limit <= {params['spec']['limit_pj']} pJ")
            print("  Test cost", z["spent_slots"], "slots")
            print("  " + z["scope"])
    else:
        print(z["status"].upper(), " ·  finite net input work")
        print(
            f"  Target peak {z['target_peak_ma']} mA    fixture peak {params['spec']['peak_ma']} mA"
        )
        if v := z["estimator"]:
            print(f"  Worst-case radius <= {v['radius_pj']} pJ    margin {z['guard_pj']} pJ")
            print(f"  Temporal sensitivity  {v['sensitivity_pj_per_ohm']} pJ/ohm")
            if z["interval"]:
                print("  From history", z["interval"]["status"], z["interval"]["interval_pj"], "pJ")
        if z["minimum_slots"] is not None:
            print("  Exact adaptive minimum", z["minimum_slots"], "slots")
        else:
            print(
                "  Price lower bound",
                z["adaptive_lower_slots"],
                "sufficient cost",
                z["sufficient_slots"],
            )
        if z["buy"]:
            print("  Request  " + ", ".join(z["buy"]))
            print(
                "  Combine  "
                + " + ".join(f"({v}) * {k}" for k, v in z["estimator"]["weights"].items())
            )
        if z["status"] == "indistinguishable":
            print(
                "  A passing and a failing port can retain a common report on every permitted strategy."
            )
        if not z["feasible_pilot"]:
            print("  Pilot feasibility has not been established.")
        print("  " + z["scope"])
    return int(getattr(a, "gate", False) and z["status"] != "verified")


def parser():
    a = argparse.ArgumentParser(
        prog="fork",
        usage="fork COMMAND [arguments]",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="""Counterexamples and experiment prices for physical design.

Start with a job
  fork qualify JOB --out ORDER                  Price a current range
  fork qualify JOB --menu METERS --out ORDER    Choose permitted tests
  fork qualify-check JOB DECISION               Replay against the job
  fork tradeoffs JOB --menu METERS              Compare timing and cost
  fork carryover JOB                            Test recovery between pulses
  fork revisit JOB                              Recheck actual workload histories
  fork scope METADATA WAVEFORM                  Bound irregular samples
  fork verify DESIGN --help                     Work from impedance data

Outputs are conditional. No command controls hardware.
Use fork COMMAND --help for the inputs to one operation.""",
    )
    a.add_argument("--version", action="version", version=__version__)
    sub = a.add_subparsers(dest="cmd", required=True, metavar="COMMAND", title="All operations")
    from .carryover_cli import register as register_carryover
    from .qualify_cli import register as register_brief
    from .trace_cli import register

    register_brief(sub)
    register_carryover(sub)
    register(sub)
    from .calibration_cli import register as calibration

    calibration(sub)
    p = sub.add_parser(
        "verify", help="Search mechanism envelopes, attack the claim and price new evidence"
    )
    p.add_argument("design")
    for name in NAMES[1:]:
        p.add_argument("--" + name, required=True)
    p.add_argument("--grid", type=int, default=24)
    p.add_argument("--steps", type=int, default=9)
    p.add_argument("--rounds", type=int, default=40)
    p.add_argument("--diagnostics", action="store_true")
    p.add_argument(
        "--support",
        choices=["geometric", "workload", "uniform"],
        default="geometric",
        help="Where to start the RLC search. Workload includes operating tones.",
    )
    p.add_argument("--seed", type=int, default=0, help="Random seed for uniform poles")
    for cmd, help_text in [
        ("check", "Check a certificate without SciPy"),
        ("request", "Issue the next proposed experiment"),
        ("update", "Consume a receipt-bound observation and recheck"),
        ("revise", "Bound the largest RMS scaling supported by this evidence"),
        ("circuits", "Export compatible passive SPICE networks"),
    ]:
        item = sub.add_parser(cmd, help=help_text)
        item.add_argument("receipt")
        if cmd == "check":
            for name in NAMES:
                item.add_argument("--" + name)
        if cmd == "update":
            item.add_argument("observation")
        if cmd == "revise":
            item.add_argument("--design-out")
        if cmd == "circuits":
            item.add_argument("directory")
            item.add_argument("--simulate", action="store_true")
    for command in ("boundary", "boundary-check"):
        item = sub.add_parser(
            command, help="Drop topology and mode bounds or check a saved passive stress test"
        )
        item.add_argument("receipt")
        if command == "boundary":
            item.add_argument("--out")
            item.add_argument("--no-networks", action="store_true")
        else:
            item.add_argument("artifact")
        item.add_argument("--circuits")
        item.add_argument("--simulate", action="store_true")
        item.add_argument("--gate", action="store_true")
        item.add_argument("--json", action="store_true")
    for command in (
        "stress",
        "stress-check",
        "harden",
        "harden-check",
        "margin",
        "margin-check",
        "step-check",
        "execute",
    ):
        item = sub.add_parser(
            command,
            help={
                "stress": "Bound the smallest missing passive series mechanism",
                "stress-check": "Replay a series counterexample or lower bound",
                "harden": "Reprice RMS current under a missing-impedance budget",
                "harden-check": "Check a revised load and its series allowance",
                "margin": "Bound the extra measurement error needed for a fit or decision",
                "margin-check": "Recompute a discrepancy bound",
                "step-check": "Verify a full request and response transition",
                "execute": "Consume one exact approval, using an offline source",
            }[command],
        )
        if command == "margin":
            item.add_argument("design")
            for name in NAMES[1:]:
                item.add_argument("--" + name, required=True)
        elif command == "margin-check":
            item.add_argument("artifact")
            for name in NAMES:
                item.add_argument("--" + name)
        else:
            item.add_argument("receipt")
        if command in ("margin", "stress"):
            item.add_argument(
                "--kind",
                choices=["fit", "pass", "breach"],
                default="fit" if command == "margin" else "breach",
            )
        if command in ("stress", "stress-check"):
            if command == "stress":
                item.add_argument("--materialize", action="store_true")
                item.add_argument(
                    "--sparse",
                    action="store_true",
                    help="Try few extra resonators within one percent of the example radius",
                )
            item.add_argument("--circuits")
            item.add_argument("--simulate", action="store_true")
        if command in ("harden", "harden-check"):
            item.add_argument(
                "--radius", required=True, help="Absolute component radius in milliohms"
            )
        if command == "harden":
            item.add_argument("--design-out")
        if command in ("stress-check", "harden-check"):
            item.add_argument("artifact")
        if command == "step-check":
            item.add_argument("observation")
            item.add_argument("child")
        if command == "execute":
            item.add_argument("--fixture", required=True)
            item.add_argument("--approval", required=True)
        if not command.endswith("-check"):
            item.add_argument("--out", required=command == "execute")
        item.add_argument("--json", action="store_true")
    for command in ("shunt", "shunt-check"):
        item = sub.add_parser(
            command, help="Qualify a ripple filter under component tolerances and topology removal"
        )
        item.add_argument("receipt")
        item.add_argument("catalog")
        if command == "shunt":
            item.add_argument("--out")
        else:
            item.add_argument("artifact")
        item.add_argument("--circuits")
        item.add_argument("--simulate", action="store_true")
        item.add_argument("--json", action="store_true")
        item.add_argument(
            "--gate",
            choices=["passive", "bounded"],
            help="Require a certified option for this uncertainty class",
        )
    for command in ("identify", "identify-check", "hidden", "hidden-check"):
        item = sub.add_parser(
            command,
            help="Price an exact decision"
            if command.startswith("identify")
            else "Attack a hidden inductor voltage with identical terminal observations",
        )
        item.add_argument("receipt")
        if command.endswith("-check"):
            item.add_argument("artifact")
        else:
            item.add_argument("--out")
        if command == "hidden":
            item.add_argument("--tone", required=True)
            item.add_argument("--limit", required=True, help="RMS millivolts")
            item.add_argument("--margin", default="1", help="Extra RMS millivolts")
        if command.startswith("hidden"):
            item.add_argument("--circuits")
            item.add_argument("--simulate", action="store_true")
        item.add_argument("--json", action="store_true")
    for command in ("expand", "expand-check"):
        item = sub.add_parser(
            command, help="Add an unknown passive series port with a declared component bound"
        )
        item.add_argument("receipt")
        item.add_argument(
            "--radius",
            required=True,
            help="Magnitude bound in mOhm per real or imaginary component",
        )
        if command == "expand":
            item.add_argument("--out")
        else:
            item.add_argument("child")
        item.add_argument("--circuits")
        item.add_argument("--simulate", action="store_true")
        item.add_argument("--gate", action="store_true")
        item.add_argument("--json", action="store_true")
    for command in ("request", "update", "step-check", "execute"):
        sub.choices[command].add_argument(
            "--passive",
            action="store_true",
            help="Use the unrestricted-passive request instead of the bounded-model request",
        )
    for command in ("verify", "check", "update"):
        sub.choices[command].add_argument(
            "--passive-gate",
            action="store_true",
            help="Require both bounded and passivity-only loss verification",
        )
    capture = sub.add_parser(
        "capture", help="Extract exact design frequencies from S1P or impedance CSV"
    )
    capture.add_argument("design")
    capture.add_argument("sweep")
    capture.add_argument("--spec", required=True)
    capture.add_argument("--out", required=True)
    for command in ("frontier", "frontier-check"):
        item = sub.add_parser(
            command, help="Price the full range of missing-impedance allowances on a contact"
        )
        item.add_argument("receipt")
        if command == "frontier":
            item.add_argument("--out")
            item.add_argument(
                "--proof-out", help="Compile an ordinary proof for this radius without SciPy"
            )
        else:
            item.add_argument("artifact")
        item.add_argument("--radius", help="mOhm per measured real or imaginary coordinate")
        item.add_argument("--circuits")
        item.add_argument("--simulate", action="store_true")
        item.add_argument("--json", action="store_true")
    for command, (help_text, keys) in WORK.items():
        item = sub.add_parser(command, help=help_text)
        for key in keys:
            item.add_argument(key)
        item.add_argument("--out")
        item.add_argument("--json", action="store_true")
        if command == "work":
            item.add_argument(
                "--example", help="Known compatible port as an optional feasibility witness"
            )
        if command == "work-read":
            item.add_argument("--port", help="Compatible port for the supplied reports")
        if command.startswith("work-stress"):
            item.add_argument(
                "--slope", required=True, help="Incremental resistance in ohms or unbounded"
            )
        if command.startswith(("work-read", "work-stress")):
            item.add_argument("--gate", action="store_true")
    item = sub.add_parser("work-spice", help="Export numerical line decks or rerun in ngspice")
    item.add_argument("--slope", default="0", help="Added dead-zone slope in ohms for simulation")
    for key in ("spec", "certificate", "port", "directory"):
        item.add_argument(key)
    item.add_argument("--simulate", action="store_true")
    for command, (desc, keys) in SHAPE.items():
        item = sub.add_parser(command, help=desc)
        for key in keys:
            item.add_argument(key)
        item.add_argument("--out")
        item.add_argument("--json", action="store_true")
        if command in ("shape", "shape-check"):
            item.add_argument(
                "--gate", action="store_true", help="Exit 1 unless the actual threshold is verified"
            )
    for command in ("pulse-plan", "pulse-plan-check", "pulse", "pulse-check"):
        item = sub.add_parser(
            command, help="Price an early voltage sample or check the endpoint of a pulse"
        )
        item.add_argument("spec")
        if command.endswith("-check"):
            item.add_argument("artifact")
        else:
            item.add_argument("--out")
        if "plan" not in command:
            item.add_argument("--sample")
            item.add_argument("--gate", action="store_true")
        item.add_argument("--json", action="store_true")
    item = sub.add_parser(
        "pulse-decide", help="Find the cost of detecting every material voltage excursion"
    )
    item.add_argument("spec")
    item.add_argument(
        "--certificate", help="Check an existing decision profile instead of generating one"
    )
    item.add_argument("--out")
    item.add_argument("--json", action="store_true")
    item = sub.add_parser("monitor", help="Certify the waiting time even with continuous telemetry")
    item.add_argument("spec")
    item.add_argument(
        "--certificate", help="Read and check an existing stream proof without a solver"
    )
    item.add_argument(
        "--scale", type=int, default=4, help="Proposed filter ticks per pilot interval"
    )
    item.add_argument("--out", help="Record the stream certificate")
    item.add_argument("--clock", help="Also find a filter on the pilot clock and store its proof")
    item.add_argument("--clock-certificate", help="Check and use a stored pilot-clock proof")
    item.add_argument(
        "--samples", help="Evaluate the checked readout on a question-bound sample set"
    )
    item.add_argument("--circuits", help="Export the two physical obstructions")
    item.add_argument("--simulate", action="store_true")
    item.add_argument("--json", action="store_true")
    for key in ("compile", "compile-check"):
        item = sub.add_parser(
            key, help="Emit or check a fixed-point C99 filter for a clock certificate"
        )
        item.add_argument("spec")
        item.add_argument("clock")
        item.add_argument("directory")
        item.add_argument("--quantum-uv", type=int)
        item.add_argument("--full-scale-uv", type=int, default=5000000)
        item.add_argument("--json", action="store_true")
    for command in ("quantize", "quantize-check"):
        item = sub.add_parser(
            command, help="Replan with a fixed ADC code step or check the digital timing proof"
        )
        item.add_argument("spec")
        item.add_argument("clock")
        item.add_argument("directory")
        item.add_argument("--quantum-uv", type=int, default=1000)
        item.add_argument("--full-scale-uv", type=int, default=5000000)
    item = sub.add_parser(
        "score-check",
        help="Check an integer-affine proof, its minimality claim and optional C header",
    )
    item.add_argument("spec")
    item.add_argument("certificate")
    item.add_argument("--header")
    item.add_argument("--quantum-uv", type=int, default=1000)
    item.add_argument("--full-scale-uv", type=int, default=5000000)
    sub.add_parser("agent", help="Read local JSON lines and return one result per request")
    for cmd, item in sub.choices.items():
        if cmd in ("check", "verify", "update"):
            item.add_argument(
                "--gate", action="store_true", help="Exit 1 unless universally verified"
            )
        if cmd in ("verify", "update", "check"):
            item.add_argument("--json", action="store_true")
        if cmd in ("verify", "request", "update", "revise"):
            item.add_argument("--out")
    return a


def monitoring(a):
    from .clocked import as_monitor, check_clock, plan_clock
    from .io import sha
    from .stream import check_stream, evaluate
    from .watch import monitor

    if a.simulate and not a.circuits:
        raise ValueError("Use --circuits DIRECTORY to run a simulation")
    if a.clock and a.clock_certificate:
        raise ValueError("Choose one of --clock or --clock-certificate")
    s = read(a.spec)
    stream = read(a.certificate) if a.certificate else monitor(s, scale=a.scale)
    bounds = check_stream(s, stream)
    if a.out:
        write(a.out, stream)
    response = dict(stream=stream)
    selected = stream
    if a.clock_certificate or a.clock:
        clk = read(a.clock_certificate) if a.clock_certificate else plan_clock(s, stream)
        status = check_clock(s, clk)
        if a.clock:
            write(a.clock, clk)
        response["clock"] = clk
        selected = as_monitor(s, clk) if status["filter"] else None
    response.update(question=sha(s), artifact=sha(selected) if selected else None)
    if a.samples:
        if selected is None:
            raise ValueError("No certified clock filter")
        response["reading"] = evaluate(s, selected, read(a.samples))
    if a.circuits:
        from .transient import export

        response["circuits"] = export(s, stream, a.circuits, simulate=a.simulate)
    if a.json:
        print(json.dumps(plain(response), sort_keys=True))
        return 0
    print("TELEMETRY    ", s["id"])
    if low := bounds["continuous_obstruction"]:
        print("  Continuous reports can agree through", display(low["through_ms"]), "ms")
    if upper := bounds["filter"]:
        print("  Margin classes separate by", display(upper["deadline_ms"], up=True), "ms")
    if "clock" in response:
        print(
            "  Pilot clock   earliest tick",
            status["earliest_tick_lower"],
            "to",
            status["by_tick"],
            "  fixed sample count",
            status["fixed_reads_lower"],
            "to",
            status["fixed_reads_upper"],
        )
    if selected and (f := selected["result"]["filter"]):
        print("  Filter on voltage drop")
        for sensor in f["samples"]:
            print("   ", sensor["tick"], "at", sensor["time_ms"], "ms   weight", sensor["weight"])
        print(
            "  Pass score <=",
            display(f["pass_upper_mv"], up=True),
            "mV   failure score >=",
            display(f["fail_lower_mv"]),
            "mV",
        )
    if "reading" in response:
        reading = response["reading"]
        print(
            "  Observed score in",
            display(reading["score_mv"]),
            "to",
            display(reading["score_mv"], up=True),
            "mV",
        )
        for field, name in (
            ("pass_margin_excluded", "Clear pass"),
            ("failure_margin_excluded", "Clear failure"),
        ):
            print(" ", name, "excluded" if reading[field] else "not excluded by this score")
    print("  Question", response["question"])
    print("  Artifact", response["artifact"])
    print(" ", bounds["scope"])
    return 0


def run(a):
    from .trace_cli import ACTIONS
    from .trace_cli import run as transient_command

    if a.cmd in ("carryover", "carryover-check", "revisit", "revisit-check"):
        from .carryover_cli import command as carryover

        return carryover(a)
    if a.cmd in ("qualify", "qualify-check", "scope", "tradeoffs", "tradeoffs-check"):
        from .qualify_cli import command as qualify

        return qualify(a)
    if a.cmd.startswith("calibrate"):
        from .calibration_cli import run as qualification

        return qualification(a)
    if a.cmd in ACTIONS:
        return transient_command(a)
    if a.cmd in WORK or a.cmd == "work-spice":
        return work_command(a)
    if a.cmd in SHAPE:
        return shape_command(a)
    if a.cmd == "score-check":
        from pathlib import Path

        from .integer_score import check_score, header

        spec, doc = read(a.spec), read(a.certificate)
        opts = dict(quantum_uv=a.quantum_uv, full_scale_uv=a.full_scale_uv)
        decision = check_score(spec, doc, **opts)
        if a.header and Path(a.header).read_bytes() != header(spec, doc, **opts)[1]:
            raise ValueError("Different C score")
        print(json.dumps(decision, sort_keys=True))
        return 0

    if a.cmd in ("quantize", "quantize-check"):
        from .replan import generate, inspect, save_checked

        spec, clock = read(a.spec), read(a.clock)
        opts = dict(quantum_uv=a.quantum_uv, full_scale_uv=a.full_scale_uv)
        if a.cmd == "quantize":
            data = generate(spec, clock, **opts)
            save_checked(spec, clock, data, a.directory, **opts)
        print(json.dumps(inspect(spec, clock, a.directory, **opts), sort_keys=True))
        return 0

    if a.cmd in ("compile", "compile-check"):
        from .fixed import package

        doc = package(
            read(a.spec),
            read(a.clock),
            a.directory,
            create=a.cmd == "compile",
            quantum_uv=a.quantum_uv,
            full_scale_uv=a.full_scale_uv,
        )
        if a.json:
            print(json.dumps(doc, sort_keys=True))
        else:
            c = doc["contract"]
            k = c["kernel"]
            print(doc["function"], "  C99  ", len(k["weights"]), "samples")
            print(
                "  Tick indices",
                c["signals"]["ticks"],
                "   ADC step",
                k["quantum_uv"],
                "microvolts",
            )
            print("  Checked absolute accumulator bound", k["maximum_absolute_accumulator"])
            print(" ", c["scope"])
        return 0

    if a.cmd == "monitor":
        return monitoring(a)
    if a.cmd == "pulse-decide":
        from .obligations import choose
        from .obligations import verify as check_decision

        s = read(a.spec)
        doc = read(a.certificate) if a.certificate else choose(s)
        result = check_decision(s, doc)
        if a.out:
            write(a.out, doc)
        if a.json:
            print(json.dumps(doc, sort_keys=True))
        else:
            for name in ("detect", "accept", "both"):
                decision = result[name]
                print(
                    name,
                    decision["status"],
                    "step",
                    decision["step"],
                    "minimum",
                    decision["minimum"],
                )
            print(result["scope"])
        return 0

    if a.cmd in ("pulse-plan", "pulse-plan-check", "pulse", "pulse-check"):
        from .io import q, sha
        from .pulse import endpoint, plan
        from .step import check_endpoint, check_plan

        s = read(a.spec)
        planning = "plan" in a.cmd
        sample = read(a.sample) if getattr(a, "sample", None) else None
        if a.cmd.endswith("-check"):
            doc = read(a.artifact)
        else:
            doc = plan(s) if planning else endpoint(s, sample)
        result = check_plan(s, doc) if planning else check_endpoint(s, doc, sample)
        if getattr(a, "out", None):
            write(a.out, doc)
        if a.json:
            print(json.dumps(doc, sort_keys=True))
        elif planning:
            print(result["status"].upper(), s["id"], "  guard", result["guard_mv"], "mV")
            for r in result["comparisons"]:
                print(
                    " ",
                    r["step"] * s["period_ms"],
                    "ms   price",
                    r["cost"],
                    " ",
                    r["status"],
                    "  clearance >=",
                    r["guaranteed_clearance_mv"],
                    "mV",
                )
            if result["step"]:
                print("Request step", result["step"], "with minimum cost", result["minimum"])
            print("Question", sha(s))
            print(result["scope"])
        else:
            print(
                result["status"].upper(),
                s["id"],
                "  endpoint at nominal",
                s["horizon"] * s["period_ms"],
                "ms",
            )
            lo, hi = result["claim"]["outer"]
            if lo is not None and hi is not None:
                print(
                    "  Voltage",
                    display(q(s["rest_mv"]) - q(hi)),
                    "to",
                    display(q(s["rest_mv"]) - q(lo), up=True),
                    "mV   required >=",
                    s["minimum_mv"],
                    "mV",
                )
            print(" ", result["meaning"])
            print(" ", result["scope"])
        return int(getattr(a, "gate", False) and result["status"] != "verified")

    if a.cmd in ("expand", "expand-check"):
        from .expand import expand, export, replay

        if a.simulate and not a.circuits:
            raise ValueError("Use --circuits DIRECTORY")
        parent = read(a.receipt)
        artifact = expand(parent, a.radius) if a.cmd == "expand" else read(a.child)
        outcome = replay(parent, a.radius, artifact)
        if getattr(a, "out", None):
            write(a.out, artifact)
        if a.circuits:
            export(parent, a.radius, artifact, a.circuits, a.simulate)
        print(json.dumps(artifact, sort_keys=True) if a.json else summarize(artifact))
        return int(a.gate and outcome["status"] != "verified")
    if a.cmd in ("frontier", "frontier-check"):
        from .frontier import check_frontier, export, frontier

        if a.simulate and not a.circuits:
            raise ValueError("Choose --circuits DIRECTORY")
        parent = read(a.receipt)
        doc = frontier(parent, radius=a.radius) if a.cmd == "frontier" else read(a.artifact)
        check_frontier(parent, doc, radius=a.radius)
        if getattr(a, "proof_out", None):
            from .contact import compile_price

            if a.radius is None:
                raise ValueError("Choose --radius to export a fixed claim")
            write(a.proof_out, compile_price(parent, a.radius))
        if getattr(a, "out", None):
            write(a.out, doc)
        if a.circuits:
            export(parent, doc, a.circuits, simulate=a.simulate)
        if a.json:
            print(json.dumps(doc, sort_keys=True))
        else:
            print("PASSIVE SERIES ALLOWANCE   /   minimum worst-case experiment cost")
            for step in doc["stages"]:
                start = "[" if step["after"] is None else "("
                close = ")" if step["through"] == "infinite" else "]"
                span = f"{start}{step['after'] or '0'}, {step['through']}{close}"
                fee = step["minimum"] if step["minimum"] is not None else "unresolved"
                print(
                    f"  {span:<24} mOhm   {fee} {unit_for(fee, doc['cost_unit'])}    {', '.join(step.get('batch', []))}"
                )
            short = doc["query"]
            if short:
                print(
                    "  At",
                    short["radius_mohm"],
                    "mOhm  ",
                    short["selection"]["status"],
                    short["selection"]["minimum"],
                    doc["cost_unit"],
                )
                if opp := short.get("cheaper_counterexample"):
                    print(
                        "  Cheaper alternative fails at",
                        display(opp["low"]["task_mW"]),
                        "and",
                        display(opp["high"]["task_mW"], up=True),
                        "mW",
                    )
            print(doc["objective"])
        return 0
    if a.cmd == "capture":
        from pathlib import Path

        from .ingest import ingest

        raw = Path(a.sweep)
        if raw.stat().st_size > 8000000:
            raise ValueError("Sweep size limit")
        out = ingest(read(a.design), read(a.spec), raw.read_bytes())
        write(a.out, out)
        print(f"Captured {len(out['observations'])} components from {out['source']} evidence")
        return 0
    if a.cmd in ("identify", "identify-check", "hidden", "hidden-check"):
        from pathlib import Path

        parent = read(a.receipt)
        if a.cmd.startswith("identify"):
            from .identify import check_identification, identify

            artifact = identify(parent) if a.cmd == "identify" else read(a.artifact)
            result = check_identification(parent, artifact)
            answer = {k: v for k, v in result.items() if k not in ("direct_pair", "upper", "lower")}
            if "upper" in result:
                answer.update(
                    possible_batch=result["upper"].get("batch"),
                    lower_cost=result["lower"]["cost"],
                    upper_cost=result["upper"]["cost"],
                )
        else:
            from .foster import check_hidden, hidden, simulate

            if a.simulate and not a.circuits:
                raise ValueError("Choose --circuits DIRECTORY")
            artifact = (
                hidden(parent, a.tone, a.limit, margin=a.margin)
                if a.cmd == "hidden"
                else read(a.artifact)
            )
            answer = check_hidden(parent, artifact)
            if a.circuits:
                for name, network in artifact["networks"].items():
                    simulate(network, save=Path(a.circuits) / name, replay=a.simulate)
        if getattr(a, "out", None):
            write(a.out, artifact)
        print(json.dumps(artifact if a.json else answer, sort_keys=True))
        return 0
    if a.cmd in ("shunt", "shunt-check"):
        from .shunt import check_qualification, export, qualify

        if a.simulate and not a.circuits:
            raise ValueError("Choose --circuits DIRECTORY")
        parent = read(a.receipt)
        catalog = read(a.catalog)
        d = qualify(parent, catalog) if a.cmd == "shunt" else read(a.artifact)
        answer = check_qualification(parent, catalog, d)
        if getattr(a, "out", None):
            write(a.out, d)
        if a.circuits:
            export(parent, catalog, d, a.circuits, a.simulate)
        if a.json:
            print(json.dumps(d, sort_keys=True))
        else:
            print(f"RIPPLE   {answer['tone_hz']} Hz   ≤ {answer['limit_mVrms']} mV RMS")
            for case in answer["cases"]:
                print(
                    f"  {case['id']:<24} {case['cost']:5d}    bounded {case['bounded']['status']:<15}    passive {case['passive']['status']:<15}  ceiling {case['passive']['supremum_mVrms_upper']} mV"
                )
            for key in ("bounded", "passive"):
                selected = answer[key + "_selection"]
                if selected:
                    print(
                        f"  {key:<10} {selected['id']}    {selected['cost']} {catalog['cost_unit']}   minimum proved {selected['minimum_proved']}"
                    )
            print(answer["scope"])
        return int(bool(a.gate and not answer[a.gate + "_selection"]))
    if a.cmd == "agent":
        for line in sys.stdin:
            try:
                from .scope import check_agent_inputs

                result = encode(dict(ok=True, result=dispatch(check_agent_inputs(loads(line)))))
            except ERRORS as e:
                result = encode(dict(ok=False, error=str(e)))
            sys.stdout.buffer.write(result)
            sys.stdout.buffer.flush()
        return 0
    if a.cmd in (
        "stress",
        "stress-check",
        "harden",
        "harden-check",
        "margin",
        "margin-check",
        "step-check",
        "execute",
    ):
        if a.cmd.startswith("margin"):
            from .margin import check_margin, margin

            pins = {k: read(getattr(a, k)) for k in NAMES if getattr(a, k)}
            artifact = margin(**pins, kind=a.kind) if a.cmd == "margin" else read(a.artifact)
            answer = check_margin(artifact, **pins)
        else:
            parent = read(a.receipt)
            if a.cmd.startswith("stress"):
                from .stress import check_stress, export, stress

                if a.simulate and not a.circuits:
                    raise ValueError("Choose --circuits DIRECTORY")
                artifact = (
                    stress(
                        parent,
                        kind=a.kind,
                        materialize=bool(a.materialize or a.circuits),
                        sparse=a.sparse,
                    )
                    if a.cmd == "stress"
                    else read(a.artifact)
                )
                answer = check_stress(parent, artifact)
                if a.circuits:
                    export(parent, artifact, a.circuits, a.simulate)
            elif a.cmd.startswith("harden"):
                from .repair import check_harden, harden

                artifact = harden(parent, a.radius) if a.cmd == "harden" else read(a.artifact)
                answer = check_harden(parent, artifact, radius=a.radius)
                if getattr(a, "design_out", None):
                    if not artifact["design"]:
                        raise ValueError("No positive RMS load could be certified")
                    write(a.design_out, artifact["design"])
            elif a.cmd == "execute":
                from .runner import execute

                artifact = answer = execute(
                    parent, read(a.fixture), read(a.approval), output=a.out, passive=a.passive
                )
            else:
                from .operations import check_step

                artifact = answer = check_step(
                    parent, read(a.observation), read(a.child), passive=a.passive
                )
        if getattr(a, "out", None) and a.cmd != "execute":
            write(a.out, artifact)
        print(json.dumps(plain(artifact if a.json else answer), sort_keys=True))
        return 0
    if a.cmd == "verify":
        from .engine import verify

        inputs = {k: read(getattr(a, k)) for k in NAMES}
        stats = {}
        doc = verify(
            **inputs,
            steps=a.steps,
            grid=a.grid,
            rounds=a.rounds,
            diagnostics=stats,
            support=a.support,
            random_state=a.seed,
        )
        check(doc, **inputs)
        if a.diagnostics:
            print(json.dumps(stats), file=sys.stderr)
    else:
        doc = read(a.receipt)
        if a.cmd == "check":
            check(doc, **{k: read(getattr(a, k)) for k in NAMES if getattr(a, k)})
        elif a.cmd in ("boundary", "boundary-check"):
            from .openport import challenge, export, verify_challenge

            if a.simulate and not a.circuits:
                raise ValueError("Choose --circuits DIRECTORY to save the replay")
            test = (
                challenge(doc, materialize=not a.no_networks)
                if a.cmd == "boundary"
                else read(a.artifact)
            )
            state = verify_challenge(doc, test)
            if a.circuits:
                export(doc, test, a.circuits, a.simulate)
            if getattr(a, "out", None):
                write(a.out, test)
            if a.json:
                print(json.dumps(test, sort_keys=True))
            else:
                short = {k: v for k, v in state.items() if k != "worst_case_reports"}
                print(json.dumps(short, sort_keys=True))
                for name, v in test["circuits"].items():
                    print(
                        f"  {name}   {v['value']} mW   ·  {v['sections']} tanks   ·  max Q {v['max_q']}"
                    )
                print(test["scope"])
            return int(a.gate and state["status"] != "verified")
        elif a.cmd == "request":
            doc = request(doc, passive=a.passive)
        elif a.cmd == "update":
            doc = update(doc, read(a.observation), passive=a.passive)
        elif a.cmd == "revise":
            doc = revision(doc)
            if a.design_out:
                write(a.design_out, doc["design"])
        elif a.cmd == "circuits":
            from .spice import export

            doc = export(doc, a.directory, simulate=a.simulate)
    if getattr(a, "out", None):
        write(a.out, doc)
    if a.cmd in ("verify", "update", "check"):
        if a.json:
            print(
                json.dumps(
                    doc if a.cmd != "check" else doc["result"], sort_keys=True, ensure_ascii=False
                )
            )
        else:
            print(summarize(doc))
        if a.passive_gate:
            from .openport import challenge

            gate = challenge(doc, materialize=False)["result"]
            print("Passivity-only decision", gate["status"], file=sys.stderr)
            if gate["status"] != "verified" or doc["result"]["status"] != "verified":
                return 1
        if a.gate and doc["result"]["status"] != "verified":
            return 1
    else:
        print(json.dumps(plain(doc), sort_keys=True, ensure_ascii=False))
    return 0


def main():
    try:
        options = parser()
        if not sys.argv[1:]:
            options.print_help()
            return 0
        return run(options.parse_args())
    except ERRORS as e:
        print(f"fork: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
