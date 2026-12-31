"""Offline smoke run. A complete engineering decision with no GUI or instrument control."""

from __future__ import annotations

import argparse
from pathlib import Path

from fork import check, verify
from fork.cli import summarize
from fork.foster import check_hidden
from fork.frontier import check_frontier
from fork.io import read, require, write
from fork.operations import check_step, request, update
from fork.repair import check_harden, harden
from fork.shunt import check_qualification
from tools.cases import ROOT


def run(output=None):
    from fork.trace_files import read_job
    from tools.qualify_preview import report as preview
    from tools.work_preview import report

    job = ROOT / "examples/accelerator"

    def get(key):
        if key == "spec":
            return read_job(job)
        if key.endswith("-report") or key == "requirements":
            return read(job / (key.removesuffix("-report") + ".json"))
        return read(ROOT / "results/accelerator" / (key + ".json"))

    from tools.carryover_preview import explain

    explain(lambda k: read(ROOT / "examples/carryover" / (k + ".json")))
    print()
    preview(get)
    from tools.qualify_preview import meters

    def records(name):
        source = ROOT / "results"
        return (
            read(source / "accelerator/options.json")
            if name == "delays"
            else read(source / (name.replace("dual/", "dual-range/") + ".json"))
        )

    meters(lambda k: read(ROOT / "examples" / (k + ".json")), records, get)
    print()

    report(lambda name: read(ROOT / "examples" / (name + ".json")))
    print()
    source = ROOT / "examples/rail"
    stored = ROOT / "results/rail"
    inputs = {
        key: read(source / (key + ".json")) for key in ("design", "claim", "budget", "evidence")
    }
    title = "REPLAY  /  synthetic" if output is None else "SEARCH  /  synthetic"
    print(title, flush=True)

    def get_or_run(name, existing, make):
        if output is None:
            return read(existing)
        path = output / (name + ".json")
        return read(path) if path.is_file() else make()

    before = get_or_run("pilot", stored / "receipt.json", lambda: verify(**inputs))
    check(before, **inputs)
    if output:
        write(output / "pilot.json", before)
    print(summarize(before), flush=True)
    proposal = request(before)
    require(
        proposal["action"] == "sweep-b",
        "Different initial choice. Replay the issued proposal explicitly.",
    )
    print("\nConditional interventions using the two fixed offline sources", flush=True)
    for track in ("ring", "flat"):
        rec = before
        for i in (1, 2):
            step = ROOT / "results/loops" / track / str(i)
            if not rec["result"]["plan"]["request"]:
                break
            prop = request(rec)
            reference = read(step / "request.json")
            require(
                all(reference[k] == v for k, v in prop.items() if k != "parent"),
                "Different paid action",
            )
            # Bind only simulated data to a freshly solved equivalent proposal.
            # This is not permission to re-parent a physical observation.
            if output is not None:
                from fork.runner import execute, grant_for

                fixture = read(step.parent / "fixture.json")
                authorization = grant_for(rec, fixture)
                write(output / f"{track}-{i}-approval.json", authorization)
                obs = execute(
                    rec, fixture, authorization, output=output / f"{track}-{i}-report.json"
                )
            else:
                obs = read(step / "observation.json")
            child = get_or_run(
                f"{track}-{i}", step / "receipt.json", lambda rec=rec, obs=obs: update(rec, obs)
            )
            result = check_step(rec, obs, child)
            if output:
                write(output / f"{track}-{i}.json", child)
            print(
                " ",
                track,
                prop["action"],
                "→",
                result["status"],
                "after",
                result["plan"]["spent"],
                "credits",
                flush=True,
            )
            rec = child
        require(
            rec["result"]["status"] == ("verified" if track == "flat" else "falsified"),
            "Simulation result changed",
        )
    repair = harden(before, 1)
    check_harden(before, repair, radius=1)
    if output:
        write(output / "hardened.json", repair)
    print(
        "\nWith 1 mOhm of unknown series behavior, scale RMS currents to",
        repair["basis_points"] / 100,
        "% for the loss limit.",
        flush=True,
    )
    # Recheck independently saved ancillary examples.
    base = read(stored / "receipt.json")
    q = check_qualification(base, read(source / "shunts.json"), read(stored / "shunts.json"))
    print(
        "For the separate 40 mV ripple limit, select",
        q["bounded_selection"]["id"],
        "under declared caps or",
        q["passive_selection"]["id"],
        "under passivity.",
        flush=True,
    )
    z = check_hidden(base, read(stored / "hidden/pair.json"))
    print(
        "Matching terminal samples allow internal voltages",
        z["first_mVrms"][0],
        "and",
        z["second_mVrms"][0],
        "mV.",
        flush=True,
    )
    root = ROOT / "results/contact"
    f = check_frontier(read(root / "receipt.json"), read(root / "frontier.json"))
    print(
        "Contact experiment prices as uncertainty increases",
        [x["minimum"] for x in f["stages"]],
        flush=True,
    )
    print("Simulations only. No hardware operation or qualification.", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--solve",
        type=Path,
        help="New directory for a fresh search and ngspice loop. Omit to check saved data only.",
    )
    a = p.parse_args()
    run(a.solve)
