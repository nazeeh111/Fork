"""Reconstruct an individual workload handoff, including the held decision.

Only archived simulations in this project are used. The checker reconstructs
the cold inputs, paid observations, optional steps and final voltage assessment.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from bench.carryover_orders import DEST, cases
from bench.carryover_score import simulate
from bench.revisit import FIXTURE, simulate_read
from fork import carryover, history_models, reassessment
from fork.carryover_cli import describe, export
from fork.io import q, read, require, sha, write
from fork.predict import simulate as run_pair
from fork.spectral import up
from fork.trace_files import decimal, save
from fork.witness import outputs

from .carryover_cases import PINS


def checked(name):
    data = read(DEST / (name + ".json"))
    require(sha(data) == PINS[name], "Different archived decisions")
    return data["records"]


def inspect(key="D-2-3", *, model="ordered", out=None, verbose=True):
    require(model in ("ordered", "independent"), "Expected ordered or independent histories")
    orders = checked("orders")
    require(key in orders, "Use an ID from results/carryover/orders.json")
    require(orders[key] is not None, "This job never had a verified cold revision")
    job = next(trial for name, trial in cases(key) if name == key)
    cold = {k: v for k, v in job.items() if k != "probes"}
    spec = job["spec"]
    scored = checked("score")[key]["delayed"]
    acquisitions = scored["acquisitions"]
    order = orders[key]
    result = carryover.check(**job, document=order)
    for step in acquisitions:
        require(result["status"] == "request", "Unexpected earlier measurement")
        result = carryover.check(**job, document=step["decision"], returns=step["returns"])
    require(result["status"] == scored["terminal"], "Different earlier verdict")
    prior = dict(
        probes=job["probes"],
        document=acquisitions[-1]["decision"] if acquisitions else order,
        returns=acquisitions[-1]["returns"] if acquisitions else None,
    )
    fixture = dict(read(FIXTURE), model=model, try_remaining=True)
    if model == "independent":
        del fixture["retention"]
    task = reassessment.prepare(**cold, fixture=fixture, prior=prior)
    saved = checked("opportunity")[key][model]
    primary = checked("revisit")[key][model]
    audit = saved["proof"]
    require(
        primary["proof"] == audit["primary"]
        and saved["readings"][: len(primary["readings"])] == primary["readings"],
        "Earlier plan or observations altered",
    )
    if out:
        require(
            not out.is_symlink()
            and (not out.exists() or (out.is_dir() and not any(out.iterdir()))),
            "Use a new or empty output folder for a complete case",
        )
        records = {
            "spec.json": spec,
            "requirements.json": cold["ask"],
            "cold.json": cold["base"],
            "cold-reading.json": cold["report"],
            "menu.json": cold["menu"],
            "probes.json": job["probes"],
            "prior.json": prior["document"],
            "revisit.json": fixture,
        }
        if prior["returns"] is not None:
            records["prior-returns.json"] = prior["returns"]
        save(out, records)
        write(
            out / "SOURCE.md",
            f"# {key}\n\nSynthetic voltage responses. Adapted OpenThread workloads, CC BY-SA 4.0. Source and changes are identified in the [data note](https://github.com/nazeeh111/Fork/blob/main/data/current/README.md). No hardware authorization.\n",
        )

    def line(text):
        if verbose:
            print(text, flush=True)

    line(f"{key}   ·   simulation   ·   {model} histories   ·   {spec['slot_ns']} ns per hold")
    line(
        f"Cold release    {cold['base']['result']['status']}   ·   ceiling {decimal(task.level)} mV"
    )
    unit = "contrast" if len(acquisitions) == 1 else "contrasts"
    line(
        f"After {len(acquisitions)} listed {unit}    {result['status']}   ·   {result['spent']} credits"
    )
    phases = []
    pair = None
    doc = None
    actual = None
    for i, record in enumerate(saved["states"]):
        if i:
            row = saved["readings"][i - 1]
            require(
                doc["result"]["status"] == "request"
                and simulate_read(key[0], task, doc["result"]["request"]) == row,
                "A paid contrast differs from the fixture response",
            )
            req = doc["result"]["request"]
            line(
                f"  {i:2d}    {req['id']:<8}  {doc['result']['phase']:<12}  {row['contrast_mv']} mV"
            )
            actual = dict(
                format=carryover.RETURNS,
                parent=doc["result"]["plan_id"],
                readings=saved["readings"][:i],
            )
        proof = dict(audit, continuations=audit["continuations"][: record["bounds"]])
        doc = reassessment.document(task, proof, actual)
        z = doc["result"]
        require(sha(z) == record["digest"] and z["spent"] == i, "Different stored outcome")
        if out:
            folder = out / f"step-{i:02}"
            export(folder, doc, actual, describe(spec, z), spec["slot_ns"])
            if actual:
                write(folder / "returns.json", actual)
        phases.append(z["status"])
        if i == len(primary["readings"]) and z.get("alternative"):
            pair = history_models(**cold, setup=fixture, prior=prior, decision=doc, returns=actual)
            _, a, b = run_pair(pair)
            line(
                f"After {i} matched contrasts    compatible peaks {float(max(a)):.6f} and {float(max(b)):.6f} mV"
            )
            if out:
                save(folder / "pair", outputs(pair))
    require(
        len(phases) == len(saved["readings"]) + 1 and phases[-1] == saved["terminal"],
        "Missing decision",
    )
    peak = max(simulate(key[0], task.xs, True))
    require(str(round(peak, 9)) == scored["peak_mv"], "The withheld simulation value changed")
    if phases[-1] == "verified":
        require(
            peak <= float(q(doc["result"]["peak_bound_mv"])) + 1e-8,
            "Simulated voltage exceeds bound",
        )
        line(f"Upper bound    {decimal(up(q(doc['result']['peak_bound_mv']), 1000000))} mV")
    line(
        f"Final    {phases[-1]}   ·   {len(phases) - 1} new contrasts   ·   simulated peak {peak:.6f} mV"
    )
    return dict(terminal=phases[-1], measurements=len(phases) - 1, has_pair=pair is not None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", nargs="?", default="D-2-3")
    parser.add_argument("--model", choices=("independent", "ordered"), default="ordered")
    parser.add_argument("--out", type=Path)
    a = parser.parse_args()
    try:
        inspect(a.key, model=a.model, out=a.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
