"""A job folder in, a replayable decision and at most one request out."""

from __future__ import annotations

import sys
from pathlib import Path

from .io import encode, q, read, require
from .qualification import check, run
from .spectral import up
from .trace_files import csv_data, decimal, read_job, save


def register(sub):
    for cmd in ("tradeoffs", "tradeoffs-check"):
        group = sub.add_parser(
            cmd, help="Price every allowed delay and diagnose insufficient measurements"
        )
        group.add_argument("job", type=Path)
        group.add_argument("--menu", type=Path, required=True)
        group.add_argument("--json", action="store_true")
        if cmd == "tradeoffs":
            group.add_argument("--out", type=Path)
        else:
            group.add_argument("document", type=Path)

    preview = sub.add_parser("scope", help="Check a timestamped voltage and current CSV")
    preview.add_argument("metadata", type=Path)
    preview.add_argument("waveform", type=Path)
    preview.add_argument(
        "--json", action="store_true", help="Print the full reduction and provenance"
    )

    for key, text in [
        ("qualify", "Qualify a flexible load or price the calibration needed"),
        ("qualify-check", "Verify a saved decision against the original brief"),
    ]:
        p = sub.add_parser(key, help=text, description=text)
        p.add_argument("job", type=Path, help="Folder with spec.json and requirements.json")
        p.add_argument(
            "--menu",
            type=Path,
            help="Price combinations of permitted reset measurements, with bounded current readback",
        )
        if key == "qualify":
            p.add_argument("--using", help="Existing decision that issued the request")
            p.add_argument("--out", help="Write the proof and handoff files in this directory")
        else:
            p.add_argument("document", help="Saved decision.json")
            p.add_argument(
                "--profile",
                type=Path,
                help="Also require this exported current CSV to equal the certified schedule",
            )
        p.add_argument(
            "--reading", help="A returned JSON acquisition with the original parent hash"
        )
        p.add_argument(
            "--gate", action="store_true", help="Exit 1 unless the rescheduled design is verified"
        )
        p.add_argument("--json", action="store_true")


def describe(spec, ask, doc):
    from .portfolio import FORMAT as MENU

    if doc["format"] == MENU:
        from .portfolio_cli import summary

        return summary(spec, doc["result"])
    result = doc["result"]
    p = doc["proof"]["price"]
    text = [
        f"{result['status'].upper()}    {spec['id']}  ·  {spec['source']}  ·  {spec['claim']['limit']} mV ceiling"
    ]
    if not p:
        return [*text, result["reason"]]
    price = p["result"]
    if result["linear_only_delay_slots"] is not None:
        text.extend(
            [
                f"Original load under the linear model    {result['original']}",
                f"Same charge    {decimal(result['charge_pc'])} pC   ·   shortest linear-model delay {result['linear_only_delay_slots']} slots",
            ]
        )
    if price.get("minimum_command_ma") not in (None, 0, "infinite"):
        text.append(f"Minimum calibration command    {decimal(price['minimum_command_ma'])} mA")
    if result["request"]:
        req = result["request"]
        lo, hi = map(decimal, req["delivered_ma"])
        text.extend(
            [
                f"One slot from rest    {lo} to {hi} mA delivered   ·   {req['cost_slots']} slots including reset",
                f"Check the mean drop against {decimal(req['upper_ohm'])} times delivered mA plus {decimal(req['offset_mv'])} mV.",
            ]
        )
    if price.get("price_scope") == "instrument_grid" and price.get("obstruction"):
        text.append(
            "All grid commands through "
            + decimal(price["obstruction"]["through_ma"])
            + " mA are insufficient."
        )
    elif price.get("obstruction"):
        w = price["obstruction"]
        text.append(
            f"Lower range fails at slot {w['slot']}    {decimal(w['required_pc'])} pC due, at most {decimal(w['at_most_pc'])} pC supported"
        )
    if result.get("reason"):
        text.append(result["reason"])
    measured = result.get("observation")
    if measured:
        if measured.get("reason"):
            text.append(measured["reason"])
        elif measured["linear_excluded"]:
            text.append("The new reading rules out every compatible linear core by itself.")
        if measured.get("recovery"):
            other = measured["recovery"]
            if other["status"] == "requires_delay_change":
                text.append(
                    f"A feasible alternative needs {other['minimum_delay_slots']} slots of delay, beyond this brief."
                )
            elif other["status"] == "impossible":
                text.append("No revised profile can be guaranteed by the completion deadline.")
    if result.get("verified_profile_ma"):
        v = decimal(up(q(result["peak_bound_mv"]), 100000))
        text.extend(
            [
                f"Verified revised peak    at most {v} mV",
                "Revised mA    " + "  ".join(map(decimal, result["verified_profile_ma"])),
            ]
        )
    text.append(
        f"Assumes linear response through {ask['linear_through_ma']} mA and convex excess drop beyond. Slot means only. No device control."
    )
    return text


def schedule_csv(z):
    require(
        z.get("verified_profile_ma") and z["status"] == "verified",
        "No verified schedule for this decision",
    )
    return csv_data(
        ("slot", "current_ma"),
        [[j, decimal(v)] for j, v in enumerate(z["verified_profile_ma"], 1)],
    )


def files(folder, spec, ask, doc, report=None):
    from .portfolio import FORMAT as MENU

    z = doc["result"]
    items = {"decision.json": doc}
    if doc["format"] == MENU:
        from .portfolio_cli import handoff

        items.update(handoff(z, report))
    elif z.get("request"):
        items["return-template.json"] = dict(
            format="fork.calibration-reading/1",
            parent=z["request"]["parent"],
            reference="",
            delivered_ma=None,
            drop_mv=None,
        )
        items["request.json"] = z["request"]
    if z.get("verified_profile_ma"):
        items["verified.csv"] = schedule_csv(z)
    lines = describe(spec, ask, doc)
    # Each state has its own directory. A stale request must not coexist
    # with a later verified waveform.
    items["decision.txt"] = ("\n".join(lines) + "\n").encode()
    save(folder, items)


def command(a):
    from .scope import expand_returns, reduce_capture

    if a.cmd == "scope":
        require(
            not a.waveform.is_symlink()
            and a.waveform.is_file()
            and a.waveform.stat().st_size <= 20_000_000,
            "Check local waveform",
        )
        z = reduce_capture(read(a.metadata), a.waveform.read_bytes())
        if a.json:
            sys.stdout.buffer.write(encode(z))
        else:
            print(
                f"{z['kind'].upper()}    {z['source']}    {sum(z['used'])} samples in {len(z['used'])} slots"
            )
            print(f"Pulse    {decimal(z['current_ma'])} ± {decimal(z['current_error_ma'])} mA")
            print(
                f"Mean drops in mV    {'  '.join(map(decimal, z['drop_mv']))}    ± {decimal(z['error_mv'])}"
            )
            print(f"Skipped at edges or outside window    {z['outside_or_edge']}")
            print(z["scope"])
        return 0
    spec = read_job(a.job)
    ask = read(a.job / "requirements.json")
    menu = read(a.menu) if a.menu else None
    if a.cmd in ("tradeoffs", "tradeoffs-check"):
        from . import tradeoffs
        from .io import write

        doc = tradeoffs.run(spec, ask, menu) if a.cmd == "tradeoffs" else read(a.document)
        z = tradeoffs.check(spec, ask, menu, doc)
        if getattr(a, "out", None):
            write(a.out, doc)
        if a.json:
            sys.stdout.buffer.write(encode(doc))
        elif z["status"] == "unresolved":
            print("UNRESOLVED    " + z["reason"])
        else:
            print(
                f"Fixed completion    slot {z['finish_slot']}   ·   submitted delay {z['submitted_delay']}   ·   allowance {z['budget']} {z['unit']}"
            )
            for r in z["ranges"]:
                d = str(r["first"]) if r["first"] == r["last"] else f"{r['first']}-{r['last']}"
                pay = r["minimum_credits"]
                unit = "credit" if pay == 1 and z["unit"] == "credits" else z["unit"]
                text = (
                    "no sufficient set"
                    if pay is None
                    else f"{pay} {unit}   {' + '.join(r['tests']) or 'no measurement'}"
                )
                print(f"  Delay {d:<8} {text}")
            reasons = dict(
                linear_core="Even one admissible linear core defeats every schedule.",
                exposure="Perfect readout at the guaranteed test range would still be insufficient.",
                instrument_choices="Perfect readout would suffice. The offered combinations do not.",
                budget="The cheapest sufficient set exceeds the budget.",
                available="A plan is available within the budget.",
            )
            for entry in z["diagnostics"]:
                print(f"  At delay {entry['delay']}    {reasons[entry['limiting_factor']]}")
            print("Advisory only. A changed deadline needs a revised brief. No order issued.")
        return 0
    submitted = read(a.reading) if a.reading else None
    reading = expand_returns(a.reading, submitted, spec, menu) if a.reading else None
    from . import portfolio

    args = (spec, ask, menu) if a.menu else (spec, ask)
    create, verify = (portfolio.run, portfolio.check) if a.menu else (run, check)
    if a.cmd == "qualify":
        doc = create(*args, report=reading, previous=read(a.using) if a.using else None)
    else:
        doc = read(a.document)
    decision = verify(*args, doc, report=reading)
    if getattr(a, "profile", None):
        require(
            a.profile.is_file()
            and not a.profile.is_symlink()
            and a.profile.stat().st_size < 100000
            and a.profile.read_bytes() == schedule_csv(decision),
            "Different exported current profile",
        )
    if getattr(a, "out", None):
        where = Path(a.out)
        for key in ("verified.csv", "request.json", "return-template.json"):
            target = where / key
            active = (
                decision["status"] == "verified"
                if key == "verified.csv"
                else decision["status"] == "request"
            )
            require(
                active or not (target.is_symlink() or target.exists()),
                "Stale output in decision directory",
            )
        files(a.out, spec, ask, doc, submitted)
    if a.json:
        sys.stdout.buffer.write(encode(doc))
    else:
        print("\n".join(describe(spec, ask, doc)))
    return int(a.gate and decision["status"] != "verified")
