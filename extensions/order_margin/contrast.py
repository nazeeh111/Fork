"""Check hypothetical single-prefix readings against the complete older record."""

from __future__ import annotations

from fork.io import q, require
from fork.predict import key

from .audit import parse_slack, smaller, summary


def decide(record, slack_mohm, readings):
    """Return exact conditional peak or inconsistency. Simulation analysis only.

    Only unused matching tests identified by the audit are modeled. No request
    is issued, and no instrument or permissioned return can be consumed here.
    """
    t = record.task
    require(t.origin == "synthetic", "Only simulated counterfactuals are supported")
    slip = parse_slack(slack_mohm)
    quote = summary(record, slip)
    require(
        quote["status"] == "needs_evidence"
        and type(readings) is dict
        and all(type(s) is int for s in readings)
        and set(readings) == set(quote["necessary_matches"]),
        "Use exactly the required simulated prefix contrasts",
    )
    boxes = list(record.boxes)
    for slot, voltage in readings.items():
        i = t.slots.index(slot)
        p = t.test(i)
        y = q(voltage)
        boxes.append((i, (y - p.error) / p.read, (y + p.error) / p.read))
    # Lower observations constrain the actual resistance, not its ordered
    # component. Start with the greatest ordered component allowed by upper
    # observations alone. Then raise each site independently within its box.
    _, high = t.extrema(boxes)
    direct = {}
    for i, _, u in boxes:
        k = key(t.prefixes[i])
        direct[k] = smaller(direct.get(k), u)
    actual = []
    for i, prefix in enumerate(t.prefixes):
        if high[i] < 0:
            return {"status": "inconsistent"}
        inactive = not any(u > record.band for u in prefix)
        limit = 0 if inactive else None if slip is None else high[i] + slip
        actual.append(smaller(direct.get(key(prefix)), limit))
    if not all(actual[i] is not None and lo <= actual[i] <= hi for i, lo, hi in boxes):
        return {"status": "inconsistent"}
    voltage = list(t.cold)
    for i, slot in enumerate(t.slots):
        require(actual[i] is not None, "Missing expected measurement")
        voltage[slot - 1] += actual[i] * t.xs[slot - 1]
    peak = max(voltage)
    return dict(status="covered" if peak <= t.level else "still_exposed", peak_upper_mv=peak)
