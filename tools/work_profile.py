"""A full claim-versus-effort profile on a replay-only pulse generator."""

from __future__ import annotations

import argparse

from fork.io import Q, plain, q, read, require, sha, write
from fork.work import coefficients, from_rows, parse, work
from fork.work_attack import attack, verify
from fork.work_check import check
from fork.work_design import plan
from fork.work_spice import netlist, simulate

from .work_cases import E, R, artifact, replay_problem
from .work_records import validate_row

STEPS = (
    ("17", 26),
    ("9", 84),
    ("5", 148),
    ("3", 244),
    ("2.5", 276),
    ("2", 340),
    ("1.3", 532),
    ("1", "infinite"),
)


def contract(g):
    return dict(
        replay_problem(),
        id="block-gain",
        family="polarity",
        min_active_gain="1/2",
        guard_pj=g,
        reset_slots=10,
        budget_slots=532,
        reason="Whole copies at signed gains with magnitude between one half and one, or silence",
    )


def word(p, key, gains):
    scale = max(map(abs, p.target))
    return plain(dict(id=key, drive=[q(s) * v / scale for s in gains for v in p.target]))


def attempted(p, cert):
    # Reset costs 10. The word has eight active/silent blocks. One
    # less than the claimed minimum would permit a single run this long.
    long = word(p, "signed", [1, 1, -1, 1, -1, 1, 1, "-1/2"])
    return dict(format="fork.work-attempt/1", certificate=sha(cert), trials=[long])


def profile(make=False, *, fresh=True):
    reports = []
    for guard, expected in STEPS:
        spec = contract(guard)
        path = E / "prices" / guard.replace(".", "_")
        a = plan(spec) if fresh else read(path / "certificate.json")
        artifact(path / "spec.json", spec, make)
        artifact(path / "certificate.json", a, make)
        v = check(spec, a)
        require(v["minimum_slots"] == expected, "Different adaptive minimum")
        reports.append(
            dict(
                guard_pj=guard,
                lower=v["adaptive_lower_slots"],
                upper=v["sufficient_slots"],
                exact=v["minimum_slots"],
                buy=v["buy"],
                radius_pj=v["estimator"]["radius_pj"],
                certificate=sha(a),
            )
        )
        if guard == "5":
            attempt = attempted(parse(spec), a)
            doc = attack(spec, a, attempt)
            artifact(path / "attempt.json", attempt, make)
            artifact(path / "attack.json", doc, make)
            for key, port in doc["ports"].items():
                artifact(path / (key + ".json"), port, make)
            checked = verify(spec, a, attempt, doc)
            require(
                checked["target_pj"] == ["285", "295"] and checked["cost_slots"] == 138,
                "Different rival pair",
            )
    return reports, checked


def adversary_spice(make=False, simulate_now=False):
    path = E / "prices/5"
    spec, z, attempt, pack = (
        read(path / (k + ".json")) for k in ("spec", "certificate", "attempt", "attack")
    )
    verified = verify(spec, z, attempt, pack)
    p = parse(spec)
    obs = from_rows(p, attempt["trials"])[0]
    traces = {}
    for key, port in pack["ports"].items():
        model = coefficients(p, port)
        for r in (obs, p.desired):
            name = key + "-" + r.key
            f = R / "attacks" / (name + ".json")
            exact = work(p, model, r)
            if make or simulate_now:
                v = simulate(spec, port, r)
                require(
                    abs(q(v["ngspice_pj"]) - exact) < Q(1, 100000), "Adversary simulation failure"
                )
                if make:
                    write(f, v)
            d = read(f)
            validate_row(d, netlist(spec, port, r), exact)
            traces[name] = d["ngspice_pj"]
            if r.key == obs.key:
                require(
                    abs(q(verified["common_pj"][0]) - exact) <= obs.noise,
                    "The reports can be distinguished",
                )
    return traces


def run(make=False, *, spice=False, fresh=True):
    curve, hard = profile(make, fresh=fresh)
    numerical = adversary_spice(make, spice)
    doc = dict(
        format="fork.coded-prices/1",
        prices=curve,
        challenge=hard,
        simulation_pj=numerical,
        scope="Synthetic signed block replay at variable gain with reset charges. No lower bound over unrestricted waveforms.",
    )
    artifact(R / "prices.json", doc, make)
    print(
        "Block-replay lower / upper prices", [(v["lower"], v["upper"]) for v in curve], flush=True
    )
    return doc


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--save", action="store_true")
    p.add_argument("--spice", action="store_true")
    args = p.parse_args()
    print(sha(run(args.save, spice=args.spice)))
