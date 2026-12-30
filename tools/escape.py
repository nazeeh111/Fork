"""Replay a frozen false release under the stronger passive requirement.

The board was chosen *after* scoring. This is a regression, never a new score.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from fork import check
from fork.io import q, read, require, sha, write
from fork.openport import challenge, verify_challenge
from fork.operations import check_step, request, update
from fork.runner import execute, grant_for, validate
from tools.cases import ROOT


def run(directory, generate):
    case = ROOT / "results/boards/board-07"
    entry = read(case / "case.json")
    base = entry["methods"]["Full envelope"][0]
    parent = read(case / (base["input"] + ".json"))["receipt"]
    require(
        check(parent)["status"] == "verified"
        and base["certificate"] == parent["certificate_sha256"],
        "Missing original release",
    )
    obj = read(case / "instrument.json")
    box = dict(
        format="fork.offline/1",
        condition=parent["inputs"]["design"]["condition"],
        backend="ngspice",
        payload=obj["specification"]["elements"],
    )
    if generate:
        write(directory / "fixture.json", box)
        write(directory / "original.json", parent)
    require(
        parent == read(directory / "original.json") and box == read(directory / "fixture.json"),
        "Source changed",
    )
    context = []
    for i in range(3):
        root = directory / str(i)
        if generate and not (root / "passive.json").exists():
            write(root / "passive.json", challenge(parent, materialize=False))
        decision = verify_challenge(parent, read(root / "passive.json"))
        state = check(parent)
        log = dict(
            mechanisms=state["status"],
            passive=decision["status"],
            lower=decision.get("infimum"),
            upper=decision.get("supremum"),
            spent=state["plan"]["spent"],
        )
        context.append(log)
        if decision["status"] == "falsified":
            break
        act = request(parent, passive=True)
        require(i < 2, "Unanticipated request")
        log.update(request=act["action"])
        permission = grant_for(parent, box, passive=True)
        if generate:
            write(root / "request.json", act)
            write(root / "approval.json", permission)
            answer = execute(
                parent, box, permission, output=root / "observation.json", passive=True
            )
            if not (root / "child.json").exists():
                write(root / "child.json", update(parent, answer, passive=True))
        validate(parent, box, read(root / "approval.json"), passive=True)
        require(act == read(root / "request.json"), "Wrong measurement")
        obs = read(root / "observation.json")
        require(
            all(abs(q(v) - q(obj["values_mohm"][k])) < q("1e-7") for k, v in obs["values"].items()),
            "Simulator inconsistency",
        )
        require(obs["reference"] == f"ngspice offline approval {sha(permission)}", "Wrong source")
        child = read(root / "child.json")
        check_step(parent, obs, child, passive=True)
        parent = child
    require(context[-1]["passive"] == "falsified", "Failed to expose the known regression")
    doc = dict(
        format="fork.escape/1",
        case=obj["case"],
        steps=context,
        source="Post-score synthetic regression",
        terminal_mW=next(
            x["mW_ngspice"]
            for x in read(case.parent / "scores.json")["fixtures"]
            if x["case"] == obj["case"]
        ),
    )
    if generate:
        write(directory / "summary.json", doc)
    require(doc == read(directory / "summary.json"), "Regression changed")
    print(doc)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, default=ROOT / "results/escape")
    p.add_argument("--generate", action="store_true")
    a = p.parse_args()
    run(a.directory, a.generate)
