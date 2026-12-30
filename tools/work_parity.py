"""A matched-duration exposure control and an explicit missing upper proof."""

from __future__ import annotations

from fork.io import Q, plain, q, read, require, sha
from fork.work import dot, from_rows, parse
from fork.work_check import certify, check
from fork.work_design import plan

from .work_cases import E, R, artifact, problem


def run(generate=False):
    # The unconstrained optimizer selects a shorter tied plan. Rescale both
    # original coded probes for a direct comparison at equal total duration.
    old = read(E / "certificate.json")["proof"]
    spec = read(E / "fixed-noise/spec.json")
    ref = read(E / "fixed-replay/certificate.json")
    other = read(E / "fixed-replay/spec.json")
    check(other, ref)
    batch = [dict(id=d["id"], drive=[q(v) / 4 for v in d["drive"]]) for d in old["batch"]]
    weights = {d["id"]: 2 for d in batch}
    pair = read(E / "fixed-noise/certificate.json")["proof"]["radius_pair"]
    matched = certify(
        spec,
        dict(batch=batch, example=old["example"], weights=weights, attacks=[], radius_pair=pair),
    )
    artifact(E / "fixed-noise/matched.json", matched, generate)
    check(spec, matched)
    rows = {}
    for k, s, z in (("coded", spec, matched), ("signed_replay", other, ref)):
        reports = from_rows(parse(s), z["proof"]["batch"])
        exposure = [dot(j.drive, j.drive) for j in reports]
        radius = q(z["result"]["estimator"]["radius_pj"])
        length = sum(j.cost for j in reports)
        require(
            exposure == [Q(49, 4)] * 2
            and length == 392
            and radius == Q(598, 125)
            and z["result"]["globally_minimum_radius"],
            "Unequal totals",
        )
        rows[k] = dict(energy_units=exposure, duration_slots=length, radius_pj=radius, proof=sha(z))
    x = dict(
        problem(),
        id="missing-upper",
        history=[],
        target=[1, 2],
        max_slots=4,
        family="listed",
        limit_pj=40,
        guard_pj=10,
        budget_slots=12,
        actions=[
            dict(id="single", permitted=True, reason="One simulated slot", drive=[1], extra_slots=0)
        ],
    )
    y = plan(x)
    result = check(x, y)
    require(
        result["status"] == "unresolved"
        and result["buy"] == []
        and result["sufficient_slots"] is None,
        "Missing uncertainty warning",
    )
    artifact(E / "unresolved/spec.json", x, generate)
    artifact(E / "unresolved/certificate.json", y, generate)
    out = plain(
        dict(
            format="fork.parity/1",
            schedules=rows,
            open_case=result["status"],
            scope="Two 196-slot probes per rule. Equal total squared current and fixed acquisition error. Price of margin separation is a different question.",
        )
    )
    artifact(R / "parity.json", out, generate)
    return out


if __name__ == "__main__":
    import argparse

    a = argparse.ArgumentParser()
    a.add_argument("--save", action="store_true")
    print(run(a.parse_args().save))
