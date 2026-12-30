"""Command surface for time-domain qualification and charge-preserving revision."""

from __future__ import annotations

import sys

from .io import encode, q, read, require
from .spectral import down, up
from .trace_files import bundle, capture, decimal, read_job, save_repair
from .trace_flow import dispatch

ACTIONS = {
    "trace": ("Bound a load transient and synthesize the next capture", ("spec",)),
    "trace-check": ("Replay all-frequency bounds and test prices", ("spec", "certificate")),
    "trace-update": (
        "Consume a proof-bound CSV or JSON capture",
        ("spec", "certificate", "report"),
    ),
    "trace-update-check": (
        "Check a trace transition and remaining allowance",
        ("spec", "certificate", "report", "child"),
    ),
    "retime": ("Move flexible load later and prove a droop ceiling", ("spec", "certificate")),
    "retime-check": (
        "Verify a revised profile and required latency",
        ("spec", "certificate", "ask", "document"),
    ),
    "trace-spice": (
        "Export or simulate modal opponent circuits",
        ("spec", "certificate", "directory"),
    ),
}


def register(sub):
    for key, (help_text, fields) in ACTIONS.items():
        p = sub.add_parser(key, help=help_text, description=help_text)
        for name in fields:
            p.add_argument(name, help="Job folder or JSON question" if name == "spec" else None)
        if key == "trace-spice":
            p.add_argument("--simulate", action="store_true")
            continue
        p.add_argument("--json", action="store_true", help="Write the complete result to stdout")
        p.add_argument(
            "--gate", action="store_true", help="Exit 1 unless the actual limit is proved"
        )
        if key in ("trace", "trace-update", "retime"):
            p.add_argument("--out", help="Destination directory for the checkable files")
        if key == "trace":
            p.add_argument(
                "--rounds", type=int, default=4, help="Numerical search refinements, 1 to 8"
            )
        if key == "retime":
            p.add_argument(
                "--delay", type=int, required=True, help="Maximum allowed deferral in slots"
            )
            p.add_argument(
                "--finish", type=int, help="Last slot for work, default is the load horizon"
            )
            p.add_argument("--quantum-ma", help="Optional discrete unit of work per slot in mA")
            p.add_argument(
                "--above-ma", help="Postulate an invisible element above this current magnitude"
            )
            p.add_argument("--slope-ohm", help="Maximum additional slope in ohms, or unbounded")
            p.add_argument("--peak-ma", help="Peak after retiming, default is the original maximum")
        if key in ("trace-update", "trace-update-check"):
            p.add_argument("--reference", help="Provenance for a returned CSV")
            p.add_argument(
                "--approval",
                help="Local permission and calibration JSON for a new physical capture",
            )


def number(value, *, upper=False):
    return decimal((up if upper else down)(q(value), 10000))


def describe(spec, r):
    unit = "pJ" if r["metric"] == "work_pj" else "mV"
    label = {"peak_mv": "peak slot mean", "sample_mv": "selected slot mean", "work_pj": "net work"}[
        r["metric"]
    ]
    print(
        f"{r['status'].upper()}    {spec['id']}  ·  {spec['source']}  ·  {label} ≤ {decimal(r['limit'])} {unit}"
    )
    if "interval" in r:
        a, b = r["interval"]
        print(f"  All compatible ports     {number(a)} to {number(b, upper=True)} {unit}")
        lo, hi = r["witnesses"]
        print(
            f"  Two feasible ports       {number(lo[0])} and {number(hi[1], upper=True)} {unit} (outward rounded)"
        )
        if r["metric"] == "peak_mv":
            print(
                f"  Strongest witness        slot {r['strongest_index'] + 1} of {len(spec['load_ma'])}"
            )
        rev = r["revision"]
        if rev["certified_basis_points"] < 10000:
            tag = "grid maximum" if rev["sharp"] else "sufficient"
            print(
                f"  Uniform current scale    {rev['certified_basis_points'] / 100:.2f}%  ·  {tag}, fixed dynamics"
            )
    elif "conflict" in r:
        print(
            "  Infeasible observations. Inspect",
            ", ".join(f"{k} slot {j} ({side})" for k, j, side in r["conflict"]),
        )
        print("  Check units, calibration, history, resets and the assumed operating regime.")
    else:
        print(" ", r["reason"])
    z = r["plan"]
    if z["status"] != "review_evidence":
        print(f"\n  {z['status'].upper()}    clear margins ±{decimal(r['guard'])} {unit}")
        if z.get("minimum_slots") is not None and z["minimum_slots"] != "infinite":
            print("  Minimum additional cost ", z["minimum_slots"], "charged slots")
        elif z.get("adaptive_lower_slots") not in ("infinite", None):
            print(
                "  Necessary slots",
                z["adaptive_lower_slots"],
                " ·  sufficient",
                z["sufficient_slots"] or "unknown",
            )
        for j, test in enumerate(z["requests"], 1):
            print(
                f"  Capture {j}   {len(test['current_ma'])} slots at {decimal(spec['slot_ns'])} ns  ·  {len(test['rules'])} separation rules"
            )
            print("  mA   ", "  ".join(map(decimal, test["current_ma"])))
        if z.get("obstruction") and z["obstruction"]["through"]:
            print(
                f"  An opposing pair can agree on every drive of up to {z['obstruction']['through']} slots."
            )
        print(" ", z["reason"])
    print(
        "  Conditional on a stationary passive one-port. No instantaneous peak or operating clearance."
    )


def summary_retime(z):
    print(z["status"].upper(), "  ·  charge-preserving schedule")
    if z["status"] == "verified":
        print(
            f"  Peak at most {number(z['peak_bound_mv'], upper=True)} mV   ·   {decimal(z['total_pc'])} pC delivered"
        )
        print(
            f"  Delay {z['delay_slots']} slots ({decimal(z['delay_ns'])} ns)   ·   {decimal(z['moved_pc'])} pC shifted"
        )
        if z["minimum_delay_slots"] is not None:
            if "minimum_peak_mv" in z:
                print(
                    "  Minimum delay and minimum peak at that delay on the",
                    decimal(z["quantum_ma"]),
                    "mA grid.",
                )
            else:
                print("  The delay is minimal over continuous divisible schedules.")
        else:
            print(
                "  Minimum delay is between",
                z["delay_lower_slots"],
                "and",
                z["delay_slots"],
                "slots.",
            )
    if z.get("obstruction"):
        x = z["obstruction"]
        if "due_pc" in x:
            print(
                f"  With {x['through']} slots of delay, slot {x['slot']} needs {decimal(x['due_pc'])} pC, but at most {decimal(x['maximum_pc'])} pC can arrive."
            )
        else:
            print(
                f"  Through {x['through']} slots of delay every schedule admits a peak of at least {number(x['at_least_mv'])} mV."
            )
    if z.get("outside"):
        layer = z["outside"]
        print(
            f"  Excess slope above {layer['above_ma']} mA   {layer['slope_ohm']}"
            + (" ohm" if layer["slope_ohm"] != "unbounded" else "")
        )
    if z["status"] == "unresolved":
        print("  No complete revision or impossibility proof was found.")
    print(" ", z["scope"])


def run(a):
    s = read_job(a.spec)
    args = dict(spec=s)
    for key in ACTIONS[a.cmd][1][1:]:
        if key == "report":
            args[key] = capture(args["certificate"], a.report, a.reference, a.approval)
        elif key != "directory":
            args[key] = read(getattr(a, key))
    if a.cmd == "trace-spice":
        from .trace_spice import export

        report = export(**args, directory=a.directory, run=a.simulate)
        print(
            "Simulated" if a.simulate else "Exported",
            len(report["events"]),
            "circuits in",
            a.directory,
        )
        return 0
    if a.cmd == "trace":
        args["rounds"] = a.rounds
    if a.cmd == "retime":
        args["ask"] = dict(
            max_delay_slots=a.delay,
            finish_slot=len(s["load_ma"]) if a.finish is None else a.finish,
            peak_ma=a.peak_ma if a.peak_ma is not None else str(max(map(q, s["load_ma"]))),
        )
        require(
            (a.above_ma is None) == (a.slope_ohm is None), "Supply both --above-ma and --slope-ohm"
        )
        if a.above_ma is not None:
            args["ask"]["outside"] = dict(above_ma=a.above_ma, slope_ohm=a.slope_ohm)
        if a.quantum_ma is not None:
            args["ask"]["quantum_ma"] = a.quantum_ma
    try:
        doc = dispatch(a.cmd, args)
    except ModuleNotFoundError as e:
        if e.name in ("scipy", "numpy"):
            raise ImportError(
                "Search requires NumPy and SciPy. Install the package with python3 -m pip install . or use trace-check with an existing receipt."
            ) from e
        raise
    z = doc if a.cmd.endswith("-check") else doc.get("result", doc)
    if a.cmd == "trace-update":
        s = doc["spec"]
        z = doc["certificate"]["result"]
    if a.cmd == "trace-update-check":
        s = args["child"]["spec"]
    folder = getattr(a, "out", None)
    if folder:
        if a.cmd == "trace":
            bundle(folder, s, doc)
        elif a.cmd == "trace-update":
            bundle(
                folder,
                s,
                doc["certificate"],
                {"update.json": doc, "observation.json": args["report"]},
            )
        else:
            save_repair(folder, args["ask"], doc)
    if a.json:
        sys.stdout.buffer.write(encode(doc))
    else:
        if a.cmd.startswith("retime"):
            summary_retime(z)
        else:
            describe(s, z)
        if folder:
            print("  Files", folder)
    require(z.get("status"), "Missing status")
    return int(a.gate and z["status"] != "verified")
