"""Simulation-only integration test for a gripping tool. No import from Fork.

The physical model is a series connection of Kelvin-Voigt units. Holding F
for one slot changes displacement per unit compliance from x to r*x+(1-r)*F.
The three procedures below use coefficient propagation to build a claim,
state propagation to supply a simulated return and separate processes to
produce and independently replay the certificate. All forces are in N,
displacements in micrometres and compliances in µm/N.

SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import subprocess
import sys
from fractions import Fraction as F
from pathlib import Path

WAVE = [8, 8, 0, 0, 0, 0, 8, 8]
WAIT = [8, 8, 0, 0, 0, 0, 0, 0]
WORLDS = {
    "one-mode": [(F(1, 2), F(8))],
    "two-mode": [(F(1, 10), F(20, 9)), (F(9, 10), F(20))],
}


def check(value, message):
    if not value:
        raise ValueError(message)


def trajectory(world, command):
    state = [F(0)] * len(world)
    samples = []
    for u in command:
        state = [r * p + (1 - r) * u * k for p, (r, k) in zip(state, world, strict=True)]
        samples.append(sum(state))
    return samples


def polynomial(load):
    # At unit compliance the new signal is F + r*(old-F).
    coeff = [0]
    for force in load:
        coeff[0] -= force
        coeff = [force, *coeff]
    return [coeff, [1]]


def spec():
    response = {f"d{i}": polynomial(WAIT[:i]) for i in (1, 2, 4, 6, 7, 8)}
    response["target"] = polynomial(WAVE)
    condition = "One-second holds, relaxed initial state, fixed temperature. Synthetic clamp."

    def family(id_, stage, span, cap):
        return dict(id=id_, stage=stage, span=span, cap=cap, response=response)

    plant = dict(
        kind="rational",
        channels=list(response),
        blocks=[
            family("link", 0, ["0.05", "0.60"], 10),
            family("liner", 1, ["0.75", "0.93"], "21.5"),
        ],
    )
    design = dict(
        format="fork.design/1",
        id="gripper-echo",
        condition=condition,
        plant=plant,
        assumptions=[
            "Series Kelvin-Voigt creep modes. Nonnegative compliance within each declared cap.",
            "Fixed one second clock. No slack, friction, thermal drift or instantaneous compliance.",
            "All experiments start fully relaxed and all stated absolute errors cover the true displacement.",
        ],
    )
    claim = dict(
        format="fork.claim/1",
        kind="linear",
        weights={"target": 1},
        unit="um",
        limit=56,
        resolution="1.5",
    )
    evidence = dict(
        format="fork.evidence/1",
        source="synthetic",
        reference="Exact two-sample simulated pilot with assumed metrology envelope",
        condition=condition,
        trials=[],
        observations=[
            dict(channel="d1", value=32, error="0.05"),
            dict(channel="d2", value=48, error="0.05"),
        ],
    )
    actions = [
        dict(
            id=f"relax-{i}",
            cost=i - 2,
            error={f"d{i}": "0.10"},
            permitted=True,
            reason="Simulated relaxation without a second force application",
        )
        for i in (4, 6, 7, 8)
    ]
    actions.append(
        dict(
            id="second-grip",
            cost=1,
            error={"target": "0.05"},
            permitted=False,
            reason="Held out for evaluation",
        )
    )
    budget = dict(format="fork.budget/1", unit="additional hold slots", limit=6, actions=actions)
    return dict(design=design, claim=claim, evidence=evidence, budget=budget)


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode() + b"\n"


def save(where, doc):
    with where.open("xb") as f:
        f.write(canonical(doc))


def spectrum(a, b):
    """A two-mode solution of the pilot equations for retentions a < 1/2 < b."""
    low = 32 * (b - F(1, 2)) / (b - a)
    return [(a, low / (8 * (1 - a))), (b, (32 - low) / (8 * (1 - b)))]


def valid(world, data):
    plant = data["design"]["plant"]
    blocks = plant["blocks"]
    totals = [F(0)] * len(blocks)
    for r, k in world:
        matches = [i for i, b in enumerate(blocks) if F(b["span"][0]) <= r <= F(b["span"][1])]
        check(len(matches) == 1 and k > 0, "Outside the specified mode families")
        totals[matches[0]] += k
    check(
        all(t <= F(b["cap"]) for t, b in zip(totals, blocks, strict=True)), "Compliance exceeds cap"
    )
    check(trajectory(world, WAIT)[:2] == [32, 48], "Pilot mismatch")
    for key in plant["channels"]:
        force = WAVE if key == "target" else WAIT[: int(key[1:])]
        total = 0
        for r, k in world:
            coeff, den = blocks[0]["response"][key]
            check(
                den == [1] and all(b["response"][key] == [coeff, den] for b in blocks),
                "Other kernel",
            )
            total += k * sum(F(c) * r**i for i, c in enumerate(coeff))
        check(trajectory(world, force)[-1] == total, "Direct recurrence disagrees with the claim")


def arithmetic(data):
    """Upper and lower cost proof from the dynamics, without the agent or optimizer."""
    check(
        hashlib.sha256(canonical(data)).hexdigest()
        == "03741c1f695daa85469b287fa26acb905026c7526efbfd31f40a6ea6c2c4eae4",
        "This proof is limited to the two-grip fixture",
    )
    limit = F(data["claim"]["limit"])
    resolution = F(data["claim"]["resolution"])
    check(limit == 56 and resolution == F("1.5"), "Different requirement")
    menu = {a["id"]: a for a in data["budget"]["actions"] if a["permitted"]}
    check(len(menu) == 4 and data["budget"]["limit"] == 6, "Unexpected access")
    for t in (4, 6, 7, 8):
        action = menu[f"relax-{t}"]
        check(action["cost"] == t - 2 and action["error"] == {f"d{t}": "0.10"}, "Different test")
    check(sum(sorted(a["cost"] for a in menu.values())[:2]) >= 6, "Cheaper combination")
    y = data["evidence"]["observations"][1]
    check(
        y["channel"] == "d2" and y["value"] == 48 and F(y["error"]) == F(1, 20), "Different pilot"
    )
    # For every retention the last grip contributes precisely the d2 polynomial.
    response = data["design"]["plant"]["blocks"][0]["response"]
    target = response["target"][0]
    old = response["d8"][0]
    last = response["d2"][0]
    check(
        [x - y for x, y in zip(target, old, strict=True)] == last + [0] * (len(target) - len(last)),
        "No superposition",
    )
    width = 2 * (F(y["error"]) + F(menu["relax-8"]["error"]["d8"]))
    check(width <= resolution, "Reading at slot eight cannot meet the resolution")
    for label, world in WORLDS.items():
        valid(world, data)
        check((trajectory(world, WAVE)[-1] <= limit) == (label == "one-mode"), "No opposing pair")
    same = spectrum(F("0.05"), F("0.778"))
    valid(same, data)
    rows = []
    for t, fast in [(4, "0.247"), (6, "0.34"), (7, "0.37")]:
        other = spectrum(F(fast), F("0.93"))
        valid(other, data)
        first, second = (trajectory(world, WAVE)[-1] for world in (same, other))
        u, v = (trajectory(world, WAIT)[t - 1] for world in (same, other))
        error = F(menu[f"relax-{t}"]["error"][f"d{t}"])
        check(first <= limit < second and second - first > resolution, "Not a consequential pair")
        check(abs(u - v) <= 2 * error, "Sensor distinguishes these worlds")
        rows.append(dict(slot=t, report_um=str((u + v) / 2), targets_um=[str(first), str(second)]))
    return dict(minimum=6, width_um=str(width), cheaper=rows)


def agent(op, *, reject=False, **args):
    """Keep search and the solver-free consumer in separate processes."""
    flags = ["-B"] if op in ("verify", "update") else ["-B", "-S"]
    r = subprocess.run(
        [sys.executable, *flags, "-m", "fork", "agent"],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        input=canonical(dict(op=op, args=args)),
        timeout=5400,
    )
    check(r.returncode == 0, "Agent process failed. " + r.stderr[-500:].decode())
    y = json.loads(r.stdout)
    if reject:
        check(y["ok"] is False, "Changed input accepted")
        return None
    check(y["ok"] is True, op + " failed. " + str(y.get("error")))
    return y["result"]


def study(data, search):
    frozen = {} if search else json.loads(Path(__file__).with_suffix(".json").read_bytes())
    out = dict(data)
    narrow = copy.deepcopy(data)
    narrow["design"]["plant"]["blocks"].pop()

    def start(name, inputs):
        receipt = agent("verify", **inputs) if search else dict(frozen[name], inputs=inputs)
        result = agent("check", receipt=receipt, **inputs)
        check(receipt["result"] == result, "Initial decision differs")
        out[name] = receipt
        return result

    small = start("only-link", narrow)
    before = start("initial", data)
    check(
        small["status"] == "verified" and before["status"] == "ambiguous",
        "Missing mechanism not exposed",
    )
    plan = before["plan"]
    check(
        plan["adaptive_minimum"] and plan["adaptive_lower"] == plan["fixed_minimum"] == 6,
        "Price mismatch",
    )
    check(F(plan["upper_crossing_width"]) <= F("1.5"), "Resolution missed")
    primary = out["initial"]
    request = agent("request", receipt=primary)
    check(
        request["mode"] == "proposal_only"
        and request["source"] == "synthetic"
        and request["action"] == "relax-8"
        and request["cost"] == 6
        and request["error"] == {"d8": "1/10"},
        "Unexpected request",
    )
    out["proposal"] = request
    print("Fast family alone", small["claim"]["outer"], "µm")
    print("Including the liner", before["claim"]["outer"], "µm")
    print("Selected the unloaded reading at slot 8. Minimum additional cost 6.")
    reports = {}
    for label, world in WORLDS.items():
        reading = trajectory(world, WAIT)[-1]
        observation = dict(
            format="fork.observation/1",
            source="synthetic",
            action=request["action"],
            condition=request["condition"],
            parent=request["parent"],
            values={"d8": str(reading)},
            acceptance=None,
            reference="Independent recurrence in a simulated grip",
        )
        out[label + "-simulated"] = observation
        if search:
            receipt = agent("update", receipt=primary, observation=observation)
        else:
            inputs = copy.deepcopy(data)
            inputs["evidence"]["trials"].append(
                dict(
                    action=observation["action"],
                    values=observation["values"],
                    reference=observation["reference"]
                    + " | "
                    + hashlib.sha256(canonical(observation)).hexdigest(),
                )
            )
            receipt = dict(frozen[label + "-after"], inputs=inputs)
        result = agent("step-check", parent=primary, observation=observation, child=receipt)
        check(
            result == receipt["result"] and result["plan"]["spent"] == 6,
            "Replayed decision or bill differs",
        )
        out[label + "-after"] = receipt
        actual = trajectory(world, WAVE)[-1]
        lo, hi = map(F, result["claim"]["outer"])
        check(lo <= actual <= hi, "Forecast misses simulated displacement")
        check(result["status"] == ("verified" if actual <= 56 else "falsified"), "Wrong decision")
        if label == "two-mode":
            check(result["mechanisms"][0]["status"] == "rejected", "Missing stage rejection")
        reports[label] = dict(
            unloaded_read_um=str(reading),
            interval_um=result["claim"]["outer"],
            simulated_target_um=str(actual),
            status=result["status"],
        )
        print(
            label,
            "read",
            float(reading),
            "µm",
            result["claim"]["outer"],
            "µm",
            result["status"],
            "simulated target",
            float(actual),
            "µm",
        )
    agent(
        "step-check",
        reject=True,
        parent=primary,
        observation=out["two-mode-simulated"],
        child=out["one-mode-after"],
    )
    changed = copy.deepcopy(data)
    changed["claim"]["limit"] = 57
    agent("check", reject=True, receipt=primary, **changed)
    out["review"] = dict(source="synthetic", runs=reports)
    return out


def main():
    p = argparse.ArgumentParser(
        description="Check an unloaded measurement for a simulated two-grip claim."
    )
    g = p.add_mutually_exclusive_group()
    g.add_argument(
        "--arithmetic",
        action="store_true",
        help="Only check the exact dynamics and the minimum cost.",
    )
    g.add_argument(
        "--search", action="store_true", help="Generate new certificates with NumPy and SciPy."
    )
    p.add_argument("--out", type=Path, help="Save the checked documents in a fresh directory.")
    args = p.parse_args()
    if args.out and (args.out.exists() or args.out.is_symlink()):
        p.error("Choose a new directory")
    data = spec()
    proof = arithmetic(data)
    print("Three cheaper tests admit opposite outcomes. The slot 8 width bound is 0.30 µm.")
    out = {} if args.arithmetic else study(data, args.search)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False, mode=0o700)
        for key, value in dict(out, arithmetic=proof).items():
            save(args.out / (key + ".json"), value)
    print("Synthetic displacements only. No hardware authorization or physical validation.")


if __name__ == "__main__":
    main()
