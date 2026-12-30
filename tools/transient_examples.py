"""A reproducible unknown-order port challenge with a numerical replay."""

from __future__ import annotations

import argparse
from fractions import Fraction as F
from hashlib import sha256

from fork import check_trace, verify_trace
from fork.io import plain, q, read, require, sha, write
from fork.trace import current, parse, response, unpack
from fork.trace_flow import advance, verify_update
from fork.trace_spice import deck, simulate

from .cases import ROOT

E = ROOT / "examples/transient"
R = ROOT / "results/transient"


def tasks():
    x = [4, 9, 14, 7, 0, 26, 14, 7, 14, 6, 3, 16]
    conditions = dict(
        peak_ma=6,
        signed=False,
        error_mv="0.2",
        delivery_ma="0.002",
        quantum_ma="0.001",
        max_slots=12,
        reset_slots=2,
        budget_slots=20,
        permitted=True,
        reason="Simulation only",
    )
    for name, claim, changes in [
        ("peak", dict(metric="peak_mv", limit=20, guard=13), {}),
        (
            "work",
            dict(metric="work_pj", limit=65, guard=15),
            dict(quantum_ma="0.01", delivery_ma="0.02"),
        ),
        ("sample", dict(metric="sample_mv", slot=12, limit=17, guard=6), dict(signed=True)),
        (
            "short",
            dict(metric="sample_mv", slot=12, limit=10, guard=2),
            dict(signed=True, max_slots=6),
        ),
        ("over", dict(metric="peak_mv", limit=20, guard=13), dict(budget_slots=5)),
        ("conflict", dict(metric="peak_mv", limit=20, guard=13), {}),
    ]:
        yield (
            name,
            dict(
                format="fork.trace/1",
                id="arbitrary",
                source="synthetic",
                slot_ns=100,
                condition="Held current, zero-state passive one-port, slot means only",
                reference="Designed small challenge with two known voltage readings",
                load_ma=x,
                claim=claim,
                history=[
                    dict(
                        id="step",
                        current_ma=[10, 0],
                        drop_mv=[5, 14 if name == "conflict" else 1],
                        error_mv="0.05",
                        reference="Two constructed measurements",
                    )
                ],
                fixture=dict(conditions, **changes),
            ),
        )


def reports(spec, d, side):
    p = parse(spec)
    port = unpack(p, d["proof"][side])
    captures = []
    for req in d["result"]["plan"]["requests"]:
        given = current(req["current_ma"])
        delivered = [k - min(k, p.fixture.delivery / 2) if k > 0 else k for k in given]
        captures.append(
            dict(delivered_ma=delivered, drop_mv=[round(v, 5) for v in response(delivered, port)])
        )
    return plain(
        dict(
            format="fork.trace-observation/1",
            parent=sha(d),
            reference="Simulated " + side + " response with known delivered waveform",
            captures=captures,
        )
    )


def run(*, generate=False, rebuild=False, spice=False):
    summary = {}
    for name, s in tasks():
        folder = E / name
        if generate:
            write(folder / "spec.json", s)
            if not (folder / "proof.json").exists():
                write(folder / "proof.json", verify_trace(s))
        require(read(folder / "spec.json") == s, "Changed challenge")
        doc = read(folder / "proof.json")
        result = check_trace(s, doc)
        proposal = result["plan"]
        stats = dict(
            status=result["status"],
            plan=proposal["status"],
            minimum=proposal["minimum_slots"],
            interval=result.get("interval"),
            document=sha(doc),
        )
        if rebuild:
            fresh = verify_trace(s)
            verdict = check_trace(s, fresh)
            require(verdict["status"] == result["status"], "Review different proposed proof")
        if proposal["status"] == "request":
            for key in ("light", "heavy"):
                trial = reports(s, doc, key)
                if generate:
                    write(folder / (key + ".json"), trial)
                    if not (folder / (key + "-update.json")).exists():
                        write(folder / (key + "-update.json"), advance(s, doc, trial))
                require(trial == read(folder / (key + ".json")), "Changed observation")
                update = read(folder / (key + "-update.json"))
                child = verify_update(s, doc, trial, update)
                stats[key] = dict(
                    status=child["status"],
                    interval=child.get("interval"),
                    spent=update["spent_slots"],
                )
                if rebuild:
                    check_trace(update["spec"], verify_trace(update["spec"]))
        if name == "work":
            p = parse(s)
            comparisons = {}
            for side in ("light", "heavy", "passing", "failing"):
                bank = doc["proof"]
                bank = (bank if side in bank else bank["obstruction"])[side]
                model = unpack(p, bank)
                for j, x in enumerate(
                    [
                        p.load,
                        current(s["history"][0]["current_ma"]),
                        current(proposal["requests"][0]["current_ma"]),
                    ]
                ):
                    label = f"{side}-{j}"
                    f = R / "spice" / (label + ".json")
                    if generate and not f.exists():
                        write(f, simulate(p, bank, x))
                    archived = read(f)
                    for row in [archived, simulate(p, bank, x)] if spice else [archived]:
                        require(
                            row["deck"] == sha256(deck(p, bank, x)).hexdigest()
                            and type(row["points"]) is int
                            and row["points"] > 100 * len(x)
                            and row["exit"] == 0,
                            "Wrong modal network or transient count",
                        )
                        gap = max(
                            abs(q(a) - b)
                            for a, b in zip(row["ngspice_mv"], response(x, model), strict=True)
                        )
                        require(
                            gap < F(1, 5000) and abs(q(row["max_error_mv"]) - gap) < F(1, 10**11),
                            "Inconsistent modal comparison",
                        )
                    comparisons[label] = sha(archived)
            stats["simulations"] = comparisons
        summary[name] = stats
        print(
            "Ports",
            name,
            stats["status"],
            stats["plan"],
            stats["minimum"],
            stats.get("light", {}).get("status"),
            stats.get("heavy", {}).get("status"),
            flush=True,
        )
    if generate:
        write(R / "summary.json", summary)
    from bench.receipt_pins import pinned

    require(pinned("modal", read(R / "summary.json")) == summary, "Changed transient outputs")
    return summary


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--save", action="store_true")
    a.add_argument("--search", action="store_true")
    a.add_argument("--spice", action="store_true")
    opt = a.parse_args()
    run(generate=opt.save, rebuild=opt.search, spice=opt.spice)
