"""Declared examples. The inference engine never reads a target observation."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from fork.io import read, write

ROOT = Path(__file__).resolve().parents[1]


def specs(plant, name, limit, resolution, batch, price, observations, condition, source, reference):
    design = dict(
        format="fork.design/1",
        id=name,
        condition=condition,
        assumptions=[
            "Linear, time-invariant small-signal one-port throughout acquisition.",
            "Simultaneous RMS tones are orthogonal. Only the specified ripple dissipations enter the budget.",
            "Series sum of the stated positive mode families, with the specified mass caps.",
            "Reported errors enclose the truth component by component, including any discrepancy.",
        ],
        plant=plant,
    )
    claim = dict(format="fork.claim/1", kind="loss", limit=limit, resolution=resolution)
    right = dict(format="fork.budget/1", unit="credits", limit=price, actions=batch)
    obs = dict(
        format="fork.evidence/1",
        source=source,
        reference=reference,
        condition=condition,
        observations=observations,
        trials=[],
    )
    return dict(design=design, claim=claim, budget=right, evidence=obs)


def observation(tone, re, im=None, error="0.2"):
    rows = [dict(channel=tone + ".re", value=re, error=error)]
    if im is not None:
        rows.append(dict(channel=tone + ".im", value=im, error=error))
    return rows


def probe(tone, cost, e, imag=True, allow=True):
    errors = {tone + ".re": e}
    if imag:
        errors[tone + ".im"] = e
    return dict(
        id="sweep-" + tone,
        cost=cost,
        error=errors,
        permitted=allow,
        reason="Approved offline test point" if allow else "Fixture exclusion",
    )


def rail():
    plant = dict(
        kind="impedance",
        tones_hz=dict(
            low=200, start=1000, a=8000, mid=16000, b=80000, end=150000, high=400000, spare=35000
        ),
        load_rms_A=dict(a=3, b=2),
        series_mohm="1.2",
        blocks=[
            dict(id="contact", mode="R", cap=22, stage=0),
            dict(id="trace", mode="L", cap="0.5", stage=0),
            dict(id="bulk", mode="RC", pole_hz=[100, 60000], cap=12, stage=1),
            dict(id="antiresonance", mode="RLC", Q=22, pole_hz=[4000, 200000], cap=24, stage=2),
        ],
    )
    obs = (
        observation("low", 12, "0.02", error="0.4")
        + observation("start", 12, "0.1", error="0.4")
        + observation("high", 12, 40, error="0.4")
    )
    batch = [
        probe("a", 7, "0.12"),
        probe("b", 5, "0.12"),
        probe("mid", 2, "0.08"),
        probe("end", 1, "0.15"),
        probe("spare", 3, "0.1"),
    ]
    return specs(
        plant,
        "servo-rail",
        230,
        4,
        batch,
        12,
        obs,
        "prototype-A fixture 1",
        "synthetic",
        "Generated contact and wiring response. Hidden modes allowed.",
    )


def mixture():
    plant = dict(
        kind="impedance",
        tones_hz={"lo": 1000, "hi": 10000},
        load_rms_A={"lo": 1, "hi": 1},
        blocks=[dict(id="parasitic", mode="RLC", Q=5, pole_hz=[1000, 10000], cap="1.2", stage=0)],
    )
    return specs(
        plant,
        "two-tone",
        1,
        1,
        [probe("lo", 1, "0.27", False), probe("hi", 1, "0.27", False)],
        2,
        [],
        "two-tone demonstration",
        "synthetic",
        "Rational adversarial example",
    )


def archive_rows(split):
    base = ROOT / "data/bit"
    metadata = read(base / "index.json")
    rows = {r["run"]: (r, []) for r in metadata["runs"] if r["split"] == split}
    with (base / f"{split}.csv").open() as f:
        for r in csv.DictReader(f):
            target = rows[r["run"]][1]
            if len(target) != int(r["index"]):
                raise ValueError("Sequence changed")
            target.append(r)
    return rows


def cell(inputs):
    meta, rows = inputs
    # Reserve 100 Hz and 1 kHz for scoring, fit at the other frequencies only.
    index = [0, 5, 10, 12, 15, 18, 20, 22, 25, 30, 35, 40]
    tones = {f"f{i}": rows[i]["frequency_hz"] for i in index}
    blocks = [
        dict(id="contact", mode="R", cap=60, stage=0),
        dict(id="fixture", mode="L", cap="2.5", stage=0),
        dict(id="relaxation", mode="RC", cap=80, stage=1, pole_hz=["0.001", 100000]),
    ]
    plant = dict(
        kind="impedance", tones_hz=tones, load_rms_A={"f20": "0.65", "f10": "0.4"}, blocks=blocks
    )
    obs = []
    for i in (0, 30, 40):
        obs.extend(observation(f"f{i}", rows[i]["re_mohm"], rows[i]["im_mohm"], error="0.32"))
    batch = [
        probe("f" + str(i), cost, "0.32")
        for i, cost in [(5, 2), (12, 4), (15, 2), (18, 3), (22, 4), (25, 2), (35, 5)]
    ]
    return specs(
        plant,
        "buffer-" + meta["run"],
        "11.8",
        "0.7",
        batch,
        8,
        obs,
        "BIT-EIS " + meta["run"],
        "archive",
        "MIT BIT-EIS, reduced port data only. Assumed error bound in milliohms.",
    )


def export(docs, folder):
    for k, v in docs.items():
        write(folder / (k + ".json"), (json.dumps(v, indent=2) + "\n").encode())


if __name__ == "__main__":
    export(rail(), ROOT / "examples/rail")
    export(mixture(), ROOT / "examples/mixture")
    sample = archive_rows("development")["g00-r00"]
    one = cell(sample)
    # The separate development example retains an optional over-budget
    # frequency. It is missing from two sweeps and absent from the study menu.
    one["design"]["plant"]["tones_hz"]["f45"] = sample[1][45]["frequency_hz"]
    one["budget"]["actions"].append(probe("f45", 10, "0.32"))
    export(one, ROOT / "examples/cell")
