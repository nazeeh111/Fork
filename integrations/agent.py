"""End-to-end local client. The agent has no device or shell operation.

This client sends untrusted design requests to a child process. It checks
the answers itself. A separate test custodian can provide one observation.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

from fork import check
from fork.io import encode, loads, read, require, write
from fork.operations import check_step, request
from fork.repair import check_harden


@contextmanager
def local():
    with subprocess.Popen(
        [sys.executable, "-B", "-m", "fork", "agent"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as process:
        try:

            def run(op, **args):
                process.stdin.write(encode(dict(op=op, args=args)))
                process.stdin.flush()
                line = process.stdout.readline()
                require(bool(line), "Agent closed the connection")
                response = loads(line)
                if not response["ok"]:
                    raise ValueError(response["error"])
                return response["result"]

            yield run
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=10)


def submit(folder, out, *, observation=None, scenario=None):
    inputs = {k: read(folder / (k + ".json")) for k in ("design", "claim", "evidence", "budget")}
    with local() as call:
        if (out / "initial.json").exists():
            current = read(out / "initial.json")
            check(current, **inputs)
        else:
            current = call("verify", **inputs)
            check(current, **inputs)
            write(out / "initial.json", current)
        result = current["result"]
        print("Initial", result["design"], result["status"], result["claim"]["outer"], flush=True)
        if scenario is not None:
            artifact = call("harden", receipt=current, radius=scenario)
            check_harden(current, artifact, radius=scenario)
            write(out / "repair.json", artifact)
            print(
                "Maximum proved current setting in basis points",
                artifact["basis_points"],
                flush=True,
            )
        if not result["plan"]["request"]:
            require(observation is None, "No purchase is justified")
            print("No next probe", result["plan"]["status"], flush=True)
            return
        proposal = call("request", receipt=current)
        require(proposal == request(current), "Different proposed test")
        write(out / "proposal.json", proposal)
        print("Proposed", proposal["action"], proposal["cost"], proposal["unit"], flush=True)
        if observation is None:
            return
        report = read(observation)
        if (out / "child.json").exists():
            child = read(out / "child.json")
        else:
            child = call("update", receipt=current, observation=report)
        after = check_step(current, report, child)
        write(out / "child.json", child)
        print(
            "New conclusion",
            after["status"],
            after["claim"]["outer"],
            "spent",
            after["plan"]["spent"],
            flush=True,
        )
        # No retries or follow-on purchases. A new authorization needs a new parent.


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--observation", type=Path)
    p.add_argument("--reserve-mohm")
    a = p.parse_args()
    submit(a.directory, a.out, observation=a.observation, scenario=a.reserve_mohm)
