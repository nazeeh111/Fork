"""Freeze and score one proposed measurement under separate custody.

The protocol checks numerical commitments and input identity. The custodian
must establish approval, timestamps, independent custody, drift and blinding.
"""

from __future__ import annotations

import argparse

from fork import check
from fork.ingest import attestation
from fork.io import encode, fields, plain, q, read, require, sha, words, write
from fork.model import build
from fork.operations import check_step, request


def forecast(bundle, *, previous=None):
    r = check(bundle)
    m = build(**bundle["inputs"])
    require(bundle["inputs"]["claim"]["kind"] == "loss", "Need a loss claim")
    lower, upper = r["claim"]["outer"]
    require(
        lower is not None and upper is not None and r["status"] != "inconsistent",
        "No finite interval. Preserve this trial as unscorable.",
    )
    seen = {i // 2 for i, _, _ in m.evidence}
    target = {key: q(a) for key, a in zip(m.channels, m.claim, strict=True) if a}
    require(
        not {i // 2 for i, w in enumerate(m.claim) if w}.intersection(seen),
        "A target tone already entered the evidence",
    )
    lo, hi = q(lower), q(upper)
    if previous is None:
        action = request(bundle)
        proposed = {m.channels.index(k) // 2 for k in action["error"]}
        require(
            not {i // 2 for i, w in enumerate(m.claim) if w}.intersection(proposed),
            "Selected test touches the withheld target",
        )
    else:
        action = None
    return plain(
        dict(
            format="fork.forecast/1",
            source=m.source,
            condition=m.condition,
            parent=bundle["certificate_sha256"],
            previous=previous,
            proposal=action,
            weights=target,
            offset=m.offset,
            predicted_mW=(lo + hi) / 2,
            interval_mW=[lo, hi],
            status=r["status"],
            cumulative_cost=m.spent,
        )
    )


def advance(parent, before, obs, child, *, expected):
    require(
        sha(before) == expected and encode(before) == encode(forecast(parent)),
        "Wrong initial commitment",
    )
    check_step(parent, obs, child)
    return forecast(child, previous=expected)


def score(parent, before, obs, child, after, target, *, start, finish):
    require(
        sha(after) == finish
        and encode(after) == encode(advance(parent, before, obs, child, expected=start)),
        "Wrong second commitment",
    )
    fields(
        target,
        (
            "format",
            "condition",
            "source",
            "before",
            "after",
            "reference",
            "values",
            "errors",
            "acceptance",
        ),
    )
    require(
        target["format"] == "fork.reveal/1"
        and target["condition"] == before["condition"]
        and target["source"] == before["source"]
        and target["before"] == start
        and target["after"] == finish,
        "Wrong trial or stale target release",
    )
    words(target["reference"])
    if target["source"] == "permissioned":
        attestation(target["acceptance"])
        require(
            target["acceptance"]["raw_sha256"]
            not in (
                parent["inputs"]["evidence"]["approval"]["raw_sha256"],
                obs["acceptance"]["raw_sha256"],
            ),
            "Target must have a separate source",
        )
    else:
        require(target["acceptance"] is None, "No approval for offline data")
    weights = after["weights"]
    require(
        target["values"].keys() == target["errors"].keys() == weights.keys()
        and all(q(e) >= 0 for e in target["errors"].values()),
        "Target coordinates or errors invalid",
    )
    v = q(after["offset"]) + sum(q(a) * q(target["values"][k]) for k, a in weights.items())
    err = sum(q(a) * q(target["errors"][k]) for k, a in weights.items())
    old, new = (q(x["predicted_mW"]) for x in (before, after))

    def delta(t):
        return abs(old - t) - abs(new - t)

    # Difference of absolute errors is monotone or constant for fixed predictions.
    changes = sorted((delta(v - err), delta(v + err)))
    return plain(
        dict(
            format="fork.trial-score/1",
            before=start,
            after=finish,
            source=target["source"],
            action=obs["action"],
            paid=q(after["cumulative_cost"]) - q(before["cumulative_cost"]),
            target_mW=v,
            proxy_error_mW=err,
            pre_error_mW=abs(old - v),
            post_error_mW=abs(new - v),
            improvement_mW=delta(v),
            improvement_bounds_mW=changes,
            strict_improvement_over_error_box=changes[0] > 0,
            verdict_before=before["status"],
            verdict_after=after["status"],
            target_digest=sha(target),
            qualification="Score of a held-out impedance-derived functional. No proof of external custody, measurement validity, adoption or loaded-circuit behavior.",
        )
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["freeze", "after", "score"])
    cli.add_argument("parent")
    cli.add_argument("--before")
    cli.add_argument("--after")
    cli.add_argument("--observation")
    cli.add_argument("--child")
    cli.add_argument("--target")
    cli.add_argument("--start")
    cli.add_argument("--finish")
    cli.add_argument("--out", required=True)
    a = cli.parse_args()
    try:
        inputs = [read(a.parent)]
        if a.mode == "freeze":
            doc = forecast(*inputs)
        else:
            require(
                a.start and a.before and a.observation and a.child,
                "Need --before, --start, --observation and --child",
            )
            inputs.extend(map(read, (a.before, a.observation, a.child)))
            if a.mode == "after":
                doc = advance(*inputs, expected=a.start)
            else:
                require(a.after and a.finish and a.target, "Need --after, --finish and --target")
                doc = score(*inputs, read(a.after), read(a.target), start=a.start, finish=a.finish)
        write(a.out, doc)
        print(sha(doc))
    except (TypeError, ValueError, OSError, KeyError, ArithmeticError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
