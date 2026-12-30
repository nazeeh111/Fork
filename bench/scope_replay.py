"""Run the irregular-waveform adapter on the previous 62 numerical reset trials.

The voltage channel is ngspice output. The held-current channel is the
programmed input after its initial numerical ramp. It is not an independent
current measurement. The integration error model is an explicit assumption.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from fork.io import plain, q, read, require, sha, write
from fork.scope import reduce_capture
from fork.trace_files import csv_data, decimal

from .current_ports import response
from .current_score import ISSUED, simulation_check, simulation_jobs, wave_folder
from .current_study import DEST

SETUP = dict(
    format="fork.scope/1",
    kind="reset",
    source="synthetic",
    slot_ns=200000,
    slots=1,
    start_ns=0,
    max_gap_ns=1000,
    time_error_ns="0.001",
    slew_mv_per_ns="0.00002",
    voltage_error_mv="0.001",
    current_error_ma="0.01",
    reference="Simulated voltage with held command column. First and last nanosecond omitted.",
)


def extract(waves, name, amps):
    rows = []
    data = (waves / (name.replace("/", "_") + ".dat")).read_bytes()
    for line in data.decode("ascii").splitlines():
        t, v = map(q, line.split())
        x = t * 10**9
        if 1 <= x <= 199999:
            rows.append([decimal(round(x, 12)), decimal(amps[0]), decimal(round(v * 1000, 12))])
    raw = csv_data(("time_ns", "current_ma", "drop_mv"), rows)
    return reduce_capture(SETUP, raw)


def replay(receipt):
    fresh = simulation_check(DEST, receipt, archived=False)[0]
    out = {}
    largest = 0
    for name, rail, amps, slope in simulation_jobs(DEST):
        if not name.endswith("-read"):
            continue
        item = extract(wave_folder(receipt), name, amps)
        lo, hi = map(q, item["interval_mv"][0])
        simulated = q(fresh[name]["mean_mv"][0])
        expected = q(response(rail, amps, slope=slope)[0])
        require(
            lo <= simulated <= hi and lo <= expected <= hi, "Voltage outside the computed interval"
        )
        require(q(item["current_ma"]) == q(amps[0]), "Incorrect supplied command")
        err = q(SETUP["current_error_ma"])
        require(
            list(map(q, item["interval_ma"])) == [q(amps[0]) - err, q(amps[0]) + err],
            "Unexpected current interval on constant input",
        )
        largest = max(largest, hi - lo)
        out[name] = dict(
            waveform=fresh[name]["time_series"],
            rows=item["rows"],
            # The archived v1 digest predates the exact current interval
            # field. Check that field independently against the input above.
            reduction=sha({k: v for k, v in item.items() if k != "interval_ma"}),
            mean_interval_mv=[lo, hi],
        )
    result = dict(
        format="fork.reset-import/1",
        issued=ISSUED,
        config=SETUP,
        records=out,
        maximum_width_mv=largest,
        scope="Simulated voltage and constructed current. Checks ingestion and computed limits only.",
    )

    verify_import(result)
    return result


def verify_import(result):
    baseline = read(DEST.parent / "reset/imported.json")
    require(
        sha(baseline) == "0f02126312cdbafad5ec03b055108908f2fb66e92e3497250509bc87435d834c",
        "Unknown archival scope run",
    )
    records = result["records"]
    keys = {key for key, _, _, _ in simulation_jobs(DEST) if key.endswith("-read")}
    require(len(keys) == 62 and set(records) == keys, "Missing reset readback")
    widest = 0
    for k, v in records.items():
        lo, hi = map(q, v["mean_interval_mv"])
        require(0 <= hi - lo < q("0.010661"), "Mean interval outside the reported width")
        widest = max(widest, hi - lo)
        old = baseline["records"][k]
        if old["waveform"] == v["waveform"]:
            require(old == plain(v), "Same waveform produced a different reduction")
    require(q(result["maximum_width_mv"]) == widest, "Different maximum width")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    x = replay(a.receipt)
    write(a.out, x)
    print(len(x["records"]), "checked. Widest mV", float(x["maximum_width_mv"]), sha(x))
