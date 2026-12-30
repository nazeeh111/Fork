"""A same-evidence adversarial family and an exact certificate of its required order."""

from __future__ import annotations

import argparse
from pathlib import Path

from fork import check, verify
from fork.check import display
from fork.io import Q, require, write
from fork.model import build
from fork.spice import deck, measure, network

from .cases import export, observation, specs


def instance(n, quality):
    require(
        type(n) is int and 2 <= n <= 24 and type(quality) is int and quality >= 2 * n,
        "Use 2 to 24 octaves with Q >= 2n",
    )
    hz = {f"h{j:02}": 2**j for j in range(n)}
    plant = dict(
        kind="impedance",
        tones_hz=hz,
        load_rms_A=dict.fromkeys(hz, 1),
        series_mohm=1,
        blocks=[dict(id="loss", mode="RLC", stage=0, Q=quality, pole_hz=[1, 2 ** (n - 1)], cap=n)],
    )
    obs = [item for key in hz for item in observation(key, "0.5", 0, error="0.5")]
    return specs(
        plant,
        f"octaves-{n}",
        str(2 * n - Q(1, 2)),
        1,
        [],
        0,
        obs,
        "calculated octave stress test",
        "synthetic",
        "Exact analytic shared reports with a declared component-wise error radius",
    )


def proof(n=16, quality=40):
    inputs = instance(n, quality)
    m = build(**inputs)
    # At most one octave can have (f/u-u/f)^2 < 1/2 for any center u.
    # At other octaves the loss contribution per unit peak is <= eta.
    eta = Q(2, 2 + quality**2)
    separated = Q(4, 4 + 9 * quality**2)
    weight = 1 / (1 + (n - 1) * separated)
    amplitude = n * weight
    one = 1 + (n - 1) * n * eta
    sparse = n - 1 + n * eta
    require(amplitude > n - Q(1, 2) > sparse, "Insufficient strict gap")
    # Both responses are strictly dissipative at all frequencies.
    light = [["loss", 1, "1/4"]]
    heavy = [["loss", 2**j, str(weight)] for j in range(n)]
    low, high = m.validate(light), m.validate(heavy)
    require(m.value(low) < m.limit < m.value(high), "Pair did not straddle limit")
    require(m.value(high) - m.offset >= amplitude, "Missing diagonal contribution")
    return dict(
        format="fork.order/1",
        octaves=n,
        quality=quality,
        inputs=inputs,
        scope="Additional loss above the known series resistance. A deterministic stress family, not a hardware or speed benchmark.",
        construction=dict(
            off_tone_upper=str(eta),
            at_other_center_upper=str(separated),
            per_tank_peak_mohm=str(weight),
        ),
        certificate=dict(
            one_tank_upper_mW=str(one),
            at_most_n_minus_one_upper_mW=str(sparse),
            n_tank_lower_mW=str(amplitude),
            ratio_lower=str(amplitude / one),
            minimum_tanks_to_violate=n,
            light=light,
            heavy=heavy,
            light_total_mW=display(m.value(low)),
            heavy_total_mW=display(m.value(high)),
        ),
    )


def check_order(document):
    from fork.io import encode

    require(
        encode(document) == encode(proof(document["octaves"], document["quality"])),
        "Changed order argument",
    )
    return document["certificate"]


def run(folder, n, quality, simulate=False):
    record = proof(n, quality)
    check_order(record)
    write(folder / "order.json", record)
    inputs = record["inputs"]
    export(inputs, folder)
    m = build(**inputs)
    hz = [2**j for j in range(n)]
    metrics = {}
    for name in ("light", "heavy"):
        atoms = record["certificate"][name]
        branches = network(m, atoms)
        write(folder / (name + ".cir"), deck(branches, hz).encode())
        if simulate:
            response = measure(branches, hz)
            error = max(abs(float(x) - y) for x, y in zip(m.validate(atoms), response, strict=True))
            require(error < 1e-6, "Octave circuit replay mismatch")
            metrics[name] = dict(
                max_error_mohm=error,
                simulation_total_mW=m.value(tuple(Q(str(x)) for x in response)),
            )
    if metrics:
        write(folder / "ngspice.json", metrics)
    for grid in (n - 1, 5):
        info = {}
        receipt = verify(**inputs, grid=grid, steps=8, diagnostics=info)
        result = check(receipt)
        print("initial intervals", grid, result["status"], result["claim"], info, flush=True)
        write(folder / f"grid-{grid}.json", receipt)
    out = record["certificate"]
    print(
        "Minimum",
        out["minimum_tanks_to_violate"],
        "extra loss ratio lower",
        float(Q(out["ratio_lower"])),
        metrics,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--count", type=int, default=16)
    p.add_argument("--quality", type=int, default=40)
    p.add_argument("--simulate", action="store_true")
    a = p.parse_args()
    run(a.output, a.count, a.quality, a.simulate)
