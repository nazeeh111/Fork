"""Check which apparent gains survive equal exposure or out-of-band model error."""

from __future__ import annotations

import argparse

from fork.io import Q, q, read, require, sha, write
from fork.work import coefficients, dot, from_rows, parse, work
from fork.work_check import check, check_readout
from fork.work_design import plan
from fork.work_spice import netlist, simulate
from fork.work_stress import check as check_stress
from fork.work_stress import response, stress

from .work_cases import E, R, artifact, catalogue, problem
from .work_records import validate_row


def scenarios():
    s = problem()
    yield "exposure", dict(s, max_squared_sum="49/4")
    for name, mode in (("fixed-noise", "all_signed"), ("fixed-replay", "replay")):
        yield (
            name,
            dict(
                s, family=mode, max_squared_sum="49/4", fixed_error_pj="1.196", per_slot_error_pj=0
            ),
        )
    for d in ("1/8", "1/6", "9/50"):
        yield (
            "listed-" + d.replace("/", "-"),
            dict(s, guard_pj=2, family="listed", actions=catalogue(), drift_ohm=d),
        )
    yield "ambiguous", dict(s, max_slots=98, budget_slots=98, guard_pj="0.6", reset_slots=20)
    yield (
        "needs-more",
        dict(
            s,
            max_slots=196,
            budget_slots=392,
            guard_pj="5",
            reset_slots=20,
            family="listed",
            actions=[
                dict(
                    id="x",
                    permitted=True,
                    reason="Simulated sensor",
                    drive=[1, 1, 1],
                    extra_slots=0,
                )
            ],
        ),
    )


def supplementary(generate=False):
    rows = {}
    for case, spec in scenarios():
        where = E / case
        doc = plan(spec)
        result = check(spec, doc)
        artifact(where / "spec.json", spec, generate)
        artifact(where / "certificate.json", doc, generate)
        estimator = result["estimator"]
        probes = from_rows(parse(spec), doc["proof"]["batch"])
        rows[case] = dict(
            status=result["status"],
            rivals=len(result["cuts"]),
            minimum_slots=result["minimum_slots"],
            lower_slots=result["adaptive_lower_slots"],
            sufficient_slots=result["sufficient_slots"],
            radius_pj=estimator["radius_pj"] if estimator else None,
            floor_pj=result["fundamental"]["uniform_radius_lower_pj"],
            exposure=[dot(a.drive, a.drive) for a in probes],
            digest=sha(doc),
        )
        print(case, result["status"], result["minimum_slots"], rows[case]["radius_pj"], flush=True)
    require(
        rows["fixed-noise"]["floor_pj"]
        == rows["fixed-replay"]["floor_pj"]
        == rows["fixed-noise"]["radius_pj"]
        == rows["fixed-replay"]["radius_pj"]
        == "598/125",
        "Equal-exposure control changed",
    )
    require(rows["listed-1-6"]["minimum_slots"] == 196, "Price change")
    return rows


def inputs():
    return [
        read(E / (name + ".json"))
        for name in ("spec", "certificate", "pass/reports", "pass/readout")
    ]


def expanded(make=False):
    args = inputs()
    check_readout(*args)
    out = {}
    for name, k in (("nominal", 0), ("finite", 10), ("free", "unbounded"), ("tight", "28256/3525")):
        doc = stress(*args, slope=k)
        result = check_stress(*args, doc, slope=k)
        artifact(E / "pass" / (name + ".json"), doc, make)
        out[name] = dict(
            slope=k,
            **{
                key: result[key]
                for key in (
                    "status",
                    "interval_pj",
                    "basis_points",
                    "maximum_certified_slope_ohm",
                    "maximum_slope_sharp",
                    "setting_sharp",
                    "work_per_ohm_pj",
                    "sharp_base",
                    "opposition",
                    "base_witness_pj",
                    "expanded_witness_pj",
                )
            },
        )
    require(
        out["finite"]["sharp_base"] == [True, True]
        and out["finite"]["basis_points"] == 9932
        and out["tight"]["status"] == "verified"
        and out["free"]["basis_points"] == 2500,
        "Hidden constitutive law changed",
    )
    return out


def reproduce(make=False, spice=False):
    s, z, *_ = inputs()
    p = parse(s)
    doc = read(E / "pass/finite.json")
    check_stress(*inputs(), doc, slope=10)
    where = R / "sector"
    port = doc["result"]["port"]
    table = {}
    active = from_rows(p, z["proof"]["batch"])
    for a in (p.desired, *p.history, *active):
        for k in (0, 10):
            key = a.key + "-" + str(k)
            old = where / (key + ".json")
            deck = netlist(s, port, a, slope=k)
            if make or spice:
                measurement = simulate(s, port, a, slope=k)
                if make:
                    write(old, measurement)
            data = read(old)
            value = work(p, coefficients(p, port), a)
            if a.key == "target":
                value += k * response(p)
            validate_row(data, deck, value)
            if spice:
                require(
                    abs(q(measurement["ngspice_pj"]) - value) < Q(1, 100000), "New simulation gap"
                )
            table[key] = data["ngspice_pj"]
    for a in (*p.history, *active):
        require(
            abs(q(table[a.key + "-0"]) - q(table[a.key + "-10"])) < Q(1, 100000),
            "Changed allowed reading",
        )
    require(
        q(table["target-0"]) < p.limit < q(table["target-10"]),
        "Simulation failed to reverse the decision",
    )
    print("Eight hidden-law comparisons at requested and original peaks", flush=True)
    return table


def run(make=False, spice=False):
    row = supplementary(make)
    stress = expanded(make)
    physical = reproduce(make, spice)
    report = dict(
        format="fork.work-controls/1",
        profiles=row,
        sector=stress,
        ngspice_pj=physical,
        scope="Analytical and simulated exposure controls. The workload was explicitly constructed. The physical assumptions are conditional.",
    )
    artifact(R / "controls.json", report, make)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--save", action="store_true")
    p.add_argument("--spice", action="store_true")
    args = p.parse_args()
    print("Limits", sha(run(args.save, args.spice)))
