"""Turn a cold qualification into an advisory check for memory effects."""

from __future__ import annotations

import sys
from pathlib import Path

from . import carryover
from .io import encode, q, read, require
from .qualify_cli import schedule_csv
from .scope import expand_returns
from .spectral import up
from .trace_files import decimal, read_job, save


def register(sub):
    for cmd, description in [
        ("revisit", "Choose workload histories to replay under a weaker memory model"),
        ("revisit-check", "Recheck a matched-history decision and its experiment count"),
        ("carryover", "Check a cold qualification against hidden recovery dynamics"),
        ("carryover-check", "Replay a carryover proof against its inputs and readings"),
    ]:
        a = sub.add_parser(cmd, help=description, description=description)
        a.add_argument("job", type=Path, help="Original job with spec.json and requirements.json")
        if cmd.startswith("revisit"):
            a.add_argument(
                "--fixture", type=Path, help="Matched-prefix grant (defaults to JOB/revisit.json)"
            )
            a.add_argument("--prior", type=Path, help="Earlier terminal carryover decision")
            a.add_argument(
                "--prior-returns", type=Path, help="Earlier raw contrast returns, if any"
            )
        if cmd.endswith("-check"):
            a.add_argument("document", type=Path, help="Saved history decision")
            export_mode = a.add_mutually_exclusive_group()
            export_mode.add_argument(
                "--models",
                type=Path,
                help="Export two compatible, executable responses and their predictions",
            )
            export_mode.add_argument(
                "--check-models",
                type=Path,
                help="Check previously exported models and predictions against the original evidence",
            )
        else:
            a.add_argument("--out", type=Path, help="New decision directory")
            a.add_argument(
                "--using", type=Path, help="Previous carryover decision for the next paid contrast"
            )
        a.add_argument("--base", type=Path, help="Cold decision.json (defaults to JOB/cold.json)")
        a.add_argument(
            "--menu", type=Path, help="Original cold meter menu if the decision used one"
        )
        a.add_argument(
            "--reading", type=Path, help="Original cold measurement or waveform manifest"
        )
        a.add_argument(
            "--probes", type=Path, help="Permitted differential tests (defaults to JOB/probes.json)"
        )
        a.add_argument("--returns", type=Path, help="Cumulative paid contrast returns")
        a.add_argument("--profile", type=Path, help="Check the precise CSV proposed for use")
        a.add_argument("--json", action="store_true")
        a.add_argument("--gate", action="store_true", help="Exit zero only for a verified revision")


def describe(spec, z):
    lines = [f"{z['status'].upper()}    {spec['id']}  ·  {z['source']}  ·  recovery after a burst"]

    def cost(n):
        unit = (
            {"credits": "credit", "contrasts": "contrast"}.get(z["unit"], z["unit"])
            if q(n) == 1
            else z["unit"]
        )
        return f"{decimal(n)} {unit}"

    if z.get("model"):
        title = "Independent histories" if z["model"] == "independent" else "Ordered histories"
        lines.append(
            f"{title}   ·   reference may use {decimal(100 * q(z['service_fraction']))}% of each slot's headroom"
        )
        if z["prior"]:
            c = z["prior"]
            lines.append(
                f"Earlier stage    {c['status']}   ·   {c['contrasts']} measured, {c['spent']} {c['unit']} spent separately"
            )
    if z["cold_upper_mv"]:
        lines.append(
            f"Cold bound    {decimal(up(max(map(q, z['cold_upper_mv'])), 100000))} mV"
            f"   ·   ceiling {decimal(z['limit_mv'])} mV"
        )
    if z["cold_contact"]["status"] == "recovered":
        lines.append("A tighter instantaneous response fits the pilot and all cold measurements.")
    if z.get("minimum_cost") is not None:
        selection = " then ".join(z["tests"]) or "no extra measurement"
        lines.append(f"Minimum worst-case cost    {cost(z['minimum_cost'])}   ·   {selection}")
    if z.get("phase") == "opportunity":
        n = z["spent_on_reference"]
        lines.append(
            f"Optional follow-up    {n} spent on the reference plan, {z['additional']} afterward"
        )
        if "possible_minimum" in z:
            lines.append(
                f"Best possible remaining count    {cost(z['possible_minimum'])} if readings are favorable"
            )
    if "uncovered_slots" in z:
        lines.append("Uncovered slots    " + ", ".join(map(str, z["uncovered_slots"])))
    if "charge_scope" in z:
        lines.append("Charge includes both prefix arms and both read holds.")
        if (lower := z.get("charge_lower_bound")) and lower["max_prefix_quanta"] > 0:
            slot = lower["alternative"]["slot"]
            lines.append(
                f"Tests costing at most {decimal(lower['max_charge_pc'])} pC each can all miss a failure at slot {slot}."
            )
    if z.get("challenge"):
        c = z["challenge"]
        witness = c["alternative"]
        rs = ", ".join(decimal(r) for r, _ in witness["retention_mass"])
        group = " + ".join(c["tests"]) or "cold evidence alone"
        lines.append(
            f"Insufficient    {group}   ·   can fail at slot {witness['slot']}   ·   retention {rs}"
        )
    if z.get("excluded"):
        lines.append("Excluded    " + ", ".join(f"{k} ({v})" for k, v in z["excluded"].items()))
    if "spent" in z:
        lines.append(f"Spent    {cost(z['spent'])}   ·   {cost(z['remaining'])} remaining")
    if z.get("alternative"):
        w = z["alternative"]
        lines.append(
            f"Possible violation    slot {w['slot']}   ·   {decimal(w['drop_mv'][w['slot'] - 1])} mV"
        )
    if z.get("request"):
        r = z["request"]
        seq = "  ".join(map(decimal, r["prefix_ma"]))
        lines.extend(
            [
                f"Next    {r['id']}   ·   {cost(r['cost'])}   ·   condition at {seq} mA, read at {decimal(r['read_ma'])} mA",
                f"Three arms from rest    combined minus prefix alone minus read alone, ±{decimal(r['error_mv'])} mV",
            ]
        )
    if z.get("verified_profile_ma"):
        lines.append(
            f"With memory    peak slot mean at most {decimal(up(q(z['peak_bound_mv']), 100000))} mV"
        )
    if "reason" in z:
        lines.append(z["reason"])
    if z.get("model"):
        lines.append(
            "Fixed schedule. Same reset, exact holds, present drop proportional to current. No device control."
        )
    else:
        lines.append(
            "Fixed schedule. Monotone excess resistance and geometric decays. Exact holds. No device control."
        )
    return lines


def export(folder, doc, returns, lines, period):
    z = doc["result"]
    files = {"decision.json": doc, "decision.txt": ("\n".join(lines) + "\n").encode()}
    if z.get("request"):
        req = z["request"]
        files["request.json"] = dict(
            **req, parent=z["plan_id"], source=z["source"], unit=z["unit"], slot_ns=period
        )
        files["return-template.json"] = dict(
            format=carryover.RETURNS,
            parent=z["plan_id"],
            readings=[
                *(returns["readings"] if returns else []),
                dict(id=req["id"], reference="", contrast_mv=None),
            ],
        )
    if z["status"] == "verified":
        files["verified.csv"] = schedule_csv(z)
    for key in ("verified.csv", "request.json", "return-template.json"):
        p = folder / key
        require(
            key in files or not (p.exists() or p.is_symlink()), "Stale file in carryover output"
        )
    save(folder, files)


def command(a):
    spec = read_job(a.job)
    ask = read(a.job / "requirements.json")
    menu = read(a.menu) if a.menu else None
    base = read(a.base or a.job / "cold.json")
    reading = a.reading
    if not reading and not a.base and (a.job / "cold-reading.json").exists():
        reading = a.job / "cold-reading.json"
    report = expand_returns(reading, read(reading), spec, menu) if reading else None
    returns = read(a.returns) if a.returns else None
    opts = dict(menu=menu, report=report, returns=returns)
    if a.cmd.startswith("revisit"):
        from .reassessment import check

        args = (spec, ask, base, read(a.fixture or a.job / "revisit.json"))
        if a.prior:
            opts["prior"] = dict(
                document=read(a.prior),
                probes=read(a.probes or a.job / "probes.json"),
                returns=read(a.prior_returns) if a.prior_returns else None,
            )
        else:
            require(
                not (a.probes or a.prior_returns),
                "Prior evidence also requires its original decision",
            )
    else:
        from .carryover import check

        args = (spec, ask, base, read(a.probes or a.job / "probes.json"))
    if a.cmd.endswith("-check"):
        doc = read(a.document)
    else:
        if a.cmd == "revisit":
            from .reassessment_search import run
        else:
            from .carryover_search import run
        doc = run(*args, **opts, previous=read(a.using) if a.using else None)
    z = check(*args, doc, **opts)
    if a.profile:
        require(
            a.profile.is_file()
            and not a.profile.is_symlink()
            and a.profile.stat().st_size < 100000
            and a.profile.read_bytes() == schedule_csv(z),
            "Different exported current profile",
        )
    lines = describe(spec, z)
    where = getattr(a, "models", None) or getattr(a, "check_models", None)
    if where:
        from .witness import build, outputs

        pair = build(*args, doc, **opts)
        files = outputs(pair)
        if a.models:
            save(where, files)
        else:
            require(where.is_dir() and not where.is_symlink(), "Use the original model folder")
            for key, data in files.items():
                f = where / key
                raw = data if isinstance(data, bytes) else encode(data)
                require(
                    f.is_file()
                    and not f.is_symlink()
                    and f.stat().st_size == len(raw)
                    and f.read_bytes() == raw,
                    "Different executable response or prediction",
                )
        lines.append(
            "Compatible models    "
            + ("opposite outcomes" if pair["disagree_on_claim"] else "both exceed the limit")
            + f"   ·   adverse slot {pair['breach_slot']}"
        )

    if getattr(a, "out", None):
        export(a.out, doc, returns, lines, spec["slot_ns"])
    if a.json:
        sys.stdout.buffer.write(encode(doc))
    else:
        print("\n".join(lines))
    return int(a.gate and z["status"] != "verified")
