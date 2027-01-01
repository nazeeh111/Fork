"""Exact tolerance and cost of rechecking an ordered-history certificate.

This consumes a completed Fork 0.4.0 job. It issues no instrument commands.
Every resistance is in ohms internally, currents in mA and voltages in mV.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from fork import reassessment as order
from fork.io import Q, encode, plain, q, read, require, sha
from fork.predict import key
from fork.qualify_cli import schedule_csv
from fork.scope import expand_returns
from fork.trace_files import read_job

FORMAT = "fork.order-margin/1"


@dataclass(frozen=True)
class Release:
    task: order.Task
    band: Q
    retention: tuple
    boxes: tuple
    bought: frozenset
    upper: tuple
    remaining: int
    decision: str
    csv_hash: str
    prior_raw: frozenset[str]


def acquisition_digests(*sources):
    """Retain only visible digest values. Nested waveform metadata may
    repeat the digest in the attestation for the very same acquisition.
    """
    pending = list(sources)
    digests = set()
    while pending:
        obj = pending.pop()
        if isinstance(obj, dict):
            if "raw_sha256" in obj:
                digests.add(obj["raw_sha256"])
            pending.extend(obj.values())
        elif isinstance(obj, (list, tuple)):
            pending.extend(obj)
    return frozenset(digests)


def reconstruct(inputs, decision, returns, profile):
    """Replay the earlier qualification and bind the actual proposed CSV."""
    result = order.check(**inputs, document=decision, returns=returns)
    require(result["status"] == "verified", "Use a verified terminal history decision")
    require(result["model"] == "ordered", "This decision did not assume ordered histories")
    require(profile == schedule_csv(result), "The submitted profile differs from the release")
    task = order.prepare(**inputs)
    boxes = list(task.prior)
    bought = set()
    actions = {probe.name: i for i, probe in task.offers}
    for r in returns["readings"] if returns is not None else ():
        i = actions[r["id"]]
        t = task.test(i)
        y = q(r["contrast_mv"])
        require(i not in bought, "Repeated measurement")
        boxes.append((i, (y - t.error) / t.read, (y + t.error) / t.read))
        bought.add(i)
    require(result["remaining"] == task.budget - len(bought), "Incorrect remaining count")
    low, high = task.extrema(boxes)
    require(order.compatible(low, high) and None not in high, "No largest ordered response")
    require(
        all(low[i] <= high[i] <= task.caps[i] for i in range(len(task.slots))),
        "An active history lacks a guarantee",
    )
    require(all(lo <= high[i] <= hi for i, lo, hi in boxes), "Upper table misses a reading")
    require(
        all(
            not rel or high[i] <= high[j]
            for i, row in enumerate(task.precedes)
            for j, rel in enumerate(row)
        ),
        "Upper table is not ordered",
    )
    names = [key(task.prefixes[i]) for i in range(len(task.slots))]
    require(len(set(names)) == len(names), "An active history was counted twice")
    return Release(
        task,
        q(inputs["ask"]["linear_through_ma"]),
        tuple(map(q, inputs["fixture"]["retention"])),
        tuple(boxes),
        frozenset(bought),
        high,
        result["remaining"],
        sha(decision),
        sha256(profile).hexdigest(),
        acquisition_digests(inputs, decision, returns)
        if task.origin == "permissioned"
        else frozenset(),
    )


def load_case(job, step):
    """Use the filenames from tools.history_case, with optional meter and earlier stage."""
    folder, out = Path(job), Path(step)

    def locate(path, optional=False):
        require(not path.is_symlink(), "Use regular local records")
        if optional and not path.exists():
            return None
        require(
            path.is_file() and path.stat().st_size <= 24_000_000,
            "Missing or oversized " + path.name,
        )
        return path

    def get(path, optional=False):
        file = locate(path, optional)
        if file is None:
            return None
        obj = read(file)
        require(type(obj) is dict, "Expected an object in " + path.name)
        return obj

    spec = read_job(locate(folder / "spec.json"))
    menu = get(folder / "menu.json", True)
    reading = locate(folder / "cold-reading.json", True)
    report = expand_returns(reading, read(reading), spec, menu) if reading else None
    prior_doc = get(folder / "prior.json", True)
    raw = get(folder / "prior-returns.json", True)
    require(prior_doc is not None or raw is None, "Earlier returns require a decision")
    prior = (
        None
        if prior_doc is None
        else dict(document=prior_doc, probes=get(folder / "probes.json"), returns=raw)
    )
    arguments = dict(
        spec=spec,
        ask=get(folder / "requirements.json"),
        base=get(folder / "cold.json"),
        fixture=get(folder / "revisit.json"),
        menu=menu,
        report=report,
        prior=prior,
    )
    return reconstruct(
        arguments,
        get(out / "decision.json"),
        get(out / "returns.json", True),
        locate(out / "verified.csv").read_bytes(),
    )


def parse_slack(value):
    if value == "unlimited":
        return None
    slack = q(value)
    require(slack >= 0, "Supply nonnegative milliohms or unlimited")
    return slack / 1000


def smaller(a, b):
    if a is None:
        return b
    return a if b is None else min(a, b)


def summary(record, slip):
    """One row per *distinct* active history. None as an upper limit means +infinity."""
    require(slip is None or (type(slip) is Q and slip >= 0), "Use a nonnegative rational slack")
    t = record.task
    unused = {i: p for i, p in t.offers if i not in record.bought}
    direct = {}
    for j, _, u in record.boxes:
        tag = key(t.prefixes[j])
        direct[tag] = smaller(direct.get(tag), u)
    rows = []
    price, blocked, remaining = [], [], record.remaining
    ceiling = list(t.cold)
    radius = None
    for i, slot in enumerate(t.slots):
        same = direct.get(key(t.prefixes[i]))
        g, b = record.upper[i], t.caps[i]
        room = b - g
        threshold = None if same is not None and same <= b else room
        radius = smaller(radius, threshold)
        value = smaller(same, None if slip is None else g + slip)
        exposed = value is None or value > b
        require(
            exposed == (threshold is not None and (slip is None or threshold < slip)),
            "Incompatible exposure tests",
        )
        ceiling[slot - 1] = None if value is None else t.cold[slot - 1] + t.xs[slot - 1] * value
        option = unused.get(i)
        needed = None
        if exposed:
            if option is None:
                needed = "no_unused_exact_match"
                blocked.append(slot)
            elif 2 * option.error > option.read * room:
                needed = "insufficient_precision"
                blocked.append(slot)
            else:
                needed = "matched_contrast"
                price.append(slot)
        rows.append(
            dict(
                slot=slot,
                ordered_ohm=g,
                exact_upper_ohm=same,
                cap_ohm=b,
                threshold_mohm=None if threshold is None else 1000 * threshold,
                upper_ohm=value,
                exposed=exposed,
                requirement=needed,
                maximum_error_mv=option.read * room / 2 if option else None,
                # Diagnostics under the frozen fixture. This is not a request.
                match=(
                    dict(
                        read_ma=option.read,
                        error_mv=option.error,
                        sufficient_at_most_mv=b * option.read - option.error,
                        ordered_reports_at_most_mv=g * option.read + option.error,
                        adverse_report_lower_mv=(
                            value * option.read - option.error if value is not None else None
                        ),
                    )
                    if exposed and option
                    else None
                ),
            )
        )
    count = None if blocked else len(price)
    status = (
        "insufficient_menu"
        if blocked
        else "over_budget"
        if count > remaining
        else "needs_evidence"
        if count
        else "retained"
    )
    return dict(
        status=status,
        tolerance_mohm=1000 * radius if radius is not None else None,
        peak_upper_mv=max(ceiling) if None not in ceiling else None,
        exposed_slots=[r["slot"] for r in rows if r["exposed"]],
        necessary_matches=price,
        unavailable=blocked,
        minimum_extra_contrasts=count,
        minimum_reset_runs=3 * count if count is not None else None,
        unused_budget=remaining,
        rows=rows,
    )


def assess(record, slack_mohm):
    """Produce a self-checking sensitivity report. Assumptions remain external."""
    slip = parse_slack(slack_mohm)
    result = summary(record, slip)
    model = None
    if result["exposed_slots"]:
        from .witness import build

        model = build(record, result, slip)
    return plain(
        dict(
            format=FORMAT,
            decision_sha256=record.decision,
            input_digest=record.task.identity,
            profile_sha256=record.csv_hash,
            source=record.task.origin,
            slack_mohm="unlimited" if slip is None else slip * 1000,
            limit_mv=record.task.level,
            result=result,
            models=model,
            scope="Final-slot contrast equals combined minus history-only minus read-only. "
            "The calibrated error covers this whole difference including drift, offsets and timing. "
            "Fixed slot means. Residual resistance depends on the prefix. "
            "Count protects all formerly compatible ordered responses. "
            "Remaining fixture is a cost comparison only. No new permission or release.",
        )
    )


def check(record, slack_mohm, document):
    require(
        encode(assess(record, slack_mohm)) == encode(document),
        "The audit differs from replay of the original evidence",
    )
    return document["result"]["status"]
