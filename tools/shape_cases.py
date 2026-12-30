"""Synthetic starter, archived follow-ups and an assumption failure.

Data attribution for derived ARTS samples is in data/arts/README.md. A
conflict with ten observed entries uses a dummy horizon of eleven, since
the failed question is compatibility of the observations themselves.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from fork import check_shape, shape_bounds
from fork.instrument_check import check
from fork.instruments import interpret, plan
from fork.io import read, require, sha, write
from fork.observation import advance, advise, verify_update

from .cases import ROOT

START = ROOT / "examples/shape"
ARCHIVE = ROOT / "results/arts"
KEYS = (
    "DNN01_HPPC_1C_20amb-p10",
    "DNN01_HPPC_1C_20amb-p11",
    "DNN01_HPPC_2C_20amb-p06",
    "DNN01_HPPC_2C_20amb-p20",
)


def synthetic():
    spec = dict(
        format="fork.shape/1",
        source="synthetic",
        condition="Indexed load step on a proposed supply",
        reference="Illustrative 4 V rail, positive voltage drop above rest",
        unit="uV",
        limit=200000,
        target_error=5000,
        instrument_error=5000,
        guard=40000,
        horizon=10,
        budget=32,
        history=[dict(at=1, value=50000, error=5000, cost=0)],
        actions=[
            dict(
                at=t,
                cost=t - 1,
                permitted=t != 6,
                reason="Offline simulator" if t != 6 else "Reserved trigger",
            )
            for t in range(2, 10)
        ],
    )

    def sensor(key, t, group, radius, step=1000, early=0, extra=0):
        return dict(
            id=key,
            at=t,
            group=group,
            radius=radius,
            quantum=step,
            early=early,
            late=0,
            extra_cost=extra,
        )

    menu = dict(
        format="fork.instruments/1",
        faults=1,
        erasures=1,
        channels=[
            sensor("reserved", 6, "analog", 0),
            sensor("coarse", 8, "aux", 0, 500000),
            sensor("jitter", 7, "aux", 3000, early="1/2"),
            sensor("main", 7, "adcA", 3000),
            sensor("copy", 8, "adcA", 3000),
            sensor("bus", 8, "adcB", 4000),
            sensor("logger", 9, "adcC", 12000, 2000),
            sensor("tap", 9, "adcD", 10000, extra=3),
        ],
    )
    prior = dict(
        format="fork.shape-prior/1",
        reference="Synthetic design archive",
        reference_uv=4000000,
        penalty="1/40",
        profiles=[
            dict(
                id=f"rail{i}",
                reference_uv=4000000,
                drops_uv=[50000 + delta * (j - 1) for j in range(1, 10)],
            )
            for i, delta in enumerate(
                (0, 5000, 7400, 10200, 14000, 18000, 20100, 25000, 33500, 36500, 41000, 47000)
            )
        ],
    )
    quote = advise(spec, prior)
    base = shape_bounds(spec)
    sample = dict(
        format="fork.shape-observation/1",
        parent=sha(base),
        at=8,
        value=90000,
        reference="Synthetic branch, ordinary sensor",
    )
    update = advance(spec, base, sample)
    require(
        verify_update(spec, base, sample, update)["status"] == "verified",
        "Unexpected starter result",
    )
    proof = plan(spec, menu)
    require(check(spec, menu, proof)["minimum"] == 32, "Different robust price")
    reports = dict(
        format="fork.instrument-reports/1",
        certificate=sha(proof),
        reference="Synthetic fault and dropout, independent of the ordinary branch",
        values=dict(main=100, bus=310, logger=None, tap=106),
    )
    readout = interpret(spec, menu, proof, reports)
    require(readout["status"] == "clear_failure_excluded", "Wrong robust readout")
    return dict(
        spec=spec,
        menu=menu,
        prior=prior,
        advice=quote,
        certificate=base,
        sample=sample,
        update=update,
        instruments=proof,
        reports=reports,
        readout=readout,
    )


def bank(ref, training):
    return dict(
        format="fork.shape-prior/1",
        reference="Kollmeyer HPPC 25 and 10 C pulses. CC BY 4.0, 10.17632/wykht8y7tg.1",
        reference_uv=ref,
        penalty="1/40",
        profiles=[
            dict(id=k, reference_uv=r, drops_uv=values[:9])
            for k, (r, values) in sorted(training.items())
        ],
    )


def archive_case(key, training=None):
    from bench.arts import shape_input

    name = key.rsplit("-p", 1)[0] + "_processed_scrubbed.csv"
    roster, forecast = [
        read(ARCHIVE / d / (name + ".json"))[key] for d in ("assignments", "forecasts")
    ]
    endpoint = read(ARCHIVE / "score.json")["records"][name][key]
    ref, first = roster["pilot"]
    picked = roster["questions"]["floor3650-e5"]
    spec = shape_input((ref, first), 3650000, 5000)
    # Original projection digests include exactly the registered question.
    orig = shape_bounds(spec)
    require(sha(orig) == picked["projection"], "Different registered pilot")
    if training is not None:
        advice = advise(spec, bank(ref, training))
        require(
            (advice["at"] or 0) == picked["choice"]["Transport"]
            and advice["neighbors"] == roster["train_keys"]
            and advice["forecast_hits"] == picked["forecast_hits"],
            "Deployment rule disagrees with historical choice",
        )
    spec.update(reference=f"ARTS-Lab, Samsung 30Q dataset 2. CC BY-SA 4.0. {key} preceding row.")
    cert = shape_bounds(spec)
    out = dict(spec=spec, certificate=cert)
    chosen = picked["choice"]["Transport"]
    if chosen:
        sample = dict(
            format="fork.shape-observation/1",
            parent=sha(cert),
            at=chosen,
            value=ref - forecast["intermediate"][str(chosen)],
            reference=f"{key} at loaded index {chosen}",
        )
        upd = advance(spec, cert, sample)
        verdict = verify_update(spec, cert, sample, upd)
        require(verdict["status"] == endpoint["5000"]["status"], "Different primary call")
        out.update(sample=sample, update=upd)
    if endpoint["deviation_uv"] != "0":
        observed = [
            first,
            *(forecast["intermediate"][str(i)] for i in range(2, 10)),
            endpoint["endpoint_uv"],
        ]
        audit = shape_input((ref, first), 3650000, 5000, observed)
        audit.update(horizon=11, budget=0, reference=spec["reference"])
        failure = shape_bounds(audit)
        require(
            check_shape(audit, failure)["minimum_additional_error"] == endpoint["deviation_uv"],
            "Conflict price changed",
        )
        out.update(conflict=audit, proof=failure)
    return out


def check_dir(where, data, make):
    for label, z in data.items():
        p = where / (label + ".json")
        if make:
            write(p, z)
        require(sha(read(p)) == sha(z), "Changed evidence in " + str(where.name))


def run(make=False, development=False):
    training = None
    if development:
        from bench.arts import calibration

        training = calibration()
    check_dir(START, synthetic(), make)
    for key in KEYS:
        check_dir(ARCHIVE / "cases" / key, archive_case(key, training), make)
    print(
        "Checked synthetic menu, three purchased outcomes and full-record contradiction", flush=True
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--generate", action="store_true")
    p.add_argument("--development", action="store_true")
    p.add_argument("--example", type=Path, help="Write only the synthetic starter")
    a = p.parse_args()
    if a.example:
        check_dir(a.example, synthetic(), True)
    else:
        run(a.generate, a.development)
