"""Qualification of a deferred load under a previously hidden series law."""

from __future__ import annotations

import sys

from .io import encode, q, read, sha, write
from .operations import dispatch
from .trace_files import csv_data, decimal, read_job, save


def register(sub):
    for name, text in [
        ("calibrate", "Find the least current range for a charge-preserving revision"),
        ("calibrate-check", "Replay the exact current price and lower bound"),
        ("calibrate-read", "Check a physical or simulated report, then test the revision"),
        ("calibrate-attack", "Expose the two worlds defeating a smaller test range"),
    ]:
        p = sub.add_parser(name, help=text, description=text)
        for key in ("spec", "certificate", "ask"):
            p.add_argument(key)
        if name != "calibrate":
            p.add_argument("document")
        if name == "calibrate-attack":
            p.add_argument("command_ma")
        if name == "calibrate-read":
            p.add_argument("report")
        p.add_argument("--json", action="store_true")
        if name == "calibrate-read":
            p.add_argument(
                "--gate",
                action="store_true",
                help="Exit 1 unless the proposed schedule itself is verified",
            )
        if name != "calibrate-check":
            p.add_argument("--out", help="Folder for planning or file for an observation or attack")


def describe(z):
    print(z["status"].upper(), "  ·  calibration range")
    if z.get("reason"):
        print(" ", z["reason"])
    if z.get("request"):
        a = z["request"]
        print(
            "  Minimum command  ",
            decimal(a["command_ma"]),
            "mA   ·   1 slot from rest   ·  cost",
            a["cost_slots"],
            "slots with reset",
        )
        print("  Delivered range  ", " to ".join(map(decimal, a["delivered_ma"])), "mA")
        print(
            "  Check the measured mean voltage against",
            decimal(a["upper_ohm"]),
            "times delivered mA +",
            decimal(a["offset_mv"]),
            "mV.",
        )
        print("  The resulting schedule is contingent on the reading.")
    elif z.get("minimum_command_ma") == "infinite":
        print("  No finite peak guarantees the requested schedule class.")
    elif z.get("minimum_command_ma"):
        print("  Need at least", decimal(z["minimum_command_ma"]), "mA under the command grid.")
    elif z["status"] == "no_test":
        print("  The revised load fits the existing linear band.")
    if z.get("price_scope") == "instrument_grid" and z.get("obstruction"):
        print(
            "  Tested grid is insufficient through", decimal(z["obstruction"]["through_ma"]), "mA"
        )
    elif z.get("obstruction"):
        c = z["obstruction"]
        print(
            f"  At slot {c['slot']}, cheaper tests leave a capacity of at most {decimal(c['at_most_pc'])} pC for {decimal(c['required_pc'])} pC due."
        )
    print("  Assumes convex excess drop and calibrated current readback. No instrument authority.")


def run(a):
    names = ("certificate", "ask", "document", "report")
    args = {k: read(getattr(a, k)) for k in names if hasattr(a, k)}
    args["spec"] = read_job(a.spec)
    if a.cmd == "calibrate-attack":
        args["command_ma"] = a.command_ma
    obj = dispatch(dict(op=a.cmd, args=args))
    z = obj["result"] if a.cmd == "calibrate" else obj
    where = getattr(a, "out", None)
    if where:
        if a.cmd == "calibrate":
            files = {"qualification.json": obj, "requirements.json": args["ask"]}
            if z.get("request"):
                files["return-template.json"] = dict(
                    format="fork.calibration-reading/1",
                    parent=sha(obj),
                    reference="",
                    delivered_ma=None,
                    drop_mv=None,
                )
            if z.get("schedule_ma"):
                filename = "contingent.csv" if z["status"] != "no_test" else "revised.csv"
                files[filename] = csv_data(
                    ("slot", "current_ma"),
                    [[j, decimal(v)] for j, v in enumerate(z["schedule_ma"], 1)],
                )
            save(where, files)
        else:
            write(where, obj)
    if a.json:
        sys.stdout.buffer.write(encode(obj))
    elif a.cmd == "calibrate-read":
        print(z["status"].upper(), "  ·  qualification reading")
        if z.get("reason"):
            print(" ", z["reason"])
        if "worst_bound_mv" in z:
            from .spectral import up

            print("  Revised peak at most", decimal(up(q(z["worst_bound_mv"]), 10**5)), "mV")
            print("  Linear-only explanation excluded", z["linear_excluded"])
            if z.get("recovery"):
                c = z["recovery"]
                print(
                    "  Alternative schedule",
                    c["status"],
                    "  minimum delay",
                    c.get("minimum_delay_slots", "unavailable"),
                )
        print("  Remaining budget", z["remaining_slots"], "slots")
    elif a.cmd == "calibrate-attack":
        print("ADVERSARIAL PAIR   ·   same kernel, with and without an extra series drop")
        print(
            "  Below",
            decimal(z["delivery_cap_ma"]),
            "mA, differences are at most",
            decimal(z["maximum_overlap_mv"]),
            "mV.",
        )
        print(
            "  The next schedule level",
            decimal(z["first_excluded_ma"]),
            "mA can violate the requirement.",
        )
    else:
        describe(z)
    return int(getattr(a, "gate", False) and z.get("status") != "verified")
