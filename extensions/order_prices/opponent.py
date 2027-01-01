"""Construct explicit alternative responses for a submitted group of profiles.

Build two continuous response families. The first tries to meet all of
the old caps. The second attains the largest compatible loss simultaneously
at the listed targets. Infinite upper values are shown by a finite breach.
"""

from __future__ import annotations

from collections import defaultdict

from extensions.order_margin.witness import bump, distance, pad
from fork.io import Q, encode, plain, require, sha
from fork.predict import key, number, simulate, simulator
from fork.witness import bank

from .returns import collect, envelope
from .transfer import least, parse

FORMAT = "fork.panel-worlds/1"


def anchors(records):
    boxes = defaultdict(list)
    for name, r in records.items():
        for j, lo, hi in r.boxes:
            boxes[key(r.task.prefixes[j])].append((name, lo, hi))
    return boxes


def finite_table(records, boxes, d, s):
    """Use the greatest finite response, replacing infinity only at irrelevant
    sites or to exhibit a finite witness for an unbounded loss.
    """
    sites = sorted(set(boxes) | {key(p) for r in records.values() for p in r.task.prefixes})
    require(
        len(sites) <= 192 and len(sites) * len(records) <= 2048,
        "The explicit witness is too large. The price and gate are still available separately.",
    )
    values = {}
    assessed, reason = envelope(records, boxes, d, s, capture=(sites, values))
    if reason is not None:
        return None, reason
    maximum = max(
        [
            Q(0),
            *(x for row in values.values() for pair in row for x in pair if x is not None),
            *(b for r in records.values() for b in r.task.caps),
        ]
    ) + Q(1, 1000)
    first = next(iter(records.values()))
    width = max([1, *map(len, sites)])
    padded = [pad(p, width) for p in sites]
    laws = {}
    for name in sorted(records):
        base = []
        tents = []
        for i, (g, v) in enumerate(values[name]):
            u = least(g, maximum)
            y = least(v, maximum)
            base.append(u)
            require(0 <= u <= y and (d is None or y - u <= d), "Unattainable residual")
            if y == u:
                continue
            a = padded[i]
            radius = min([max(a) - first.band, *(distance(a, b) for b in padded if a != b)]) / 2
            require(radius > 0, "Failure to separate histories")
            tents.append(dict(center_ma=a, radius_ma=radius, height_ohm=y - u))
        laws[name] = dict(ordered=bank(sites, base, first.band, first.retention), tents=tents)
    result = dict(laws=laws, spread_ohm=s, band_ma=first.band, maximum_used_ohm=maximum)
    measure = reader(result)
    # Validate all final levels before publishing any alternative.
    for i, p in enumerate(sites):
        values_at = measure(p)
        for name in records:
            require(
                values_at[name] == least(maximum, values[name][i][1]),
                "Executable model misses a bound",
            )
        for name, lo, hi in boxes.get(p, ()):
            require(lo <= values_at[name] <= hi, "Executable model contradicts a reading")
    require(assessed is not None, "Missing upper assessment")
    return result, None


def reader(world):
    """The same min operation clips all extrapolations to the spread contract."""
    band = number(world["band_ma"])
    spread = world["spread_ohm"]
    if spread is not None:
        spread = number(spread)
    predictors = {k: simulator(v["ordered"], band) for k, v in world["laws"].items()}

    def measure(prefix):
        pre = tuple(map(number, prefix))
        raw = {}
        for k, f in predictors.items():
            ordered = tuple(f((*pre, Q(0))))[-1]
            added = max((bump(b, pre) for b in world["laws"][k]["tents"]), default=Q(0))
            raw[k] = ordered + added
        if spread is None:
            return raw
        high = min(raw.values()) + spread
        return {k: min(high, x) for k, x in raw.items()}

    return measure


def predict(doc, name, arm, currents=None):
    require(
        doc["format"] == FORMAT and arm in ("meeting", "adverse") and doc.get(arm),
        "No such response in this export",
    )
    task = doc["jobs"][name]
    zero = dict(kind="ordered", terms=[])
    p = dict(
        format="fork.history-pair/1",
        linear_through_ma=doc[arm]["band_ma"],
        cold=task["cold"],
        profile_ma=task["profile_ma"],
        lower=zero,
        adverse=zero,
    )
    xs, base, _ = simulate(p, currents)
    loss = reader(doc[arm])
    return tuple(v + u * loss(xs[:i])[name] for i, (u, v) in enumerate(zip(xs, base, strict=True)))


def build(records, plan, returns=None):
    """Internal operation on an already replayed plan. Use export for the public API."""
    require(
        plan["status"] != "retained",
        "This quote has no open comparison of compatible responses",
    )
    d, s = parse(plan["slack_mohm"]), parse(plan["spread_mohm"])
    if returns is None:
        boxes = anchors(records)
    else:
        boxes, _, _, aborted = collect(records, plan, returns)
        require(aborted is None, "No comparison after an abort")
    upper, reason = envelope(records, boxes, d, s)
    require(
        reason is None and any(x["uncovered_slots"] for x in upper.values()),
        "A comparison needs compatible evidence and an exposed slot",
    )
    adverse, _ = finite_table(records, boxes, d, s)
    limited = defaultdict(list, {k: list(v) for k, v in boxes.items()})
    for name, r in records.items():
        for p, cap in zip(r.task.prefixes[: len(r.task.caps)], r.task.caps, strict=True):
            limited[key(p)].append((name, Q(0), cap))
    meeting, impossible = finite_table(records, limited, d, s)
    doc = plain(
        dict(
            format=FORMAT,
            quote_sha256=sha(plan),
            returns_sha256=sha(returns) if returns else None,
            jobs={
                k: dict(
                    cold=r.task.contact,
                    profile_ma=r.task.xs,
                    limit_mv=r.task.level,
                    slot_ns=r.task.period,
                )
                for k, r in records.items()
            },
            slack_mohm=plan["slack_mohm"],
            spread_mohm=plan["spread_mohm"],
            adverse=adverse,
            meeting=meeting,
            meeting_conflict=impossible,
            scope="Constructed models at each job's cold contact. "
            "Predictions on a changed profile are extrapolations, not a release.",
        )
    )
    require(len(encode(doc)) <= 24_000_000, "History export exceeds the 24 MB limit")
    for name, r in records.items():
        y = predict(doc, name, "adverse")
        x = upper[name]
        require(
            all(
                (u is None and b > r.task.level) or u == b
                for u, b in zip(x["per_slot_upper_mv"], y, strict=True)
            ),
            "Executable simulation and slot bounds disagree",
        )
        if meeting is not None:
            require(
                max(predict(doc, name, "meeting")) <= r.task.level,
                "Candidate exceeds a required cap",
            )
    return doc


def export(records, earlier, returns=None, **query):
    """Replay all inputs before exporting models and the model assumptions."""
    from .panel import assess

    plan = assess(records, **query)
    require(encode(plan) == encode(earlier), "Different inputs or original plan")
    return build(records, plan, returns)
