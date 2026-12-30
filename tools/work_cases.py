"""Reproduce the finite-work experiments and independent ngspice comparisons."""

from __future__ import annotations

import argparse

from fork.io import Q, plain, q, read, require, sha, write
from fork.work import FORMAT, coefficients, from_rows, line, matches, parse, work
from fork.work_check import check, check_readout
from fork.work_codes import designs, example
from fork.work_design import plan, readout

from .cases import ROOT
from .work_records import validate_row

E = ROOT / "examples/work"
R = ROOT / "results/work"
REPLAY = (1, 2, 4, 2, 0, -1, 1, -2, 1, 4, 0, 0, 1, -2, -2, -1)


def problem():
    x = example()
    return dict(
        format=FORMAT,
        id="reflection",
        source="synthetic",
        reference="Analytical drive trial, simulated error-bounded pilot",
        condition="Zero initial state, identical slot timing, repeatable series perturbation",
        target=list(x),
        peak_ma=10,
        slot_ns=3,
        limit_pj=245,
        guard_pj="0.3",
        drift_ohm=0,
        fixed_error_pj=1,
        per_slot_error_pj="0.001",
        family="all_signed",
        max_slots=196,
        reset_slots=0,
        budget_slots=392,
        reason="Offline simulation only. Signed peak-normalized probes with ideal resets.",
        history=[
            dict(
                id="pilot",
                drive=[str(Q(v, 4)) for v in x],
                work_pj="15.3125",
                error_pj="1.049",
                reference="Synthetic peak-limited original, rounded with a bounded error",
            )
        ],
        actions=[],
    )


def replay_problem():
    return dict(
        problem(),
        id="limited-replay",
        target=list(REPLAY),
        history=[],
        reference="Synthetic sixteen-slot variable amplitude demand",
        reason="Simulation of a replay-only source using signed gain per whole block",
        family="replay",
        limit_pj=5 * sum(x * x for x in REPLAY),
        guard_pj="1.3",
        max_slots=256,
        budget_slots=512,
    )


def catalogue():
    proposals = designs(parse(problem()))
    actions = [
        dict(
            id=z.key,
            drive=plain(z.drive),
            permitted=True,
            extra_slots=0,
            reason="Allowed simulator query",
        )
        for pair in proposals
        for z in pair
    ]
    actions.append(
        dict(actions[-1], id="unavailable", permitted=False, reason="Reserved acquisition")
    )
    return actions


def scenarios():
    spec = problem()
    yield "stationary", spec
    yield "same-budget", dict(spec, family="replay")
    yield "short", dict(spec, budget_slots=391)
    yield "critical", dict(spec, drift_ohm="1/9000")
    yield "below", dict(spec, drift_ohm="1/10000")
    yield "blocks", replay_problem()
    yield "listed", dict(spec, family="listed", actions=catalogue(), guard_pj=2, drift_ohm="1/5")
    yield "listed-blind", dict(spec, family="listed", actions=catalogue(), guard_pj=2, drift_ohm=1)


def port(gamma, lag=7):
    return plain(dict(series_ohm=0, lines=[line(Q(50), gamma, lag)], drift_ohm=[]))


def example_files(spec, certificate):
    p = parse(spec)
    tests = from_rows(p, certificate["proof"]["batch"])
    for name, d in (("pass", Q(-1, 10)), ("fail", Q(1, 10))):
        device = port(d)
        z = coefficients(p, device)
        require(matches(p, z, p.history), "Simulated cable fails to match the pilot")
        obs = dict(
            format="fork.work-reports/1",
            certificate=sha(certificate),
            reference=f"Synthetic terminated-line {name} reports rounded to 0.001 pJ",
            work_pj={r.key: str(round(work(p, z, r), 3)) for r in tests},
        )
        # Neither the hidden line nor its target is passed to the estimator.
        signed = readout(spec, certificate, obs)
        v = check_readout(spec, certificate, obs, signed)
        lo, hi = map(q, v["interval_pj"])
        actual = work(p, z, p.desired)
        require(
            lo <= actual <= hi and v["status"] == ("verified" if name == "pass" else "falsified"),
            "Different cable outcome",
        )
        yield name, dict(port=device, reports=obs, readout=signed), dict(target_pj=str(actual), **v)


def artifact(path, v, generate):
    if generate:
        write(path, v)
    require(sha(read(path)) == sha(v), "Different evidence at " + path.name)


def run(generate=False):
    stats = {}
    outcomes = {}
    for case, spec in scenarios():
        folder = E if case == "stationary" else E / case
        certificate = plan(spec)
        z = check(spec, certificate)
        artifact(folder / "spec.json", spec, generate)
        artifact(folder / "certificate.json", certificate, generate)
        summary = {
            k: z[k]
            for k in (
                "minimum_slots",
                "adaptive_lower_slots",
                "sufficient_slots",
                "status",
                "globally_minimum_radius",
                "fixed_batch_radius_sharp",
                "estimator",
                "buy",
            )
        }
        stats[case] = dict(
            **summary,
            proof=sha(certificate),
            pairs=len(certificate["proof"]["attacks"]),
            floor_pj=z["fundamental"]["uniform_radius_lower_pj"],
        )
        if case == "stationary":
            for key, block, values in example_files(spec, certificate):
                for name, v in block.items():
                    artifact(folder / key / (name + ".json"), v, generate)
                outcomes[key] = values
        print(
            case,
            z["status"],
            "minimum",
            z["minimum_slots"],
            "radius",
            z["estimator"]["radius_pj"],
            flush=True,
        )
    ratio = q(stats["same-budget"]["floor_pj"]) / q(stats["stationary"]["floor_pj"])
    base = q(stats["blocks"]["floor_pj"])
    require(ratio == 16 and base == Q(157, 125), "Precision ratios differ")
    summary = plain(
        dict(
            format="fork.work-study/1",
            scenarios=stats,
            cables=outcomes,
            equal_duration_ratio=ratio,
            block_ratio=Q(2032, 125) / base,
            scope="Synthetic analytical trials. Deterministic worst-case uncertainty, not realized error or hardware performance.",
        )
    )
    artifact(R / "summary.json", summary, generate)
    return summary


def trials():
    s, z = read(E / "spec.json"), read(E / "certificate.json")
    check(s, z)
    for label in ("pass", "fail"):
        yield label, s, z, read(E / label / "port.json")
    for k, examples in enumerate(z["result"]["fundamental"]["pairs"]):
        for key, obj in examples.items():
            yield "echo" + str(k) + "-" + key, s, z, obj
    for name in ("critical", "blocks"):
        spec = read(E / name / "spec.json")
        obj = read(E / name / "certificate.json")
        check(spec, obj)
        for key, network in obj["result"]["fundamental"]["pairs"][0].items():
            yield name + "-" + key, spec, obj, network


def spice(replay=False, generate=False):
    from fork.work_spice import netlist, simulate

    path = R / "transients.json"
    old = read(path) if not generate else None
    rows = {}
    worst = Q(0)
    for trial, s, z, network in trials():
        p = parse(s)
        coeff = coefficients(p, network)
        tasks = (p.desired, *p.history, *from_rows(p, z["proof"]["batch"]))
        for a in tasks:
            key = trial + "/" + a.key
            deck = netlist(s, network, a)
            ref = work(p, coeff, a)
            if generate or replay:
                local = simulate(s, network, a)
                print(key, local["ngspice_pj"], "pJ", flush=True)
                require(
                    abs(q(local["ngspice_pj"]) - ref) < Q(1, 10000), "Fresh simulation mismatch"
                )
            saved = local if generate else old["records"][key]
            delta = abs(q(saved["ngspice_pj"]) - ref)
            validate_row(saved, deck, ref)
            rows[key] = saved
            worst = max(worst, delta)
    table = dict(
        format="fork.transient-work/1",
        count=len(rows),
        records=rows,
        max_absolute_error_pj=str(worst),
        scope="Generated lines and resistors in ngspice. Printed work rounded to ten places in pJ. No hardware.",
    )
    artifact(path, table, generate)
    print(
        len(rows), "delay and resistance simulation comparisons, max pJ", float(worst), flush=True
    )
    return table


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--save", action="store_true", help="Write missing deterministic artifacts")
    a.add_argument("--spice", action="store_true", help="Run a fresh time-domain comparison")
    a.add_argument("--transients-only", action="store_true")
    z = a.parse_args()
    if not z.transients_only:
        run(z.save)
    if z.spice or not z.save:
        spice(z.spice, z.save)
